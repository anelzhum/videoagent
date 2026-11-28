"""Разбор чужого/референсного ролика: что можно посчитать объективно.

    videoagent analyze <ссылка или файл> --author arthur

Создаёт style/<author>/videos/<id>/:
  meta.json       — длительность, формат, склейки, длина кадров, громкость, темп речи
  transcript.md   — расшифровка с таймингами (faster-whisper)
  frames.jpg      — раскадровка: кадр в начале каждого плана
  analysis.md     — шаблон разбора (стиль, шрифты, подача) — его заполняет Claude
Сами видео в репозиторий не кладутся (.gitignore), только текст и раскадровка.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .ffmpeg import media_duration, probe, run

ANALYSIS_TEMPLATE = """# {title}

Источник: {url}
Длительность: {duration:.1f} с · {w}×{h} · {fps} fps
Планов: {n_shots} · средний план {avg_shot:.2f} с · склеек в минуту {cuts_per_min:.0f}
Речь: {wpm:.0f} слов/мин · громкость {lufs} LUFS

## Сценарий и структура
<!-- хук (первые 1–3 с), завязка, поворот, кульминация, призыв; приёмы -->

## Подача
<!-- интонация, темп, паузы, обращение к зрителю, эмоции, в кадре/за кадром -->

## Монтаж
<!-- ритм склеек, типы планов, зумы/переходы, вставки, как видеоряд следует за словами -->

## Текст на экране и шрифты
<!-- шрифт (название/похожий), регистр, размер, цвет, обводка, позиция, анимация, сколько слов за раз -->

## Звук
<!-- музыка (жанр, громкость под голосом), звуковые эффекты, тишина -->

