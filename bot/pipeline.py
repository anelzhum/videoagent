"""Шаги одного ролика: сценарий (Claude) → голос (код бота) → кадры и монтаж (Claude) → проверка (код бота)."""
import asyncio
import json
import os
import re
import shutil
import signal
import subprocess
import sys

import config as C
import prompts as P

sys.path.insert(0, str(C.ROOT))


class StepError(Exception):
    """Понятная людям причина, по которой ролик не получился."""


def job_dir(jid):
    return C.JOBS / f"bot_{jid}"


def rel(path):
    return os.path.relpath(path, C.ROOT)


def _user():
    return {"user": C.AGENT_USER, "group": C.AGENT_USER, "extra_groups": []} if C.AGENT_USER else {}


def _env():
    # токен бота и ключ озвучки Claude не видит: он читает чужие сайты
    e = {k: v for k, v in os.environ.items() if not k.startswith(("TELEGRAM_", "ELEVENLABS_"))}
    if C.AGENT_USER:
        e["HOME"] = f"/home/{C.AGENT_USER}"
    return e


def own(path):
    if C.AGENT_USER:
        shutil.chown(path, C.AGENT_USER, C.AGENT_USER)


def make_dir(jid):
    d = job_dir(jid)
    d.mkdir(parents=True, exist_ok=True)
    own(d)
    return d


def safe_file(d, name):
    """Файл, который написал Claude: обычный, внутри папки ролика, не ссылка наружу."""
    f = d / name
    if f.is_symlink() or not f.is_file() or d.resolve() not in f.resolve().parents:
        raise StepError(f"нет файла {name}")
    return f


def read_json(d, name):
    try:
        v = json.loads(safe_file(d, name).read_text(encoding="utf-8"))
    except ValueError:
        raise StepError(f"файл {name} испорчен")
    if not isinstance(v, dict):
        raise StepError(f"файл {name} испорчен")
    return v


