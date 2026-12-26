"""Монтаж: каждый кадр режется ровно под своё место на таймлайне, затем склейка,
субтитры по словам озвучки, голос и музыка (с приглушением под голос)."""
from __future__ import annotations

import re
from pathlib import Path

from .ffmpeg import media_duration, run
from .project import Project, Shot, Word

FONTS_DIR = Path(__file__).resolve().parent.parent / "fonts"   # шрифты владельца (приватный репозиторий)
_DRUK = FONTS_DIR / "DrukWideCyr-Bold.otf"
FONT_FILE = str(_DRUK) if _DRUK.exists() else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MAIN_FONT = "Druk Wide Cyr" if _DRUK.exists() else "DejaVu Sans"   # стиль Артура: Druk Wide капсом
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def _frames(t: float, fps: int) -> int:
    return int(round(t * fps))


def _vf(p: Project) -> str:
    W, H, fps = p.settings.width, p.settings.height, p.settings.fps
    tail = f"setsar=1,fps={fps},format=yuv420p"
    if p.settings.fit == "blur":
        return (f"split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                f"boxblur=24:4,eq=brightness=-0.08[bg];"
                f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
                f"[bg][fg]overlay=(W-w)/2:(H-h)/2,{tail}")
    return f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},{tail}"


def _blur_boxes(vf: str, boxes: list[list[float]], W: int, H: int) -> str:
    """Размывает только указанные области готового кадра (логотипы букмекеров), остальное как есть."""
    if not boxes:
        return vf
    chain = f"{vf},split={len(boxes) + 1}[base]" + "".join(f"[b{i}]" for i in range(len(boxes)))
    cur = "[base]"
    for i, (x, y, w, h) in enumerate(boxes):
        bx, by = int(x * W) // 2 * 2, int(y * H) // 2 * 2
        bw, bh = max(int(w * W) // 2 * 2, 8), max(int(h * H) // 2 * 2, 8)
        r = max(1, min(20, min(bw, bh) // 4 - 1))  # радиус не больше половины цветовой плоскости, иначе ffmpeg падает
        chain += (f";[b{i}]crop={bw}:{bh}:{bx}:{by},boxblur={r}:3[k{i}];"
                  f"{cur}[k{i}]overlay={bx}:{by}[o{i}]")
        cur = f"[o{i}]"
    return chain + f";{cur}null"


def render_shot(p: Project, sh: Shot, text: str, out: Path) -> None:
    W, H, fps = p.settings.width, p.settings.height, p.settings.fps
    n = max(1, _frames(sh.end, fps) - _frames(sh.start, fps))
    enc = ["-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p"]
    src = Path(sh.file) if sh.file else None
    if src and src.exists() and src.suffix.lower() in IMAGE_EXT:
        # фото на весь экран: лёгкое приближение (12%) и плавное движение справа налево
        # (правило владельца 2026-11-28: нет видео - фото с небольшой анимацией справа налево)
        zoom = (f"zoompan=z=1.12:x='(iw-iw/zoom)*on/{n}':y='ih/2-(ih/zoom/2)'"
                f":d={n}:s={W}x{H}:fps={fps}")
        pre = (f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2}"
               if p.settings.fit != "blur" else
               f"split[a][b];[a]scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,"
               f"crop={W * 2}:{H * 2},boxblur=40:4[bg];[b]scale={W * 2}:{H * 2}:"
               f"force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
        run(["-i", str(src), "-frames:v", str(n), "-vf", f"{pre},{zoom},setsar=1,format=yuv420p",
             *enc, str(out)])
        return
    if src and src.exists():
        avail = media_duration(src) - sh.file_start
        loop = ["-stream_loop", "-1"] if avail < n / fps else []
        ss = ["-ss", f"{sh.file_start:.3f}"] if sh.file_start > 0 and not loop else []
        vf = _blur_boxes(_vf(p), sh.blur, W, H)
        run([*loop, *ss, "-i", str(src), "-frames:v", str(n), "-vf", vf, *enc, str(out)])
        return
    # заглушка: тёмный фон + текст сцены
    txt = out.with_suffix(".txt")
    txt.write_text(_wrap((text or sh.query).replace("—", "-").replace("–", "-"), 22 if H > W else 40),
                   encoding="utf-8")
    run(["-f", "lavfi", "-i", f"color=c=0x15171c:s={W}x{H}:r={fps}", "-frames:v", str(n),
         "-vf", f"drawtext=fontfile={FONT_FILE}:textfile={txt.name}:fontcolor=white@0.85:"
                f"fontsize={int(min(W, H) * 0.06)}:line_spacing=12:x=(w-tw)/2:y=(h-th)/2",
         *enc, out.name], cwd=out.parent)


def _wrap(text: str, width: int) -> str:
    lines, cur = [], ""
    for w in text.split():
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return "\n".join(lines + [cur])


# --------------------------------------------------------------- субтитры
def _ts(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _chunks(words: list[Word], scene_starts: list[float], max_words: int) -> list[tuple[float, float, str]]:
    out: list[list[Word]] = []
    cur: list[Word] = []
    for w in words:
        boundary = cur and any(cur[-1].start < s <= w.start + 0.01 for s in scene_starts)
        if cur and (len(cur) >= max_words or boundary or w.start - cur[-1].end > 0.45
                    or re.search(r"[.!?…,;:]$", cur[-1].text)):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    res = []
    for i, ch in enumerate(out):
        st, en = ch[0].start, ch[-1].end
        if i + 1 < len(out) and out[i + 1][0].start - en < 0.35:
            en = out[i + 1][0].start  # без мигания между фразами
        res.append((st, en, " ".join(w.text for w in ch)))
    return res


def write_ass(p: Project, out: Path) -> None:
    W, H = p.settings.width, p.settings.height
    vertical = H > W
    font = MAIN_FONT if p.settings.font in ("", "DejaVu Sans", "auto") else p.settings.font
    # вертикаль — как у Артура: одно слово строчными, мельче заголовков, y ≈ 0.8, лёгкая тень без обводки
    # крупно (≈64 px при 1080, правило владельца), базовая линия y ≈ 0.76 — выше подписи и кнопок Reels
    size = p.settings.font_size or (int(W * 0.059) if vertical else int(H * 0.058))
    margin_v = int(H * (0.24 if vertical else 0.07))
    outline, shadow = (0, 3) if vertical else (max(3, size // 14), 2)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{font},{size},&H00FFFFFF,&H0000E5FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},{shadow},2,{int(W * 0.08)},{int(W * 0.08)},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    starts = [s.start for s in p.scenes]
    hide = p.settings.subs_hide
    for st, en, txt in _chunks(p.words, starts, 1 if vertical else 6):
        if any(a - 0.01 <= st < b for a, b in hide):
            continue  # под крупным заголовком с теми же словами субтитры не дублируем
        txt = txt.replace("{", "(").replace("}", ")")
        # субтитры строчными (правило владельца): капс — только для заголовков Druk/Extenda
        txt = txt.replace("—", "-").replace("–", "-")  # на видео — обычный дефис (правило владельца)
        anim = "{\\fscx92\\fscy92\\t(0,80,\\fscx100\\fscy100)}" if vertical else "{\\fad(60,60)}"
        lines.append(f"Dialogue: 0,{_ts(st)},{_ts(en)},Main,,0,0,0,,{anim}{txt}")
    out.write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


# ------------------------------------------------------------------- сборка
def render_project(p: Project, pdir: Path, music: str = "", subtitles: bool | None = None) -> Path:
    work = pdir / "render"
    work.mkdir(parents=True, exist_ok=True)
    # хвост после последнего слова (правило владельца): последний кадр тянется, музыка затухает
    total = p.total or p.scenes[-1].end
    if p.words:
        total = max(total, p.words[-1].end + p.settings.tail)
    last = p.scenes[-1]
    if last.shots and last.shots[-1].end < total:
        last.shots[-1].end = total
    last.end = max(last.end, total)
    parts: list[Path] = []
    for s in p.scenes:
        for k, sh in enumerate(s.shots):
            out = work / f"shot_{s.index:03d}_{k}.mp4"
            print(f"  монтаж {s.index + 1}.{k + 1}: {sh.start:6.2f}–{sh.end:6.2f}s  {Path(sh.file).name if sh.file else 'заглушка'}")
            render_shot(p, sh, s.text, out)
            parts.append(out)
    lst = work / "shots.txt"
    lst.write_text("".join(f"file '{x.name}'\n" for x in parts), encoding="utf-8")
    run(["-f", "concat", "-safe", "0", "-i", lst.name, "-c", "copy", "video.mp4"], cwd=work)

    subs = p.settings.subtitles if subtitles is None else subtitles
    from .music import resolve as resolve_music
    music = resolve_music(music or p.settings.music, p.title)
    inputs = ["-i", "video.mp4"]
    vchain = "[0:v]null[v]"
    if subs and p.words:
        write_ass(p, work / "subs.ass")
        fd = f":fontsdir={FONTS_DIR}" if FONTS_DIR.is_dir() else ""
        vchain = f"[0:v]subtitles=subs.ass{fd}[v]"
    achain, amap = "", []
    idx = 1
    if p.voice_file:
        inputs += ["-i", str(Path(p.voice_file).resolve())]
        # голос выравниваем и дополняем тишиной до конца ролика - звук не короче видео
        voice = f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,loudnorm=I=-14:TP=-2,apad=whole_dur={total + 1:.2f}"
        idx += 1
    else:
        voice = ""
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(Path(music).resolve())]
        # треки разной громкости: сначала выравниваем до −14 LUFS, потом опускаем под голос; в конце затухание 2 с
        m = (f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{total + 2:.2f},"
             f"loudnorm=I=-14:TP=-2,volume={p.settings.music_db}dB,afade=t=out:st={max(total - 2, 0):.2f}:d=2")
        if voice:
            # музыка всегда одной громкости (без приглушения под голосом — правило владельца 2026-11-29);
            # голос уже −14 LUFS, музыка на music_db ниже; итог без динамической нормализации, только лимитер
            achain = (f"{voice}[va];{m}[mu];[va][mu]amix=inputs=2:duration=longest:normalize=0,"
                      f"alimiter=limit=0.89:level=false[a]")
        else:
            achain = f"{m}[a]"
        amap = ["-map", "[a]"]
    elif voice:
        achain = f"{voice},loudnorm=I=-14:TP=-1.5[a]"
        amap = ["-map", "[a]"]
    graph = ";".join(x for x in (vchain, achain) if x)
    final = pdir / "final.mp4"
    run([*inputs, "-filter_complex", graph, "-map", "[v]", *amap,
         "-c:v", "libx264", "-profile:v", "main", "-level", "4.0", "-preset", "medium", "-crf", "16",
         "-maxrate", "14000k", "-bufsize", "20000k", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "128k", "-ac", "2", "-ar", "44100", "-t", f"{total:.3f}", "-movflags", "+faststart",
         str(final.resolve())], cwd=work)
    write_credits(p, pdir / "sources.txt")
    return final


def write_credits(p: Project, out: Path) -> None:
    rows = []
    for s in p.scenes:
        for sh in s.shots:
            rows.append(f"{sh.start:7.2f}–{sh.end:7.2f}s  {sh.origin or '(заглушка)'}")
    out.write_text("Источники кадров (проверьте права перед публикацией):\n" + "\n".join(rows) + "\n",
                   encoding="utf-8")
