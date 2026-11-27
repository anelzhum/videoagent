"""Разбор сценария.

Формат: каждая непустая строка — сцена (фраза диктора + подходящий видеоряд).
Строки, начинающиеся с '#', — заголовок/комментарии.
В квадратных скобках можно дать подсказки (по-русски или по-английски):

    [поиск: night city timelapse]    или [q: ...]       — что искать
    [ссылка: https://tiktok.com/...] или [url: ...]     — взять конкретное видео
    [с: 1:25]                        или [from: 85]     — с какой секунды брать
    [длит: 3]                        или [dur: 3]       — длительность сцены без озвучки
    [источник: youtube, pexels]      или [src: ...]     — где искать
    [голос: sv-SE-MattiasNeural]     или [voice: ...]   — другой голос для этой фразы

Текст в скобках не озвучивается и не попадает в субтитры.
"""
from __future__ import annotations

import re

from .project import Scene

_DIRECTIVE = re.compile(r"\[([^\]:]+):\s*([^\]]*)\]")

_KEYS = {
    "поиск": "query", "q": "query", "query": "query", "кадр": "query",
    "ссылка": "url", "url": "url", "link": "url",
    "с": "from", "from": "from", "start": "from", "старт": "from",
    "длит": "dur", "dur": "dur", "duration": "dur",
    "голос": "voice", "voice": "voice",
    "источник": "src", "src": "src", "source": "src",
}


def parse_time(value: str) -> float:
    """'85', '1:25', '0:01:25.5' -> секунды."""
    parts = [float(p) for p in value.strip().replace(",", ".").split(":")]
    sec = 0.0
    for p in parts:
        sec = sec * 60 + p
    return sec


def parse_script(text: str) -> tuple[str, list[Scene]]:
    title = ""
    scenes: list[Scene] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            if not title:
                title = line.lstrip("#").strip()
            continue
        scene = Scene(index=len(scenes), text="")
        for key, value in _DIRECTIVE.findall(line):
            kind = _KEYS.get(key.strip().lower())
            value = value.strip()
            if kind == "query":
                scene.query = value
            elif kind == "url":
                scene.url = value
            elif kind == "from":
                scene.source_start = parse_time(value)
            elif kind == "dur":
                scene.fixed_duration = parse_time(value)
            elif kind == "voice":
                scene.voice = value
            elif kind == "src":
                scene.sources = [s.strip().lower() for s in re.split(r"[,\s]+", value) if s.strip()]
        text = _DIRECTIVE.sub("", line)
        text = "".join(ch for ch in text if ord(ch) < 0x10000)  # эмодзи/флаги не озвучиваем
        scene.text = re.sub(r"\s+", " ", text).strip()
        if scene.text or scene.url or scene.query:
            scenes.append(scene)
    return title or "video", scenes
