"""Итоги года: вопрос-ответ + монтаж в бит. python3 tools/itogi_build.py <папка raw> <трек> <выход.mp4>
Субтитры исходников срезаются кадрированием (y0, h - доли высоты, x0 - доля ширины)."""
import subprocess, sys, os, tempfile
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
RAW, TRACK, OUT = sys.argv[1:4]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# ролик, начало, сколько секунд исходника, длина в монтаже, y0, h, x0
P, U, A = 'DhDO16uxGMJ', 'DbRCQqQx90l', 'DhSYR1sNtS3'
SHOTS = [
 (P, 152.25, 1.6, 2.3, 0, .685, .12),          # вопрос: Артур в парке
 (P, 147.35, 1.5, 2.7, .03, .655, .20),        # ответ: Замира и Амин, горное озеро
 (U, 22.05, 1.9, 1.3, 0, .665, .12),           # самолёт
 (U, 29.05, 1.4, 1.3, 0, .665, .20),           # аэропорт
 (U, 20.45, 1.3, 1.3, .03, .635, .22),         # дорога в Хьюстон
 (U, 68.05, 1.4, 1.3, .05, .615, .25),         # Мексика, друзья
 ('DayMbBMxgHa', 47.3, 1.2, 1.3, .03, .70, .12),  # костюм
 ('DghWPFlN6Qo', 32.95, .8, 1.3, 0, .59, .20),    # дети академии у самолёта
 (P, 109.05, 1.5, 1.3, 0, .685, .315),          # Замира и Амин дома
 ('Dgch8lpo5O6', 14.7, 2.4, 2.6, 0, 1, 0),     # Амин пополз
 (A, 42.35, 1.4, 1.3, .17, .83, .10),          # ата
 (A, 44.8, 1.4, 1.3, .17, .83, .10),           # әже
 (A, 46.75, .6, 1.3, .17, .83, .10),           # ата смеётся
 (P, 146.05, 1.2, 1.3, 0, .685, .10),          # зимняя прогулка
 (P, 168.3, 1.8, 1.7, .10, .585, .20),         # танцуют втроём
 (P, 175.9, 2.8, 4.0, .10, .585, .20),         # поднимает Амина - финал
]
def sh(*a): subprocess.run(a, check=True)
def beats(path):
    sr, hop = 22050, 512
    x = np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',path,'-t','60','-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True,check=True).stdout, np.float32)
    n = (len(x)-2048)//hop
    S = np.log1p(10*np.abs(np.fft.rfft(np.stack([x[i*hop:i*hop+2048] for i in range(n)])*np.hanning(2048))))
    o = np.maximum(np.diff(S, axis=0), 0).sum(1)
    w = np.array([o[max(0,i-20):i+20].mean() for i in range(len(o))])
    return [(i+1)*hop/sr for i in range(3, len(o)-3) if o[i] == o[i-3:i+4].max() and o[i] > 1.3*w[i]]
b = beats(TRACK); start = b[0] if b else 0; start = max(0, start-.05); b = [t-start for t in b]
cuts, t = [0], 0
for s in SHOTS:
    t = cuts[-1] + s[3]
    near = min(b, key=lambda q: abs(q-t), default=t)
    cuts.append(round((near if abs(near-t) < .3 and s is not SHOTS[-1] else t)*30)/30)
tmp = tempfile.mkdtemp()
def cut(i):
    s, ss, src, _, y, h, x = SHOTS[i]; d = cuts[i+1]-cuts[i]; k = max(1, d/src*1.02)
    sh('ffmpeg','-v','error','-y','-ss',str(ss),'-t',str(src),'-i',f'{RAW}/{s}.mp4','-an','-vf',
       f"crop=iw*{h}:ih*{h}:iw*{min(x,1-h)}:ih*{y},setpts={k}*(PTS-STARTPTS),scale=1080:1920:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=1,setsar=1",
       '-frames:v',str(round(d*30)),'-c:v','libx264','-crf','14','-preset','veryfast','-pix_fmt','yuv420p',f'{tmp}/{i:02}.mp4')
with ThreadPoolExecutor(4) as e: list(e.map(cut, range(len(SHOTS))))
def text(name, l1, l2, heart=False):
    D, O = ROOT+'/fonts/DrukWideCyr-Bold.otf', ROOT+'/fonts/Ouvality-Regular.ttf'
    sz = next(z for z in range(80, 20, -1) if ImageFont.truetype(D, z).getlength(l1) <= 760)
    f1 = ImageFont.truetype(D, sz); f2 = ImageFont.truetype(O, 118)
    im = Image.new('RGBA', (1080,1920)); sd = Image.new('RGBA', (1080,1920)); from PIL import ImageFilter
    for c, dr in (((0,0,0,170), ImageDraw.Draw(sd)), (None, ImageDraw.Draw(im))):
        dr.text((108,330), l1, font=f1, fill=c or 'white'); dr.text((112,330+sz*1.25), l2, font=f2, fill=c or '#FFE600')
    if heart:
        g = np.mgrid[1.35:-1.25:-600j, -1.3:1.3:600j]; m = ((g[1]**2+g[0]**2-1)**3-g[1]**2*g[0]**3 <= 0)
        H = Image.new('RGBA', (600,600), (235,30,50,255)); H.putalpha(Image.fromarray((m*255).astype('uint8'))); H = H.resize((92,92))
        im.alpha_composite(H, (int(112+f2.getlength(l2)+28), int(330+sz*1.25+28)))
    sd = sd.filter(ImageFilter.GaussianBlur(9)); sd.alpha_composite(im); sd.save(f'{tmp}/{name}.png'); print(name, sz, sd.getbbox())
text('q', 'ЖАҢА ЖЫЛҒА', 'не қалайсың?'); text('a', 'АРМАНДАҒАНЫМНЫҢ', 'бәрі бар', True)
open(tmp+'/l.txt','w').write(''.join(f"file '{tmp}/{i:02}.mp4'\n" for i in range(len(SHOTS))))
T = cuts[-1]
sh('ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',tmp+'/l.txt','-loop','1','-t',str(T),'-i',tmp+'/q.png','-loop','1','-t',str(T),'-i',tmp+'/a.png','-ss',str(start),'-i',TRACK,'-filter_complex',
 f"[1]format=rgba,fade=in:st=0.1:d=0.2:alpha=1[q];[2]format=rgba,fade=in:st={cuts[1]}:d=0.2:alpha=1[a];[0][q]overlay=enable='lt(t,{cuts[1]})'[v];[v][a]overlay=enable='between(t,{cuts[1]},{cuts[2]-.01})',format=yuv420p[o];"
 f"[3:a]atrim=0:{T},afade=t=out:st={T-2}:d=2,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[s]",'-map','[o]','-map','[s]','-t',str(T),'-r','30','-c:v','libx264','-crf','18','-preset','fast','-c:a','aac','-b:a','192k','-movflags','+faststart',tmp+'/o.mp4')
r = subprocess.run(['ffmpeg','-i',tmp+'/o.mp4','-vn','-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr
I = float(r.rsplit('I:',1)[1].split()[0])
sh('ffmpeg','-v','error','-y','-i',tmp+'/o.mp4','-c:v','copy','-af',f'volume={-14-I}dB,alimiter=limit=0.84:level=0','-c:a','aac','-b:a','192k','-movflags','+faststart',OUT)
print('склейки', cuts, 'трек с', round(start,2))
