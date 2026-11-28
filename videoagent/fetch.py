"""Раскладка сцен на кадры, поиск кандидатов и скачивание нужных фрагментов."""
from __future__ import annotations

import math
import re
from pathlib import Path

import requests

from .ffmpeg import has_video, media_duration
from .project import Project, Shot
from .sources import search

PAD = 0.5  # запас при скачивании фрагмента


def split_into_shots(p: Project) -> None:
    """Длинные сцены режем на несколько кадров по max_shot секунд."""
    for s in p.scenes:
        if s.shots and all(sh.file for sh in s.shots):
            continue  # уже скачано — не трогаем
        n = max(1, math.ceil(s.duration / p.settings.max_shot - 0.15))
        step = s.duration / n
        s.shots = []
        for k in range(n):
            st = s.start + k * step
            src_start = None
            if s.source_start is not None:
                src_start = s.source_start + k * step  # из одного ролика — подряд
            s.shots.append(Shot(start=st, end=s.start + (k + 1) * step, query=s.query,
                                url=s.url, source_start=src_start))


# ----------------------------------------------------------- выбор момента
def _best_start(info: dict, need: float, used: list[float]) -> float:
    dur = info.get("duration") or 0
    if dur <= need + 1:
        return 0.0
    hi = dur - need - 0.5
    heat = info.get("heatmap") or []
    if heat:  # «самые пересматриваемые» моменты YouTube
        for h in sorted(heat, key=lambda x: -x.get("value", 0)):
            st = min(max(h["start_time"], 0.0), hi)
            if all(abs(st - u) > need + 1 for u in used):
                return st
    # иначе — пропускаем вступление, дальше равномерно
    base = min(max(dur * 0.15, 3.0), hi)
    st = base + len(used) * (need + 2.0)
    return st if st <= hi else (base * len(used)) % max(hi, 1)


# ----------------------------------------------------------- скачивание
def _download_direct(url: str, out: Path) -> Path:
    if Path(url).is_file():  # локальный файл
        return Path(url)
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with out.open("wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
    return out


YT_COOKIES = Path(__file__).resolve().parent.parent / "secrets" / "youtube_cookies.txt"


def default_cookies() -> str:
    """cookies отдельного YouTube-аккаунта владельца (secrets/youtube_cookies.txt, вне git), если есть.
    yt-dlp дописывает в cookie-файл, поэтому работаем с копией."""
    if not YT_COOKIES.exists():
        return ""
    import shutil
    import tempfile
    tmp = Path(tempfile.gettempdir()) / "videoagent_yt_cookies.txt"
    shutil.copy(YT_COOKIES, tmp)
    return str(tmp)


def _ydl_opts(p: Project, cookies: str, browser: str) -> dict:
    h = max(p.settings.width, p.settings.height)
    opts = {
        "quiet": True, "no_warnings": True, "noplaylist": True,
        "format": f"bv*[height<={h}][ext=mp4]/bv*[height<={h}]/b[height<={h}]/bv*/b",
        "retries": 3,
    }
    cookies = cookies or default_cookies()
    if cookies:
        opts["cookiefile"] = cookies
    if browser:
        opts["cookiesfrombrowser"] = (browser,)
    return opts


def _download_ytdlp(url: str, out_base: Path, need: float, start: float | None, used: list[float],
                    opts: dict) -> tuple[Path, float, dict]:
    import yt_dlp
    from yt_dlp.utils import download_range_func

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if info.get("_type") == "playlist" and info.get("entries"):
        info = next(e for e in info["entries"] if e)
    dur = info.get("duration") or 0
    st = start if start is not None else _best_start(info, need, used)
    for old in out_base.parent.glob(out_base.name + ".*"):
        old.unlink()
    o = dict(opts, outtmpl=str(out_base) + ".%(ext)s")
    file_start = st
    if dur > 90:  # длинный ролик — качаем только нужный кусок
        a, b = max(st - PAD, 0), st + need + PAD
        o["download_ranges"] = download_range_func(None, [(a, b)])
        o["force_keyframes_at_cuts"] = True
        file_start = st - a
    with yt_dlp.YoutubeDL(o) as ydl:
        ydl.process_ie_result(info, download=True)
    files = [f for f in out_base.parent.glob(out_base.name + ".*") if f.suffix != ".part"]
    if not files:
        raise RuntimeError("yt-dlp ничего не скачал")
    return files[0], file_start, info


FILE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".mp4", ".mov", ".webm", ".mkv"}


