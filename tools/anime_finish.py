#!/usr/bin/env python3
"""Финал аниме-ролика: субтитры-перевод (мелко японский, ниже крупнее перевод), эхо в хвосте, -14 LUFS.

  python3 tools/anime_finish.py видео.mp4 звук.mp4 scripts/anime_ronaldo/subs_kk.txt out.mp4 --voice-end 32.75
"""
import argparse, json, os, re, subprocess, tempfile, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, SR = 1080, 1920, 48000
BOTTOM = 1440  # низ блока: выше подписи и кнопок Reels
MAXW = 760


def sub_png(jp, tr, path):
    if re.search(r"[\u3040-\u30ff\u4e00-\u9fff]", jp):
        f1 = ImageFont.truetype(f"{ROOT}/fonts/ShipporiMincho-Medium.ttf", 38)
    else:  # верхняя строка не по-японски (английский)
        f1 = ImageFont.truetype(f"{ROOT}/fonts/EBGaramond-Subs.ttf", 46)
    f2 = ImageFont.truetype(f"{ROOT}/fonts/EBGaramond-Subs.ttf", 62)
    lines = [(jp, f1, 58)] + [(x.strip(), f2, 68) for x in tr.split(" / ")]
    img = Image.new("RGBA", (W, H)); mask = Image.new("L", (W, H)); d = ImageDraw.Draw(mask)
    y = BOTTOM - sum(l[2] for l in lines)
    for text, font, lh in lines:
        w = d.textlength(text, font=font)
        if w > MAXW:
            raise SystemExit(f"не влезает ({w:.0f} px): {text}")
        d.text(((W - w) / 2, y), text, font=font, fill=255); y += lh
    soft = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.5)))
    shade = np.array(soft) * .85
    col = np.full((H, W, 3), 255, np.float32)
    if "EBGaramond" in f1.path:  # английская строка: жёлтая с тёмным контуром, чтобы читалась и на жёлтой форме
        top = BOTTOM - sum(l[2] for l in lines); a, b = top - 14, top + lines[0][2]
        line = Image.new("L", (W, H)); line.paste(mask.crop((0, a, W, b)), (0, a))
        hard = np.array(line.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) * .92
        glow = np.minimum(255, np.array(line.filter(ImageFilter.MaxFilter(13)).filter(ImageFilter.GaussianBlur(8)), np.float32) * 1.3) * .75
        shade = np.maximum(shade, np.maximum(hard, glow)); col[a:b] = (255, 221, 64)
    m = np.array(mask, np.float32) / 255  # текст поверх тени
    al = m + shade / 255 * (1 - m)
    rgb = col * (m / np.maximum(al, 1e-3))[..., None]
    img = Image.fromarray(np.dstack([rgb, al * 255]).clip(0, 255).round().astype(np.uint8), "RGBA")
    img.save(path)


