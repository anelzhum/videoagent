"""Обёртки над ffmpeg/ffprobe."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


def run(args: list[str], cwd: Path | None = None) -> None:
    proc = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args],
                          capture_output=True, text=True, cwd=cwd)
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg: {proc.stderr.strip()[-2000:]}")


def probe(path: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True,
    )
    return json.loads(out.stdout or "{}")


def media_duration(path: Path) -> float:
    try:
        return float(probe(path)["format"]["duration"])
    except (KeyError, ValueError):
        return 0.0


def has_video(path: Path) -> bool:
    return any(s.get("codec_type") == "video" for s in probe(path).get("streams", []))


def silence(seconds: float, out: Path) -> None:
    run(["-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{seconds:.3f}",
         "-c:a", "libmp3lame", "-b:a", "96k", str(out)])


def concat_audio(parts: list[Path], out: Path) -> None:
    """Склейка кусков звука с разной частотой (TTS, тишина) в один mp3."""
    args: list[str] = []
    chains = []
    for i, part in enumerate(parts):
        args += ["-i", str(part)]
        chains.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=mono[a{i}]")
    graph = ";".join(chains) + ";" + "".join(f"[a{i}]" for i in range(len(parts))) + \
        f"concat=n={len(parts)}:v=0:a=1[out]"
    script = out.with_suffix(".filter")
    script.write_text(graph, encoding="utf-8")
    run([*args, "-filter_complex_script", str(script), "-map", "[out]",
         "-c:a", "libmp3lame", "-b:a", "192k", str(out)])


def check() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"Не найден {tool}. Установите ffmpeg: https://ffmpeg.org/download.html")
