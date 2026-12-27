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
    f1 = ImageFont.truetype(f"{ROOT}/fonts/ShipporiMincho-Medium.ttf", 38)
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
    img.paste((0, 0, 0, 255), (0, 0), soft.point(lambda v: int(v * .85)))
    img.paste((255, 255, 255, 255), (0, 0), mask)
    img.putalpha(Image.fromarray(np.maximum(np.array(mask), (np.array(soft) * .85).astype(np.uint8))))
    img.save(path)


def end_png(big, small, path):
    img = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(img); ink = (22, 34, 66, 255)
    for text, size, y in ((big, 190, 640), (small, 62, 880)):
        font = ImageFont.truetype(f"{ROOT}/fonts/EBGaramond-Subs.ttf", size)
        w = d.textlength(text, font=font)
        if w > MAXW:
            raise SystemExit(f"не влезает ({w:.0f} px): {text}")
        d.text(((W - w) / 2, y), text, font=font, fill=ink)
    img.save(path)


def tail(src, dst, voice_end, hold=0):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.float32).reshape(-1, 2).copy()
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout) + hold
    n = int(dur * SR); a = np.pad(a, ((0, max(0, n - len(a))), (0, 0)))[:n]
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
    with wave.open(dst, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())


def main():
    p = argparse.ArgumentParser()
    for x in ("video", "audio", "subs", "out"):
        p.add_argument(x)
    p.add_argument("--voice-end", type=float, default=0)
    p.add_argument("--end-text", nargs=2, metavar=("КРУПНО", "МЕЛКО"), help="надпись на белом экране в конце")
    p.add_argument("--end-at", type=float, default=34.3)
    p.add_argument("--hold", type=float, default=0, help="продлить последний кадр, с")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        tail(a.audio, f"{td}/a.wav", a.voice_end, a.hold)
        m = subprocess.run(["ffmpeg", "-i", f"{td}/a.wav", "-af", "loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
        j = json.loads(m[m.rindex("{"):])
        ln = "loudnorm=I=-14:TP=-1.2:LRA=20:" + ":".join(f"measured_{k}={j['input_' + v]}" for k, v in (("I", "i"), ("TP", "tp"), ("LRA", "lra"), ("thresh", "thresh"))) + f":offset={j['target_offset']}"
        inp, f, last = [], [f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,tpad=stop_mode=clone:stop_duration={a.hold}[v0]"], "v0"
        rows = [r for r in open(a.subs, encoding="utf-8").read().splitlines() if r.strip() and not r.startswith("#")]
        for i, r in enumerate(rows, 1):
            t, jp, tr = (x.strip() for x in r.split("|"))
            s, e = map(float, t.split())
            sub_png(jp, tr, f"{td}/{i}.png")
            inp += ["-loop", "1", "-framerate", "24", "-t", str(e), "-i", f"{td}/{i}.png"]
            f.append(f"[{i}:v]format=rgba,fade=t=in:st={s}:d=0.12:alpha=1,fade=t=out:st={e - .15:.2f}:d=0.15:alpha=1[s{i}];[{last}][s{i}]overlay=0:0:enable='between(t,{s},{e})':eof_action=pass[v{i}]")
            last = f"v{i}"
        n = len(rows) + 1
        if a.end_text:
            end_png(*a.end_text, f"{td}/end.png")
            inp += ["-loop", "1", "-framerate", "24", "-t", "60", "-i", f"{td}/end.png"]
            f.append(f"[{n}:v]format=rgba,fade=t=in:st={a.end_at}:d=0.5:alpha=1[e];[{last}][e]overlay=0:0:enable='gte(t,{a.end_at})':shortest=1[ve]")
            last = "ve"; n += 1
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, *inp, "-i", f"{td}/a.wav", "-filter_complex", ";".join(f), "-map", f"[{last}]", "-map", f"{n}:a",
                        "-af", ln, "-ar", "48000", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", a.out], check=True)


if __name__ == "__main__":
    main()
