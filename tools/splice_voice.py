"""Вклейка перезаписанных фраз в готовую озвучку.
python3 tools/splice_voice.py orig.mp3 out.mp3 fix.mp3 "o0-o1=f0-f1" ["o0-o1=f0-f1" ...]
Границы уточняются до минимума громкости в окне ±0.15 с. Между вставкой и продолжением — 0.12 с тишины."""
import subprocess, sys
import numpy as np
SR = 44100
def load(f):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768
def snap(x, t, win=0.15):
    a, b = max(0, int((t - win) * SR)), min(len(x), int((t + win) * SR))
    fr = int(0.01 * SR); seg = x[a:b]
    if len(seg) < fr * 2: return t
    e = np.convolve(seg ** 2, np.ones(fr) / fr, 'valid')
    return (a + int(np.argmin(e)) + fr // 2) / SR
orig, out, fix = sys.argv[1:4]
xo, xf = load(orig), load(fix)
parts, cur = [], 0.0
for spec in sys.argv[4:]:
    o, f = spec.split('=')
    o0, o1 = map(float, o.split('-')); f0, f1 = map(float, f.split('-'))
    o0, o1, f0, f1 = snap(xo, o0), snap(xo, o1), snap(xf, f0), snap(xf, f1)
    parts += [('o', cur, o0), ('f', f0, f1), ('s', 0, 0.12)]; cur = o1
parts.append(('o', cur, len(xo) / SR))
inp, flt, k = ['-i', orig, '-i', fix], [], 0
for kind, a, b in parts:
    if kind == 's':
        flt.append(f'anullsrc=r={SR}:cl=mono,atrim=0:{b}[p{k}]')
    else:
        src = 0 if kind == 'o' else 1
        flt.append(f'[{src}:a]aformat=sample_rates={SR}:channel_layouts=mono,atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS,'
                   f'afade=t=in:d=0.012,afade=t=out:st={max(0, b - a - 0.015):.3f}:d=0.015[p{k}]')
    k += 1
flt.append(''.join(f'[p{i}]' for i in range(k)) + f'concat=n={k}:v=0:a=1[a]')
subprocess.run(['ffmpeg', '-v', 'error', '-y', *inp, '-filter_complex', ';'.join(flt), '-map', '[a]', '-b:a', '192k', out], check=True)
print(out, round(float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', out], capture_output=True, text=True).stdout), 2))
