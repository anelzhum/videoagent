"""Озвучка и таймлайн: определяем, когда начинается и заканчивается каждая сцена.

Три режима:
1. TTS (edge-tts, бесплатно): каждая сцена озвучивается отдельно, длительность
   известна точно, плюс тайминги слов для субтитров.
2. Своя озвучка (--audio): если установлен faster-whisper — распознаём слова
   и привязываем сцены к реальным словам; иначе делим по длине текста.
3. Без звука: длительность по скорости чтения или [длит: N].
"""
from __future__ import annotations

import asyncio
import difflib
import os
import re
from pathlib import Path

from .ffmpeg import concat_audio, media_duration, silence
from .project import Project, Word

GAP = 0.25  # пауза между сценами при TTS


def _norm(w: str) -> str:
    return re.sub(r"[^\wё]", "", w.lower().replace("ё", "е"))


# ---------------------------------------------------------------- TTS
ELEVEN_API = "https://api.elevenlabs.io/v1"


def _eleven_headers() -> dict:
    # ключ берётся из ELEVENLABS_API_KEY; в облаке Claude его подставляет прокси
    return {"xi-api-key": os.environ.get("ELEVENLABS_API_KEY", "set-by-proxy")}


def eleven_voices() -> list[dict]:
    import requests

    r = requests.get(f"{ELEVEN_API}/voices", headers=_eleven_headers(), timeout=30)
    r.raise_for_status()
    return r.json().get("voices", [])


def eleven_voice_id(name_or_id: str) -> str:
    """Принимает voice_id или имя голоса из вашей библиотеки ElevenLabs."""
    if re.fullmatch(r"[A-Za-z0-9]{20}", name_or_id):
        return name_or_id  # уже voice_id
    try:
        voices = eleven_voices()
    except Exception as e:
        raise SystemExit(f"Не удалось получить список голосов ElevenLabs ({e}). "
                         "Укажите voice_id или дайте ключу право voices_read.")
    for v in voices:
        if name_or_id in (v["voice_id"], v["name"]) or v["name"].lower().startswith(name_or_id.lower()):
            return v["voice_id"]
    return name_or_id


def _eleven_settings(model: str) -> dict:
    """Живее, чем по умолчанию. У v3 стабильность — только 0.0 / 0.5 / 1.0 (Creative / Natural / Robust).
    Правило владельца (2026-11-28): v3, режим Creative, similarity ≈ 90%."""
    if model == "eleven_v3":
        return {"stability": 0.0, "similarity_boost": 0.9, "use_speaker_boost": True}
    return {"stability": 0.4, "similarity_boost": 0.8, "style": 0.3, "use_speaker_boost": True}


def _eleven_full(p: Project, vid: str, work: Path) -> None:
    """Весь сценарий одним запросом: ElevenLabs видит контекст, интонация связная, паузы естественные.
    Границы сцен берём из таймингов символов."""
    import base64
    import requests

    model = p.settings.eleven_model
    texts = [s.text for s in p.scenes]  # сцены без текста получают нулевую длину, [длит:] игнорируется
    full, offsets = "", []
    for t in texts:
        offsets.append(len(full))
        full += (t + "\n") if t else ""
    out = work / "voice.mp3"
    cache = work / "voice_full.json"
    import hashlib, json
    key = hashlib.sha1(f"{vid}|{model}|{full}".encode()).hexdigest()[:12]
    d = json.loads(cache.read_text()) if cache.exists() else {}
    if d.get("key") != key or not out.exists():
        print(f"  озвучиваю весь сценарий одним запросом ({len(full)} символов)...")
        r = requests.post(f"{ELEVEN_API}/text-to-speech/{vid}/with-timestamps",
                          params={"output_format": "mp3_44100_128"}, headers=_eleven_headers(),
                          json={"text": full, "model_id": model, "voice_settings": _eleven_settings(model)},
                          timeout=600)
        if r.status_code >= 400:
            raise RuntimeError(f"ElevenLabs {r.status_code}: {r.text[:300]}")
        d = r.json()
        out.write_bytes(base64.b64decode(d.pop("audio_base64")))
        d["key"] = key
        cache.write_text(json.dumps(d, ensure_ascii=False))
    al = d.get("alignment") or {}
    ch, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    # слова
    p.words, cur, ws, we = [], "", 0.0, 0.0
    for c, a, b in zip(ch, st, en):
        if c.isspace():
            if cur.strip("«»\"'.,!?…:;—-()"):
                p.words.append(Word(cur.strip("«»\"'.,!?…:;—-()"), ws, we))
            cur = ""
            continue
        if not cur:
            ws = a
        cur += c
        we = b
    if cur.strip("«»\"'.,!?…:;—-()"):
        p.words.append(Word(cur.strip("«»\"'.,!?…:;—-()"), ws, we))
    # сцены: начало — первый непробельный символ сцены
    total = media_duration(out)
    starts = []
    for i, off in enumerate(offsets):
        j = off
        while j < len(ch) and ch[j].isspace():
            j += 1
        starts.append(st[j] if j < len(st) else total)
    for i, s in enumerate(p.scenes):
        s.start = 0.0 if i == 0 else starts[i]
    for a, b in zip(p.scenes, p.scenes[1:]):
        a.end = b.start
    p.scenes[-1].end = total
    p.voice_file, p.total = str(out), total