def insert_frames(path, sec, ss, w=450, h=253):
    """Маленький настоящий кадр над текстом (фото или кусок видео): обрезан до 16:9, 24 к/с."""
    still = path.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))
    if not os.path.exists(path):
        raise SystemExit(f"нет файла вставки: {path}")
    raw = subprocess.run(["ffmpeg", "-v", "error", *([] if still else ["-ss", str(ss), "-t", str(sec)]), "-i", path, "-vf", f"fps=24,scale={w}:{h}:force_original_aspect_ratio=increase:flags=lanczos,crop={w}:{h}",
                          *(["-frames:v", "1"] if still else []), "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def end_video(path, bg, start, dur, out):
    """Финальные экраны по словам (формат - в scripts/anime_ronaldo/end_kk.txt) поверх кадра bg, с start до dur секунд."""
    mid = 0  # [60 0 960] - фото и текст вместе ровно по центру экрана (y = 960)
    near = 0  # [68 30] - до перевода 30 px вместо обычных 68: основной текст и фото опускаются к переводу
    words, cur, size = [], [[[]]], 48  # экран -> абзацы -> строки -> (слово, время)
    pics, wait = [], []  # вставки: (с, до, x, y, кадры); wait - вставки текущего экрана
    en = set()  # номера абзацев-переводов: мельче и серым, вплотную под основным текстом

    def flush(off, out):
        paras = [(q, n in en) for n, q in enumerate(cur) if q != [[]]]
        sz = lambda e: max(42, round(size * .74)) if e else size
        gaps = [0] + [(near or size) if e else round(size * 1.5) for _, e in paras[1:]]
        y = (1030 if en else 830) - (sum(len(q) * round(sz(e) * 1.42) for q, e in paras) + sum(gaps)) / 2 + (size - near if near else 0) / 2
        if mid:
            ph = max([s[1] + 65 for *_, s in wait] or [0]); y = mid + (ph - sum(len(q) * round(sz(e) * 1.42) for q, e in paras) - sum(gaps)) / 2
        elif any(s[1] > 400 for *_, s in wait):  # крупное фото: ставим по центру всё вместе, фото и текст
            y += (920 - (1030 if en else 830)) + (max(s[1] for *_, s in wait) + 65) / 2
        for a, b, p, ss, s in wait:
            fr = insert_frames(p, b - a, ss, *s); pics.append((a, b, (W - fr.shape[2]) // 2, round(y) - 65 - fr.shape[1], fr))
        wait.clear()
        for (q, e), gap in zip(paras, gaps):
            font = ImageFont.truetype(f"{ROOT}/fonts/EBGaramond-Subs.ttf", sz(e))
            lh, sp = round(sz(e) * 1.42), font.getlength(" ")
            y += gap
            for line in q:
                w = font.getlength(" ".join(x for x, _ in line)); x0 = (W - w) / 2
                if w > MAXW + 40:
                    raise SystemExit(f"не влезает ({w:.0f} px): {line}")
                for x, t in line:
                    m = Image.new("L", (int(font.getlength(x)) + 24, lh + 30)); ImageDraw.Draw(m).text((12, 4), x, font=font, fill=255)
                    words.append((t, off, round(x0) - 12, round(y) - 4, np.asarray(m, np.float32) / 255, 165 if e else 20, out)); x0 += font.getlength(x) + sp
                y += lh

    for r in open(path, encoding="utf-8").read().splitlines():
        if r.startswith("#"):
            continue
        if r.startswith("---"):
            v = r[3:].split(); flush(float(v[0]), float(v[1]) if len(v) > 1 else 1.5); cur = [[[]]]; en.clear()
        elif r.startswith("img "):  # img 41.9 46.3 | файл | с какой секунды файла (для видео) | 660x666 (размер)
            v = [x.strip() for x in r[4:].split("|")]
            wait.append((*map(float, v[0].split()), v[1], float(v[2]) if len(v) > 2 else 0, tuple(map(int, v[3].split('x'))) if len(v) > 3 else (450, 253)))
        elif r.startswith("["):
            size, near, mid = (*map(int, r.strip("[] ").split()), 0, 0)[:3]
        elif not r.strip():
            cur.append([[]])
        else:
            if "|" in r:  # абзац целиком в одну секунду
                t, r = r.split("|")
                if "en" in t:  # "34.6 en | ..." - перевод
                    t = t.replace("en", ""); en.add(len(cur) - 1)
                r = " / ".join(" ".join(f"{x}@{t.strip()}" for x in l.split()) for l in r.split(" / "))
            cur[-1] = [[(x.rsplit("@", 1)[0], float(x.rsplit("@", 1)[1])) for x in l.split()] for l in r.split(" / ")]
    base = np.asarray(Image.open(bg).convert("RGB"), np.float32)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                          "-c:v", "libx264", "-qp", "6", "-preset", "ultrafast", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    prev = data = None
    ease = lambda v: (lambda c: c * c * (3 - 2 * c))(min(1, max(0, v)))
    for i in range(round((dur - start) * 24)):
        t = start + i / 24
        al = [round(ease((t - w[0]) / .9) * (1 - ease((t - w[1]) / w[6])), 3) for w in words]
        al += [(round(ease((t - a) / .9 if n == 0 or pics[n - 1][1] < a - .1 else 1) * (1 - ease((t - b + .6) / .6 if n == len(pics) - 1 or pics[n + 1][0] > b + .1 else 0)), 3), min(int((t - a) * 24), len(q) - 1))
               if a <= t < b else (0, 0) for n, (a, b, _, _, q) in enumerate(pics)]
        if al != prev:
            f = base.copy()
            for (_, _, x, y, q), (k, n) in zip(pics, al[len(words):]):
                if k:
                    z = f[y:y + q.shape[1], x:x + q.shape[2]]; z += (q[n] - z) * k
            for (_, _, x, y, m, col, _), k in zip(words, al):
                if k:
                    z = f[y:y + m.shape[0], x:x + m.shape[1]]; z += (col - z) * (m * k)[..., None]
            data, prev = f.round().astype(np.uint8).tobytes(), al
        p.stdin.write(data)
    p.stdin.close(); p.wait()


def space(a, s, e, db=-12, rt=2.0):
    """Мягкое пространство (зал, без повторов голоса) на куске s-e секунд; хвост тает сам уже после фразы."""
    n0, n1 = int(s * SR), int(e * SR)
    t = np.arange(int(rt * 1.2 * SR)) / SR
    rng, L = np.random.default_rng(3), n1 - n0 + len(t)
    size = 1 << int(np.ceil(np.log2(L)))
    q = np.fft.rfftfreq(size, 1 / SR)
    tone = 1 / (1 + (q / 3000) ** 2) * (q / 250) ** 2 / (1 + (q / 250) ** 2)
    env = np.minimum(1, np.minimum(np.arange(n1 - n0), np.arange(n1 - n0)[::-1]) / (.05 * SR))
    for c in range(2):
        ir = rng.normal(size=len(t)) * np.exp(-t * 6.9 / rt) * np.clip(t / .03, 0, 1)
        dry = a[n0:n1, c] * env
        wet = np.fft.irfft(np.fft.rfft(dry, size) * np.fft.rfft(ir, size) * tone, size)[:L]
        k = np.sqrt((dry ** 2).mean()) / np.sqrt((wet[:n1 - n0] ** 2).mean()) * 10 ** (db / 20)
        m = min(L, len(a) - n0); a[n0:n0 + m, c] += (wet[:m] * k).astype(np.float32)


def tail(src, dst, voice_end, hold=0, music=None, narr=None, spaces=()):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout) + hold
    n = int(dur * SR); a = np.pad(a, ((0, max(0, n - len(a))), (0, 0)))[:n]
    for sp in spaces:
        space(a, *sp)
    if voice_end:
        s, e = int((voice_end - 3) * SR), n
        t = np.arange(int(3.5 * SR)) / SR
        rng = np.random.default_rng(1)
        size = 1 << int(np.ceil(np.log2(e - s + len(t))))
        for c in range(2):
            ir = rng.normal(size=len(t)) * np.exp(-t * 2.0); ir /= np.sqrt((ir ** 2).sum())
            sp = np.fft.rfft(a[s:e, c] * np.minimum(1, np.arange(e - s) / SR), size)
            fr = np.fft.rfftfreq(size, 1 / SR)
            wet = np.fft.irfft(sp * np.fft.rfft(ir, size) / (1 + (fr / 3500) ** 2), size)[:e - s]
            ramp = np.clip((np.arange(e - s) / SR - 2.5) / .8, 0, 1)
            a[s:e, c] += (wet * ramp * .5).astype(np.float32)
        a[-int(.8 * SR):] *= np.linspace(1, 0, int(.8 * SR))[:, None]
    if narr:  # закадровый голос: файл, с какой секунды, громкость в дБ
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", narr[0], "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        i = int(float(narr[1]) * SR)
        m = np.frombuffer(raw, np.float32).reshape(-1, 2)[:n - i]
        a[i:i + len(m)] += m * 10 ** (float(narr[2]) / 20)
    if music:  # файл, откуда, с какой секунды ролика, громкость в дБ
        path, ss, at, db = music[0], float(music[1]), float(music[2]), float(music[3])
        i = int(at * SR)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str((n - i) / SR), "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        m = np.frombuffer(raw, np.float32).reshape(-1, 2)[:n - i].copy()
        t = np.arange(len(m)) / SR
        m *= (np.clip(t / 2.5, 0, 1) * np.clip((len(m) / SR - t) / 1.2, 0, 1) * 10 ** (db / 20))[:, None].astype(np.float32)
        if len(music) > 5:  # с этой секунды ролика музыка плавно громче на столько дБ (голос закончился)
            m *= (10 ** (np.clip((t + at - float(music[4])) / 1.5, 0, 1) * float(music[5]) / 20))[:, None].astype(np.float32)
        a[i:i + len(m)] += m
    with wave.open(dst, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def main():
    p = argparse.ArgumentParser()
    for x in ("video", "audio", "subs", "out"):
        p.add_argument(x)
    p.add_argument("--voice-end", type=float, default=0)
    p.add_argument("--end", help="файл с абзацами для белого экрана в конце")
    p.add_argument("--end-from", type=float, default=34.5, help="с какой секунды идёт финальный экран (фон уже белый)")
    p.add_argument("--music", nargs=4, metavar=("ФАЙЛ", "ОТКУДА", "КОГДА", "ДБ"), help="музыка под финальный экран")
    p.add_argument("--narr", nargs=3, metavar=("ФАЙЛ", "КОГДА", "ДБ"), help="закадровый голос (tools/anime_voice.py)")
    p.add_argument("--hold", type=float, default=0, help="продлить последний кадр, с")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        tail(a.audio, f"{td}/a.wav", a.voice_end, a.hold, a.music, a.narr)
        m = subprocess.run(["ffmpeg", "-i", f"{td}/a.wav", "-af", "loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
        j = json.loads(m[m.rindex("{"):])
        ln = "loudnorm=I=-14:TP=-1.2:LRA=20:" + ":".join(f"measured_{k}={j['input_' + v]}" for k, v in (("I", "i"), ("TP", "tp"), ("LRA", "lra"), ("thresh", "thresh"))) + f":offset={j['target_offset']}"
        inp, f, last = [], [f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,tpad=stop_mode=clone:stop_duration={a.hold}[v0]"], "v0"
        rows = [r for r in open(a.subs, encoding="utf-8").read().splitlines() if r.strip() and not r.startswith("#")]
        for i, r in enumerate(rows, 1):
            t, jp, tr = (x.strip() for x in r.split("|"))
            s, e = map(float, t.split())
            sub_png(jp, tr, f"{td}/{i}.png")
            inp += ["-loop", "1", "-framerate", "24", "-t", f"{e - s:.3f}", "-i", f"{td}/{i}.png"]
            f.append(f"[{i}:v]format=rgba,fade=t=in:st=0:d=0.12:alpha=1,fade=t=out:st={e - s - .15:.2f}:d=0.15:alpha=1,setpts=PTS+{s}/TB[s{i}];[{last}][s{i}]overlay=0:0:enable='between(t,{s},{e})':eof_action=pass[v{i}]")
            last = f"v{i}"
        n = len(rows) + 1
        if a.end:
            src = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", a.video], capture_output=True, text=True).stdout)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.3", "-i", a.video, "-update", "1", "-vf", f"scale={W}:{H}", f"{td}/bg.png"], check=True)
            end_video(a.end, f"{td}/bg.png", a.end_from, src + a.hold, f"{td}/end.mp4")
            inp += ["-i", f"{td}/end.mp4"]
            f.append(f"[{last}]trim=0:{a.end_from},setpts=PTS-STARTPTS,format=yuv420p[m];[{n}:v]setsar=1,format=yuv420p[e];[m][e]concat=n=2:v=1[ve]")
            last = "ve"; n += 1
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, *inp, "-i", f"{td}/a.wav", "-filter_complex", ";".join(f), "-map", f"[{last}]", "-map", f"{n}:a",
                        "-af", ln, "-ar", "48000", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", a.out], check=True)


if __name__ == "__main__":
    main()