## Что забрать в свои ролики
<!-- конкретные правила -->
"""


def _slug(url: str) -> str:
    m = re.search(r"/(?:reel|reels|p|tv|shorts|video)/([\w-]+)", url) or re.search(r"v=([\w-]+)", url)
    if m:
        return m.group(1)
    return re.sub(r"[^\w-]+", "_", Path(url).stem)[:40] or "video"


def download(url: str, dest: Path, cookies: str = "", browser: str = "") -> Path:
    if Path(url).is_file():
        return Path(url)
    import yt_dlp

    dest.mkdir(parents=True, exist_ok=True)
    opts = {"quiet": True, "no_warnings": True, "noplaylist": True,
            "format": "bv*[height<=1920]+ba/b", "merge_output_format": "mp4",
            "outtmpl": str(dest / "source.%(ext)s")}
    from .fetch import default_cookies
    cookies = cookies or default_cookies()
    if cookies:
        opts["cookiefile"] = cookies
    if browser:
        opts["cookiesfrombrowser"] = (browser,)
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
    (dest / "source_info.json").write_text(json.dumps(
        {k: info.get(k) for k in ("title", "description", "uploader", "upload_date", "duration",
                                  "view_count", "like_count", "comment_count", "webpage_url")},
        ensure_ascii=False, indent=2), encoding="utf-8")
    return next(f for f in dest.glob("source.*") if f.suffix in (".mp4", ".mkv", ".webm", ".mov"))


def detect_cuts(video: Path, threshold: float = 0.3) -> list[float]:
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video), "-filter:v",
         f"select='gt(scene,{threshold})',showinfo", "-an", "-f", "null", "-"],
        capture_output=True, text=True)
    return [float(m) for m in re.findall(r"pts_time:([\d.]+)", proc.stderr)]


def loudness(video: Path) -> str:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "ebur128", "-f", "null", "-"],
                          capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", proc.stderr)
    return m[-1] if m else "?"


def transcribe(video: Path) -> tuple[list[dict], str]:
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return [], ""
    import os
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True).stdout
    audio = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    model = WhisperModel(os.environ.get("WHISPER_MODEL", "small"), compute_type="int8")
    segs, info = model.transcribe(audio, word_timestamps=True, vad_filter=True)
    out = []
    for s in segs:
        out.append({"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip(),
                    "words": [{"w": w.word.strip(), "s": round(w.start, 2), "e": round(w.end, 2)} for w in s.words]})
    return out, info.language


def contact_sheet(video: Path, times: list[float], out: Path, cols: int = 6, max_frames: int = 36) -> None:
    if len(times) > max_frames:  # равномерно прореживаем
        step = len(times) / max_frames
        times = [times[int(i * step)] for i in range(max_frames)]
    tmp = out.parent / "_frames"
    tmp.mkdir(exist_ok=True)
    files = []
    for i, t in enumerate(times):
        f = tmp / f"{i:03d}.jpg"
        run(["-ss", f"{t + 0.15:.2f}", "-i", str(video), "-frames:v", "1",
             "-vf", f"scale=240:-2,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:"
                    f"text='{t:.1f}s':x=6:y=6:fontsize=18:fontcolor=yellow:box=1:boxcolor=black@0.6", str(f)])
        if f.exists():
            files.append(f)
    if not files:
        return
    inputs = sum((["-i", str(f)] for f in files), [])
    layout = "|".join(f"{'+'.join(['w0'] * (i % cols)) or '0'}_{'+'.join(['h0'] * (i // cols)) or '0'}"
                      for i in range(len(files)))
    if len(files) > 1:
        run([*inputs, "-filter_complex", f"xstack=inputs={len(files)}:layout={layout}:fill=black",
             "-frames:v", "1", "-q:v", "4", str(out)])
    else:
        files[0].rename(out)
    for f in tmp.glob("*.jpg"):
        f.unlink()
    tmp.rmdir()


def analyze(url: str, root: Path, author: str, cookies: str = "", browser: str = "") -> Path:
    vid = _slug(url)
    out = root / "style" / author / "videos" / vid
    out.mkdir(parents=True, exist_ok=True)
    print(f"Скачиваю {url} ...")
    video = download(url, out / "media", cookies, browser)
    st = probe(video)
    v = next(s for s in st["streams"] if s["codec_type"] == "video")
    dur = media_duration(video)
    num, den = (v.get("r_frame_rate") or "30/1").split("/")
    fps = round(float(num) / float(den or 1), 2)
    print("Ищу склейки...")
    cuts = detect_cuts(video)
    bounds = [0.0, *cuts, dur]
    shots = [round(b - a, 2) for a, b in zip(bounds, bounds[1:]) if b - a > 0.05]
    print("Громкость...")
    lufs = loudness(video)
    print("Расшифровка речи (faster-whisper)...")
    segs, lang = transcribe(video)
    n_words = sum(len(s["words"]) for s in segs)
    speech = sum(s["end"] - s["start"] for s in segs) or dur
    meta = {
        "url": url, "duration": round(dur, 2), "width": v.get("width"), "height": v.get("height"), "fps": fps,
        "cuts": [round(c, 2) for c in cuts], "n_shots": len(shots), "shot_lengths": shots,
        "avg_shot": round(sum(shots) / max(len(shots), 1), 2),
        "cuts_per_min": round(len(cuts) / dur * 60, 1) if dur else 0,
        "lufs": lufs, "language": lang, "words": n_words,
        "wpm": round(n_words / speech * 60, 1) if n_words else 0,
        "first_words_at": segs[0]["start"] if segs else None,
    }
    info_f = out / "media" / "source_info.json"
    if info_f.exists():
        meta["source"] = json.loads(info_f.read_text(encoding="utf-8"))
    (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [f"# Расшифровка ({lang or '?'})", ""]
    lines += [f"- `{s['start']:6.2f}–{s['end']:6.2f}` {s['text']}" for s in segs]
    (out / "transcript.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (out / "words.json").write_text(json.dumps(segs, ensure_ascii=False), encoding="utf-8")
    print("Раскадровка...")
    contact_sheet(video, bounds[:-1], out / "frames.jpg")
    a = out / "analysis.md"
    if not a.exists():
        title = (meta.get("source") or {}).get("title") or vid
        a.write_text(ANALYSIS_TEMPLATE.format(
            title=title, url=url, duration=dur, w=meta["width"], h=meta["height"], fps=fps,
            n_shots=meta["n_shots"], avg_shot=meta["avg_shot"], cuts_per_min=meta["cuts_per_min"],
            wpm=meta["wpm"], lufs=lufs), encoding="utf-8")
    print(f"\nГотово: {out}")
    return out