def _eleven_one(text: str, voice_id: str, model: str, out: Path) -> list[Word]:
    """ElevenLabs с таймингами каждого символа -> тайминги слов."""
    import base64

    import requests

    r = requests.post(
        f"{ELEVEN_API}/text-to-speech/{voice_id}/with-timestamps",
        params={"output_format": "mp3_44100_128"},
        headers=_eleven_headers(),
        json={"text": text, "model_id": model, "voice_settings": _eleven_settings(model)},
        timeout=120,
    )
    if r.status_code >= 400:
        raise RuntimeError(f"ElevenLabs {r.status_code}: {r.text[:300]}")
    d = r.json()
    out.write_bytes(base64.b64decode(d["audio_base64"]))
    al = d.get("alignment") or d.get("normalized_alignment") or {}
    words: list[Word] = []
    cur, st, en = "", 0.0, 0.0
    for ch, a, b in zip(al.get("characters", []), al.get("character_start_times_seconds", []),
                        al.get("character_end_times_seconds", [])):
        if ch.isspace():
            if cur:
                words.append(Word(cur, st, en))
            cur = ""
            continue
        if not cur:
            st = a
        cur += ch
        en = b
    if cur:
        words.append(Word(cur, st, en))
    # для субтитров убираем знаки препинания по краям, как у edge-tts
    return [Word(w.text.strip("«»\"'.,!?…:;—-()"), w.start, w.end) for w in words
            if w.text.strip("«»\"'.,!?…:;—-()")]


