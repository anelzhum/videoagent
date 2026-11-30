"""Вырезает кусок горизонтального видео в вертикаль 9:16 (без вшитых субтитров снизу).
python3 tools/vcrop.py <папка героя> <jobs.txt>
jobs.txt: строки  имя raw-файл(без .mp4) от до центр_x(0-1) низ_y(0-1)   -> clips/<имя>.mp4
"""
import subprocess, sys, json
from pathlib import Path

hdir = Path(sys.argv[1]); (hdir / 'clips').mkdir(exist_ok=True)
for line in open(sys.argv[2]):
    if not line.strip() or line.startswith('#'): continue
    name, src, a, b, cx, ym = line.split()
    f = hdir / 'raw' / f'{src}.mp4'
    W, H = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height',
                                      '-of', 'json', str(f)], capture_output=True, text=True).stdout)['streams'][0].values()
    h = int(H * float(ym)) // 2 * 2; w = min(W, int(h * 9 / 16)) // 2 * 2
    x = max(0, min(W - w, int(W * float(cx) - w / 2)))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', a, '-to', b, '-i', str(f), '-vf',
                    f'crop={w}:{h}:{x}:0,scale=1080:1920:flags=lanczos,fps=30', '-an', '-c:v', 'libx264', '-crf', '18',
                    '-preset', 'veryfast', str(hdir / 'clips' / f'{name}.mp4')], check=True)
    print(name, f'{w}x{h}')
