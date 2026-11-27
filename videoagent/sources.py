"""Поиск видео по запросу.

Источники:
  pexels    — бесплатные стоки, нужен PEXELS_API_KEY (pexels.com/api)
  pixabay   — бесплатные стоки, нужен PIXABAY_API_KEY (pixabay.com/api/docs)
  youtube   — поиск YouTube через yt-dlp
  shorts    — то же, но только вертикальные ролики до 60 сек
  local     — ваша папка с клипами (VIDEOAGENT_LIBRARY), поиск по именам файлов

TikTok и Instagram не дают поиска без авторизации, поэтому их ролики
подключаются ссылкой в сценарии: [url: https://www.tiktok.com/@.../video/...]
(скачивает yt-dlp; для Instagram может понадобиться --cookies-from-browser).
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import requests

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi"}


def _pick_file(files: list[dict], w: int, h: int) -> dict | None:
    """Выбирает файл ближайшего к нужному разрешения (не меньше, если можно)."""
    files = [f for f in files if f.get("link") or f.get("url")]
    if not files:
        return None
    target = max(w, h)

    def score(f):
        size = max(f.get("width") or 0, f.get("height") or 0)
        return (size < target * 0.7, abs(size - target))

    return sorted(files, key=score)[0]


def search_pexels(query: str, w: int, h: int, n: int = 6) -> list[dict]:
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        return []
    orient = "portrait" if h > w else "landscape"
    r = requests.get(
        "https://api.pexels.com/videos/search",
        params={"query": query, "per_page": n, "orientation": orient},
        headers={"Authorization": key}, timeout=30,
    )
    r.raise_for_status()
    out = []
    for v in r.json().get("videos", []):
        f = _pick_file(v.get("video_files", []), w, h)
        if f:
            out.append({"source": "pexels", "url": v.get("url", ""), "media_url": f["link"],
                        "duration": v.get("duration", 0), "title": query,
                        "width": f.get("width"), "height": f.get("height")})
    return out


def search_pixabay(query: str, w: int, h: int, n: int = 6) -> list[dict]:
    key = os.environ.get("PIXABAY_API_KEY")
    if not key:
        return []
    r = requests.get("https://pixabay.com/api/videos/",
                     params={"key": key, "q": query[:100], "per_page": max(n, 3)}, timeout=30)
    r.raise_for_status()
    out = []
    for v in r.json().get("hits", []):
        files = [dict(link=f.get("url"), **f) for f in (v.get("videos") or {}).values()]
        f = _pick_file(files, w, h)
        if f:
            out.append({"source": "pixabay", "url": v.get("pageURL", ""), "media_url": f["link"],
                        "duration": v.get("duration", 0), "title": v.get("tags", query),
                        "width": f.get("width"), "height": f.get("height")})
    return out


def search_youtube(query: str, w: int, h: int, n: int = 6, shorts: bool = False,
                   max_minutes: float = 30) -> list[dict]:
    import yt_dlp

    q = f"{query} #shorts" if shorts else query
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"ytsearch{n * 2}:{q}", download=False)
    out = []
    for e in info.get("entries") or []:
        dur = e.get("duration") or 0
        url = e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}"
        if shorts and not (0 < dur <= 65 or "/shorts/" in url):
            continue
        if not shorts and (dur < 5 or dur > max_minutes * 60):
            continue
        if e.get("live_status") in ("is_live", "is_upcoming"):
            continue
        out.append({"source": "shorts" if shorts else "youtube", "url": url, "media_url": "",
                    "duration": dur, "title": e.get("title", "")})
        if len(out) >= n:
            break
    return out


def search_local(query: str, text: str = "", n: int = 6) -> list[dict]:
    root = os.environ.get("VIDEOAGENT_LIBRARY")
    if not root or not Path(root).is_dir():
        return []
    terms = {t for t in re.findall(r"[a-zа-яё0-9]+", f"{query} {text}".lower()) if len(t) > 2}
    scored = []
    for f in Path(root).rglob("*"):
        if f.suffix.lower() not in VIDEO_EXT:
            continue
        name = set(re.findall(r"[a-zа-яё0-9]+", str(f.relative_to(root)).lower()))
        hits = sum(1 for t in terms if any(t[:5] == nm[:5] for nm in name))
        if hits:
            scored.append((hits, f))
    scored.sort(key=lambda x: -x[0])
    return [{"source": "local", "url": str(f), "media_url": str(f), "duration": 0, "title": f.stem}
            for _, f in scored[:n]]


def search(source: str, query: str, w: int, h: int, n: int = 6, text: str = "",
           max_minutes: float = 30) -> list[dict]:
    try:
        if source == "pexels":
            return search_pexels(query, w, h, n)
        if source == "pixabay":
            return search_pixabay(query, w, h, n)
        if source == "youtube":
            return search_youtube(query, w, h, n, max_minutes=max_minutes)
        if source == "shorts":
            return search_youtube(query, w, h, n, shorts=True)
        if source == "local":
            return search_local(query, text, n)
    except Exception as e:  # сеть, лимиты, изменения API — не валим весь проект
        print(f"  ! {source}: {e.__class__.__name__}: {str(e)[:150]}")
        return []
    print(f"  ! неизвестный источник: {source}")
    return []
