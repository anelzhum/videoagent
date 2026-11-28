"""videoagent — сценарий -> видеоряд -> готовый ролик.

  videoagent plan   сценарий.txt -o projects/my   # разбивка, запросы, озвучка, таймлайн
  videoagent fetch  projects/my                   # поиск и скачивание кадров
  videoagent render projects/my                   # монтаж final.mp4
  videoagent make   сценарий.txt -o projects/my   # всё сразу
  videoagent search "night city" -s youtube       # проверить поиск
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import ffmpeg
from .fetch import fetch_project, slug, split_into_shots
from .project import Project, Settings
from .queries import assign_queries
from .render import render_project
from .script import parse_script
from .sources import search
from .voice import build_timeline

SUB_FONTS = {"druk": "auto", "montserrat": "Montserrat Black", "soyuz": "Soyuz Grotesk"}
FORMATS = {"vertical": (1080, 1920), "horizontal": (1920, 1080), "square": (1080, 1080)}


def _saved_voices() -> dict:
    """voices.json рядом с проектом или в текущей папке: {"default": имя, "elevenlabs": {имя: id}}."""
    import json
    for d in (Path.cwd(), Path(__file__).resolve().parent.parent):
        f = d / "voices.json"
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
    return {}


def _resolve_eleven(a) -> str:
    saved = _saved_voices()
    lib = saved.get("elevenlabs", {})
    if a.eleven_voice:
        return lib.get(a.eleven_voice, a.eleven_voice)
    if a.edge or a.audio or a.no_voice:
        return ""
    name = saved.get("by_language", {}).get(getattr(a, "lang", "ru")) or saved.get("default", "")
    return lib.get(name, "")


def _pfile(pdir: Path) -> Path:
    return pdir / "project.json"


def cmd_plan(a) -> Path:
    text = Path(a.script).read_text(encoding="utf-8")
    title, scenes = parse_script(text)
    if not scenes:
        sys.exit("В сценарии нет сцен.")
    pdir = Path(a.out or f"projects/{slug(title)}")
    pdir.mkdir(parents=True, exist_ok=True)
    w, h = FORMATS[a.format]
    eleven = _resolve_eleven(a)
    st = Settings(width=w, height=h, fps=a.fps, voice=a.voice, rate=a.rate,
                  tts="elevenlabs" if eleven else "edge", eleven_voice=eleven,
                  eleven_model=a.eleven_model,
                  audio=str(Path(a.audio).resolve()) if a.audio else "",
                  max_shot=a.max_shot, sources=[s.strip() for s in a.sources.split(",") if s.strip()],
                  fit=a.fit, subtitles=not a.no_subs, font=SUB_FONTS[a.sub_font],
                  music=a.music or "")
    p = Project(title=title, settings=st, scenes=scenes)

    print(f"Сцен: {len(scenes)}. Подбираю поисковые запросы...")
    alts = assign_queries(title, scenes, use_claude=not a.no_claude)
    mode = "audio" if a.audio else ("none" if a.no_voice else "tts")
    print({"audio": "Привязываю сцены к вашей озвучке...", "tts": "Озвучиваю...",
           "none": "Без озвучки: тайминг по скорости чтения."}[mode])
    build_timeline(p, pdir, mode)
    split_into_shots(p)
    for s in p.scenes:
        if s.index in alts:
            for sh in s.shots[1:]:  # разные кадры внутри сцены — разные запросы
                i = s.shots.index(sh)
                sh.query = alts[s.index][i % len(alts[s.index])]
    p.save(_pfile(pdir))
    print_plan(p)
    print(f"\nПроект: {_pfile(pdir)}  (можно поправить query/url/source_start перед fetch)")
    return pdir


def print_plan(p: Project) -> None:
    print(f"\n{'#':>3} {'время':>13}  {'кадров':>6}  запрос / ссылка  |  текст")
    for s in p.scenes:
        q = s.url or s.query
        print(f"{s.index + 1:>3} {s.start:6.2f}–{s.end:6.2f}  {len(s.shots):>6}  {q[:32]:<32} | {s.text[:50]}")
    print(f"Итого: {p.total:.1f} c")


def cmd_fetch(a) -> None:
    pdir = Path(a.project)
    p = Project.load(_pfile(pdir))
    split_into_shots(p)
    try:
        fetch_project(p, pdir / "clips", redo=a.redo, cookies=a.cookies, browser=a.cookies_from_browser)
    finally:
        p.save(_pfile(pdir))
    miss = sum(1 for s in p.scenes for sh in s.shots if not sh.file)
    total = sum(len(s.shots) for s in p.scenes)
    print(f"\nСкачано {total - miss}/{total} кадров.")


def cmd_render(a) -> None:
    pdir = Path(a.project)
    p = Project.load(_pfile(pdir))
    out = render_project(p, pdir, music=a.music, subtitles=False if a.no_subs else None)
    print(f"\nГотово: {out}  ({p.total:.1f} c)")


def cmd_make(a) -> None:
    pdir = cmd_plan(a)
    a.project = str(pdir)
    cmd_fetch(a)
    cmd_render(a)


def cmd_search(a) -> None:
    w, h = FORMATS[a.format]
    for c in search(a.source, a.query, w, h, a.n):
        print(f"{c['source']:8} {c.get('duration', 0):>5}s  {c['url']}  {c.get('title', '')[:60]}")


def main(argv: list[str] | None = None) -> None:
    ffmpeg.check()
    ap = argparse.ArgumentParser(prog="videoagent", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def plan_args(sp):
        sp.add_argument("script", help="файл сценария (.txt)")
        sp.add_argument("-o", "--out", help="папка проекта")
        sp.add_argument("-f", "--format", choices=FORMATS, default="vertical")
        sp.add_argument("--fps", type=int, default=30)
        sp.add_argument("--voice", default="ru-RU-DmitryNeural",
                        help="голос edge-tts (ru-RU-SvetlanaNeural, ru-RU-DmitryNeural, en-US-...)")
        sp.add_argument("--rate", default="+0%", help="скорость речи, напр. +10%%")
        sp.add_argument("--eleven-voice", help="голос ElevenLabs (имя или voice_id); нужен ELEVENLABS_API_KEY")
        sp.add_argument("--lang", choices=["ru", "kk"], default="ru",
                        help="язык ролика: ru — голос «Артур рус», kk — «Артур каз» (voices.json)")
        sp.add_argument("--edge", action="store_true", help="бесплатный голос edge-tts вместо ElevenLabs")
        sp.add_argument("--eleven-model", default="eleven_v3",
                        help="модель ElevenLabs: eleven_v3 (лучшая), eleven_multilingual_v2, eleven_flash_v2_5")
        sp.add_argument("--audio", help="своя озвучка (mp3/wav) вместо синтеза")
        sp.add_argument("--no-voice", action="store_true", help="без озвучки")
        sp.add_argument("--sources", default="pexels,youtube",
                        help="где искать: pexels,pixabay,youtube,shorts,local")
        sp.add_argument("--max-shot", type=float, default=4.0, help="макс. длина одного кадра, сек")
        sp.add_argument("--fit", choices=["crop", "blur"], default="crop")
        sp.add_argument("--sub-font", choices=list(SUB_FONTS), default="druk",
                        help="шрифт субтитров (всегда строчными): druk, montserrat, soyuz")
        sp.add_argument("--no-claude", action="store_true", help="не использовать Claude для запросов")

    def common(sp):
        sp.add_argument("--music", default="",
                        help="фоновая музыка: настроение из music/ (calm), music/<настроение>/<трек> или файл")
        sp.add_argument("--no-subs", action="store_true", help="без субтитров")

    def fetch_args(sp):
        sp.add_argument("--redo", action="store_true", help="перекачать всё заново")
        sp.add_argument("--cookies", default="", help="cookies.txt (Instagram/TikTok)")
        sp.add_argument("--cookies-from-browser", default="", help="chrome / firefox / safari ...")

    sp = sub.add_parser("plan", help="разбить сценарий, озвучить, построить таймлайн")
    plan_args(sp); common(sp); sp.set_defaults(fn=cmd_plan)
    sp = sub.add_parser("fetch", help="найти и скачать кадры")
    sp.add_argument("project"); fetch_args(sp); sp.set_defaults(fn=cmd_fetch)
    sp = sub.add_parser("render", help="смонтировать final.mp4")
    sp.add_argument("project"); common(sp); sp.set_defaults(fn=cmd_render)
    sp = sub.add_parser("make", help="plan + fetch + render")
    plan_args(sp); common(sp); fetch_args(sp); sp.set_defaults(fn=cmd_make)
    sp = sub.add_parser("analyze", help="разобрать референсный ролик (стиль, монтаж, речь)")
    sp.add_argument("url", help="ссылка (Instagram/TikTok/YouTube) или файл")
    sp.add_argument("--author", default="arthur", help="чей стиль собираем (папка style/<author>)")
    sp.add_argument("--cookies", default="")
    sp.add_argument("--cookies-from-browser", default="")
    sp.set_defaults(fn=lambda a: __import__("videoagent.analyze", fromlist=["x"]).analyze(
        a.url, Path.cwd(), a.author, a.cookies, a.cookies_from_browser))
    sp = sub.add_parser("voices", help="список голосов ElevenLabs")
    sp.set_defaults(fn=lambda a: [print(f"{v['voice_id']}  {v['name']}  {v.get('labels', {})}")
                                  for v in __import__("videoagent.voice", fromlist=["x"]).eleven_voices()])
    sp = sub.add_parser("search", help="проверить поиск")
    sp.add_argument("query"); sp.add_argument("-s", "--source", default="youtube")
    sp.add_argument("-n", type=int, default=6)
    sp.add_argument("-f", "--format", choices=FORMATS, default="vertical")
    sp.set_defaults(fn=cmd_search)

    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
