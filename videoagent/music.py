"""Библиотека фоновой музыки владельца: music/<настроение>/*.m4a, каталог — music/README.md.

--music calm         -> трек из music/calm/ (выбор стабилен для одного проекта)
--music calm/calm_03 -> конкретный трек
--music путь/к/файлу -> любой файл
"""
from __future__ import annotations

import hashlib
from pathlib import Path

LIBRARY = Path(__file__).resolve().parent.parent / "music"
AUDIO_EXT = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".flac"}


def moods() -> list[str]:
    return sorted(d.name for d in LIBRARY.iterdir() if d.is_dir()) if LIBRARY.is_dir() else []


def resolve(value: str, seed: str = "") -> str:
    if not value:
        return ""
    p = Path(value)
    if p.is_file():
        return str(p.resolve())
    cand = LIBRARY / value
    if cand.is_dir():
        tracks = sorted(f for f in cand.iterdir() if f.suffix.lower() in AUDIO_EXT)
        if not tracks:
            raise SystemExit(f"В music/{value}/ нет треков")
        k = int(hashlib.sha1(seed.encode()).hexdigest(), 16) % len(tracks)
        print(f"  музыка: {value}/{tracks[k].name}")
        return str(tracks[k])
    for ext in AUDIO_EXT:
        f = (LIBRARY / value).with_suffix(ext)
        if f.is_file():
            return str(f)
    raise SystemExit(f"Музыка не найдена: {value}. Настроения: {', '.join(moods()) or 'нет'}")