async def _tts_one(text: str, voice: str, rate: str, out: Path) -> list[Word]:
    import edge_tts

    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary", proxy=proxy)
    words: list[Word] = []
    with out.open("wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                st = chunk["offset"] / 1e7
                words.append(Word(chunk["text"], st, st + chunk["duration"] / 1e7))
    return words


def _tts_retry(text: str, voice: str, rate: str, out: Path, tries: int = 12,
               provider: str = "edge", model: str = "") -> list[Word]:
    """Синтез с повторами и кэшем: готовые фразы не озвучиваются заново."""
    import hashlib
    import json
    import time

    key = hashlib.sha1(f"{provider}|{model}|{voice}|{rate}|{text}".encode()).hexdigest()[:12]
    meta = out.with_suffix(".json")
    if out.exists() and meta.exists():
        d = json.loads(meta.read_text(encoding="utf-8"))
        if d.get("key") == key:
            return [Word(**w) for w in d["words"]]
    for k in range(tries):
        try:
            # сервис иногда молча не отвечает на конкретный запрос —
            # меняем его форму (хвостовые пробелы) и повторяем
            if provider == "elevenlabs":
                words = _eleven_one(text, voice, model, out)
            else:
                words = asyncio.run(_tts_one(text + " " * (k % 3), voice, rate, out))
            meta.write_text(json.dumps({"key": key, "words": [w.__dict__ for w in words]},
                                       ensure_ascii=False), encoding="utf-8")
            return words
        except Exception as e:
            if k == tries - 1:
                raise
            wait = min(2 * (k + 1), 20)
            print(f"  ! синтез: {e.__class__.__name__}, повтор {k + 2}/{tries} через {wait} с")
            time.sleep(wait)
    return []


def tts_timeline(p: Project, work: Path) -> None:
    parts: list[Path] = []
    t = 0.0
    p.words = []
    eleven = p.settings.tts == "elevenlabs"
    if eleven:
        if not p.settings.eleven_voice:
            raise SystemExit("Укажите голос ElevenLabs: --eleven-voice <имя или voice_id>")
        vid = eleven_voice_id(p.settings.eleven_voice)
        print(f"  ElevenLabs: голос {vid}, модель {p.settings.eleven_model}")
        return _eleven_full(p, vid, work)  # всегда полным текстом (правило владельца)
    gap = work / "gap.mp3"
    silence(GAP, gap)
    for s in p.scenes:
        if not s.text:
            dur = s.fixed_duration or 2.0
            f = work / f"voice_{s.index:03d}.mp3"
            silence(dur, f)
            s.start, s.end = t, t + dur
        else:
            f = work / f"voice_{s.index:03d}.mp3"
            print(f"  голос {s.index + 1}/{len(p.scenes)}: {s.text[:50]}")
            if eleven:  # многоязычный голос сам читает и шведскую фразу
                ws = _tts_retry(s.text, vid, "", f, tries=4, provider="elevenlabs",
                                model=p.settings.eleven_model)
            else:
                ws = _tts_retry(s.text, s.voice or p.settings.voice, p.settings.rate, f)
            dur = media_duration(f)
            p.words += [Word(w.text, w.start + t, w.end + t) for w in ws]
            s.start = t
            s.end = t + max(dur, s.fixed_duration or 0)
            if s.fixed_duration and s.fixed_duration > dur:
                pad = work / f"pad_{s.index:03d}.mp3"
                silence(s.fixed_duration - dur, pad)
                parts += [f, pad]
                f = None
        if f:
            parts.append(f)
        parts.append(gap)
        t = s.end + GAP
        s.end = t  # картинка держится и на паузе
    out = work / "voice.mp3"
    concat_audio(parts, out)
    p.voice_file = str(out)
    p.total = media_duration(out)
    p.scenes[-1].end = p.total


# ---------------------------------------------------------- своя озвучка
def _whisper_words(audio: Path) -> list[Word] | None:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    print("  распознаю озвучку (faster-whisper)...")
    model = WhisperModel(os.environ.get("WHISPER_MODEL", "small"), compute_type="int8")
    import subprocess

    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(audio), "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    segs, _ = model.transcribe(pcm, word_timestamps=True)
    return [Word(w.word.strip(), w.start, w.end) for seg in segs for w in seg.words]


def audio_timeline(p: Project, audio: Path) -> None:
    total = media_duration(audio)
    p.voice_file = str(audio)
    p.total = total
    heard = _whisper_words(audio)
    script_words: list[tuple[int, str]] = [
        (s.index, w) for s in p.scenes for w in s.text.split()
    ]
    starts: dict[int, float] = {}
    if heard:
        p.words = heard
        a = [_norm(w) for _, w in script_words]
        b = [_norm(w.text) for w in heard]
        sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
        mapping: dict[int, int] = {}
        for blk in sm.get_matching_blocks():
            for k in range(blk.size):
                mapping[blk.a + k] = blk.b + k
        for i, (sc, _) in enumerate(script_words):
            if sc not in starts and i in mapping:
                starts[sc] = heard[mapping[i]].start
    # сцены без совпадений — по пропорции длины текста
    lengths = [max(len(s.text), 1) for s in p.scenes]
    acc, prop = 0.0, {}
    for s, ln in zip(p.scenes, lengths):
        prop[s.index] = total * acc / sum(lengths)
        acc += ln
    for s in p.scenes:
        s.start = starts.get(s.index, prop[s.index])
    p.scenes[0].start = 0.0
    for a_, b_ in zip(p.scenes, p.scenes[1:]):
        b_.start = max(b_.start, a_.start + 0.5)
        a_.end = b_.start
    p.scenes[-1].end = total
    if not heard:
        # грубые тайминги слов для субтитров
        p.words = []
        for s in p.scenes:
            ws = s.text.split()
            step = s.duration / max(len(ws), 1)
            p.words += [Word(w, s.start + i * step, s.start + (i + 1) * step) for i, w in enumerate(ws)]


# ------------------------------------------------------------- без звука
def silent_timeline(p: Project) -> None:
    t = 0.0
    p.words = []
    for s in p.scenes:
        ws = s.text.split()
        dur = s.fixed_duration or max(1.5, len(ws) / p.settings.words_per_second)
        step = dur / max(len(ws), 1)
        p.words += [Word(w, t + i * step, t + (i + 1) * step) for i, w in enumerate(ws)]
        s.start, s.end = t, t + dur
        t += dur
    p.total = t
    p.voice_file = ""


def build_timeline(p: Project, work: Path, mode: str) -> None:
    if mode == "audio":
        audio_timeline(p, Path(p.settings.audio))
    elif mode == "tts":
        tts_timeline(p, work)
    else:
        silent_timeline(p)