def claude(prompt, tools, budget, timeout):
    """Запускает Claude Code без человека. Возвращает стоимость в долларах."""
    cmd = ["claude", "-p", "--output-format", "json", "--permission-mode", "dontAsk",
           "--max-budget-usd", str(budget), "--allowedTools", ",".join(tools)]
    if C.MODEL:
        cmd += ["--model", C.MODEL]
    p = subprocess.Popen(cmd, cwd=C.ROOT, env=_env(), text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, start_new_session=True, **_user())
    try:
        out, err = p.communicate(prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.communicate()
        raise StepError("работа шла слишком долго, остановил")
    try:
        r = json.loads(out)
    except ValueError:
        print("claude:", (err or out)[-1500:], file=sys.stderr, flush=True)
        raise StepError("Claude не запустился (проверьте ключ и баланс)")
    cost = float(r.get("total_cost_usd") or 0)
    if r.get("is_error") or r.get("subtype") != "success":
        print("claude:", str(r)[-1500:], file=sys.stderr, flush=True)
        e = StepError("закончился лимит денег на этот ролик" if "budget" in str(r.get("subtype")) else "Claude остановился с ошибкой")
        e.cost = cost
        raise e
    return cost


WEB = ["Read", "Glob", "Grep", "WebSearch", "WebFetch", "Write", "Edit"]


def phrases(d, hero):
    # тот же разбор, что в tools/kz_build.py
    text = safe_file(d, "script.md").read_text(encoding="utf-8")
    m = re.search(r"^## \d+\. " + re.escape(hero) + r"\s*$(.*?)(?=^## |\Z)", text, re.S | re.M)
    out = [x.group(1).strip() for x in re.finditer(r"^\d+\. (.+)$", m.group(1), re.M)] if m else []
    if not out:
        raise StepError("сценарий записан не в том виде")
    return out


def spoken(ph):
    return "\n".join(re.sub(r"\s+", " ", p.replace("*", "").replace(" / ", " ")) for p in ph)


def write_script(jid, lang, rubric, idea, used):
    d = make_dir(jid)
    cost = claude(P.SCRIPT.format(dir=rel(d), lang=C.LANGS[lang], rubric=C.RUBRICS[rubric][1],
                                  idea=P.IDEA.format(idea=idea) if idea else "", used=", ".join(used) or "нет",
                                  max_chars=C.MAX_CHARS), WEB, C.SCRIPT_USD, 1800)
    try:
        meta = read_json(d, "meta.json")
        hero = str(meta.get("hero", "")).strip()
        if not hero or "/" in hero or hero.startswith(("-", ".")) or len(hero) > 60 or re.search(r'["`$\\\n]', hero):
            raise StepError("странное имя героя в сценарии")
        n = len(spoken(phrases(d, hero)))
        if n > C.MAX_CHARS:
            raise StepError(f"сценарий слишком длинный: {n} символов")
    except StepError as e:
        e.cost = cost
        raise
    return hero, meta, cost


def make_voice(jid, lang, hero):
    """Озвучка — один раз, весь текст одним запросом. Готовый голос повторно не оплачивается."""
    d = job_dir(jid)
    out = d / "voice.mp3"
    if out.exists():
        return
    text = spoken(phrases(d, hero))
    tmp = d / "voice.part"
    if C.TTS == "edge":
        import edge_tts
        name = {"ru": "ru-RU-DmitryNeural", "kk": "kk-KZ-DauletNeural"}[lang]
        asyncio.run(edge_tts.Communicate(text, name).save(str(tmp)))
    else:
        import requests
        from videoagent.voice import ELEVEN_API, _eleven_headers, _eleven_settings
        v = json.loads((C.ROOT / "voices.json").read_text(encoding="utf-8"))
        vid = v["elevenlabs"][v["by_language"][lang]]
        r = requests.post(f"{ELEVEN_API}/text-to-speech/{vid}", params={"output_format": "mp3_44100_128"},
                          headers=_eleven_headers(), timeout=600,
                          json={"text": text, "model_id": "eleven_v3", "voice_settings": _eleven_settings("eleven_v3")})
        if r.status_code >= 400:
            print("elevenlabs:", r.status_code, r.text[:500], file=sys.stderr, flush=True)
            raise StepError("закончились символы ElevenLabs" if "quota" in r.text else f"ElevenLabs не озвучил (ошибка {r.status_code})")
        tmp.write_bytes(r.content)
    tmp.replace(out)
    own(out)


def build(jid, lang, hero, fix=""):
    """Собирает ролик (или вносит правку). Возвращает (файл, заметка, стоимость)."""
    d = job_dir(jid)
    tracks = sorted(p.stem for p in (C.ROOT / "music/calm").glob("*.m4a"))
    music = "calm/" + tracks[jid % len(tracks)]          # каждому ролику другой трек
    cfg = d / "config.json"
    if not cfg.exists():
        cfg.write_text(json.dumps({"lang": lang, "music_db": -17, "sub_anim": False}))
        own(cfg)
    (d / "result.json").unlink(missing_ok=True)
    tpl = P.FIX if fix else P.BUILD
    cost = claude(tpl.format(dir=rel(d), hero=hero, lang=C.LANGS[lang], music=music, fix=fix),
                  WEB + ["Bash"], C.BUILD_USD, 3 * 3600)
    try:
        note = str(read_json(d, "result.json").get("note", ""))
        video = safe_file(d, f"{hero}_{lang}_voice.mp4")
        # бот сам перепроверяет ролик, на слово не верит
        r = subprocess.run([sys.executable, str(C.ROOT / "tools/check_build.py"), str(d), str(video)], cwd=C.ROOT,
                           env=_env(), capture_output=True, text=True, timeout=900, **_user())
        if r.returncode:
            print(r.stdout[-1500:], r.stderr[-1500:], file=sys.stderr, flush=True)
            raise StepError("ролик не прошёл автопроверку: " + "; ".join(re.findall(r"✗ (.+)", r.stdout))[:500])
    except StepError as e:
        e.cost = cost
        raise
    return video, note, cost
