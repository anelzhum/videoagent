"""Нарезка вертикальных планов 1080×1920 из горизонтальных исходников + лист для проверки.
python3 tools/cut_vertical.py <cuts.json> <папка героя> <лист.jpg>
cuts.json: [{"n": имя, "src": файл, "ss": сек, "d": сек, "cx": центр кадра 0..1, "z": зум (1), "cy": 0..1, "delogo": [x,y,w,h] в px}]
Так логотип канала в углу уходит за край кропа. На листе - начало, середина и конец каждого плана.
"""
import json, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
cuts = json.load(open(sys.argv[1])); hd = Path(sys.argv[2]); sheet = sys.argv[3]
only = set(sys.argv[4:])
def go(c):
    out = hd / 'raw' / f"{c['n']}.mp4"
    if only and c['n'] not in only: return
    z, cx, cy = c.get('z', 1), c['cx'], c.get('cy', .5)
    dl = 'delogo=x={}:y={}:w={}:h={},'.format(*c['delogo']) if 'delogo' in c else ''
    vf = (f"{dl}crop=w='trunc(ih/{z}*9/16/2)*2':h='trunc(ih/{z}/2)*2':x='max(0,min(iw-ow,iw*{cx}-ow/2))':y='max(0,min(ih-oh,ih*{cy}-oh/2))',"
          "scale=1080:1920:flags=lanczos,setsar=1,fps=30")
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(c['ss']), '-t', str(c['d']), '-i', str(hd / c['src']), '-vf', vf, '-an',
                    '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-threads', '2', str(out)], check=True)
with ThreadPoolExecutor(4) as e: list(e.map(go, cuts))
from PIL import Image, ImageDraw
import io
W, HH = 150, 267
s = Image.new('RGB', (W * 12, (HH + 16) * ((len(cuts) + 3) // 4))); d = ImageDraw.Draw(s)
def fr(a):
    i, k, c = a; t = [0.04, c['d'] / 2, max(0, c['d'] - .12)][k]
    return a, subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t), '-i', str(hd / 'raw' / f"{c['n']}.mp4"), '-frames:v', '1', '-vf', f'scale={W}:{HH}', '-f', 'image2pipe', '-vcodec', 'png', '-'], capture_output=True).stdout
with ThreadPoolExecutor(6) as e:
    for (i, k, c), p in e.map(fr, [(i, k, c) for i, c in enumerate(cuts) for k in range(3)]):
        x, y = (i % 4) * 3 * W + k * W, (i // 4) * (HH + 16)
        if p: s.paste(Image.open(io.BytesIO(p)), (x, y + 16))
        if k == 0: d.text((x + 2, y + 2), f"{c['n']} {c['d']}s", fill='yellow')
s.save(sheet)