def _is_file_url(url: str) -> bool:
    return Path(url).is_file() or Path(url.split("?")[0]).suffix.lower() in FILE_EXT


def _is_direct(c: dict) -> bool:
    return bool(c.get("media_url"))


def fetch_project(p: Project, clips: Path, redo: bool = False, cookies: str = "",
                  browser: str = "", n_candidates: int = 6) -> None:
    clips.mkdir(parents=True, exist_ok=True)
    W, H = p.settings.width, p.settings.height
    opts = _ydl_opts(p, cookies, browser)
    used_pages: dict[str, list[float]] = {}   # страница -> какие моменты уже взяли
    cache: dict[tuple, list[dict]] = {}

    for s in p.scenes:
        for k, sh in enumerate(s.shots):
            tag = f"{s.index:03d}_{k}"
            if sh.file and Path(sh.file).exists() and not redo:
                used_pages.setdefault(sh.origin, []).append(sh.file_start)
                continue
            need = sh.duration
            print(f"[{s.index + 1}.{k + 1}] {need:4.1f}s  «{s.text[:45]}»  -> {sh.url or sh.query}")

            # 1) явная ссылка из сценария: прямая ссылка на фото/видеофайл или страница
            if sh.url and _is_file_url(sh.url):
                try:
                    ext = Path(sh.url.split("?")[0]).suffix.lower()
                    f = _download_direct(sh.url, clips / f"shot_{tag}{ext}")
                    sh.file, sh.file_start, sh.origin = str(f), sh.source_start or 0.0, sh.url
                    continue
                except Exception as e:
                    print(f"  ! не удалось скачать {sh.url}: {str(e)[:200]}")
            elif sh.url:
                try:
                    f, fs, _ = _download_ytdlp(sh.url, clips / f"shot_{tag}", need, sh.source_start,
                                               used_pages.get(sh.url, []), opts)
                    sh.file, sh.file_start, sh.origin = str(f), fs, sh.url
                    used_pages.setdefault(sh.url, []).append(sh.source_start or fs)
                    continue
                except Exception as e:
                    print(f"  ! не удалось скачать {sh.url}: {str(e)[:200]}")

            # 2) поиск по источникам
            sources = s.sources or p.settings.sources
            key = (sh.query, tuple(sources))
            if key not in cache:
                cands: list[dict] = []
                for src in sources:
                    cands += search(src, sh.query, W, H, n_candidates, text=s.text,
                                    max_minutes=p.settings.max_source_minutes)
                cache[key] = cands
            cands = cache[key]
            sh.candidates = [{k_: c[k_] for k_ in ("source", "url", "title", "duration")} for c in cands]
            # сначала — ещё не использованные ролики, стоки — с нужной длиной
            order = sorted(cands, key=lambda c: (c["url"] in used_pages,
                                                 _is_direct(c) and 0 < c["duration"] < need))
            for c in order:
                try:
                    if _is_direct(c):
                        ext = Path(c["media_url"].split("?")[0]).suffix or ".mp4"
                        f = _download_direct(c["media_url"], clips / f"shot_{tag}{ext}")
                        if not has_video(f):
                            raise RuntimeError("файл без видео")
                        d = media_duration(f)
                        prev = used_pages.get(c["url"], [])
                        fs = 0.0 if not prev else min(prev[-1] + need, max(d - need, 0))
                    else:
                        f, fs, _ = _download_ytdlp(c["url"], clips / f"shot_{tag}", need, None,
                                                   used_pages.get(c["url"], []), opts)
                    sh.file, sh.file_start, sh.origin = str(f), fs, c["url"]
                    used_pages.setdefault(c["url"], []).append(fs)
                    print(f"  ✓ {c['source']}: {c.get('title', '')[:60]}")
                    break
                except Exception as e:
                    print(f"  ! {c['source']} {c['url']}: {str(e)[:150]}")
            else:
                print("  ✗ ничего не нашлось — будет заглушка с текстом. "
                      "Поправьте query/url в project.json и запустите fetch ещё раз.")


def slug(text: str) -> str:
    s = re.sub(r"[^\w-]+", "_", text.lower()).strip("_")
    return s[:40] or "video"
