"""Дыбыссыз ролик: фразы на экране + музыка + кадры.
python3 tools/kz_build.py <герой> <md-файл сценариев> <папка героя> <music> <sources.json>
sources.json: список кадров по порядку: {"clip": "raw/ID.mp4", "from": сек} | {"photo": "path.jpg"} | {"crop": [w,h,x,y]}
Фразы берутся из раздела «## N. <Заголовок>» md-файла (нумерованные строки), *слово* — жёлтым.
"""
import json, re, subprocess, sys
from pathlib import Path
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = str(ROOT / 'fonts/DrukWideCyr-Bold.otf'); OUV = str(ROOT / 'fonts/Ouvality-Regular.ttf')
W, H = 1080, 1920
hero, md, hdir, music, srcf = sys.argv[1:6]
hdir = Path(hdir).resolve()
text = Path(md).read_text(encoding='utf-8')
sec = re.search(r'^## \d+\. ' + re.escape(hero) + r'\s*$(.*?)(?=^## |\Z)', text, re.S | re.M).group(1)
phrases = [m.group(1).strip() for m in re.finditer(r'^\d+\. (.+)$', sec, re.M)]
sources = json.load(open(srcf))

def dur(p):
    n = len(p.replace('*', ''))
    return round(max(2.4, n / 16 + 0.8), 2)

# --- таймлайн и кадры
TAIL = 3.2
PH_MAX = 4.5
durs = [dur(p) for p in phrases]
demand = sum(durs) + TAIL
clips = [x for x in sources if 'clip' in x and x.get('to', 1e9) - x.get('from', 0) >= 0.8]
photos = [x for x in sources if 'photo' in x]
clip_sum = sum(min(x['to'] - x['from'], 6.0) for x in clips)
slow = 1.0
if clip_sum + len(photos) * 3.0 < demand and clip_sum:
    slow = min(2.0, (demand - len(photos) * 3.0) / clip_sum * 1.08)
if slow > 1.0:  # замедляем клипы (как в эдитах), а не повторяем кадры
    cache = hdir / 'slow'; cache.mkdir(exist_ok=True)
    for x in clips:
        f = cache / f"{Path(x['clip']).stem}_{x['from']:.2f}_{slow:.2f}.mp4"
        if not f.exists():
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f"{x['from']:.3f}", '-to', f"{x['to']:.3f}", '-i', str(hdir / x['clip']),
                            '-vf', f'setpts={slow:.3f}*PTS,fps=30', '-an', '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', str(f)], check=True)
        x['clip'] = str(f.relative_to(hdir)); x['to'] = (x['to'] - x['from']) * slow; x['from'] = 0.0
    print('замедление клипов x', round(slow, 2))
pool = [x for x in sources if x in clips or x in photos]
order = list(range(len(pool)))
# на хвост — самый длинный кадр (фото или длинный клип), чтобы концовка не «залезла» в соседний
cons = {}
def avail(x): return PH_MAX + 1.5 if 'photo' in x else x['to'] - x['from'] - cons.get(id(x), 0.0)
tail_j = max(order, key=lambda j: avail(pool[j]))
order.remove(tail_j)
t, si, scenes, used = 0.0, 0, [], set()
for i, p in enumerate(phrases):
    d = durs[i]; last = i == len(phrases) - 1
    shots, rem, cur = [], d + (TAIL if last else 0), t
    while rem > 0.05:
        if last and rem <= avail(pool[tail_j]) + 0.01 and tail_j not in used:
            j = tail_j
        else:
            cand = [j for j in order if j not in used]
            if not cand:
                print('WARN: кадры кончились - повтор'); used = {tail_j} if last else set(); cand = [j for j in order]
            j = cand[0]
        x = pool[j]
        take = min(rem, avail(x) if 'clip' in x else PH_MAX if not (last and j == tail_j) else rem)
        if rem - take < 0.8 and rem - take > 0.05: take = rem if 'photo' in x or avail(x) >= rem else max(take - 0.8, 0.8)
        f = str((hdir / (x.get('clip') or x.get('photo'))).resolve())
        off = x.get('from', 0.0) + cons.get(id(x), 0.0)
        shots.append(dict(start=round(cur, 3), end=round(cur + take, 3), query='', url=x.get('src', ''), source_start=off,
                          file=f, file_start=off, origin=x.get('src', f), candidates=[], blur=[]))
        if 'clip' in x: cons[id(x)] = cons.get(id(x), 0.0) + take
        if 'photo' in x or avail(x) < 0.8: used.add(j)
        cur += take; rem -= take; si += 1
    scenes.append(dict(index=i, text=p.replace('*', ''), query='', sources=[], url='', source_start=None, fixed_duration=None,
                       voice='', start=round(t, 3), end=round(cur, 3), shots=shots))
    t += d
total = round(t + TAIL, 3)
scenes[-1]['end'] = total; scenes[-1]['shots'][-1]['end'] = total
tmpl = json.load(open(ROOT / 'projects/messi/project.json'))['settings']
tmpl.update(subtitles=False, music_db=0.0, subs_hide=[])
proj = dict(title=hero, settings=tmpl, scenes=scenes, voice_file='', words=[], total=total)
json.dump(proj, open(hdir / 'project.json', 'w'), ensure_ascii=False, indent=1)

# --- титры
def ts(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
def wrap(p, size, maxw=780):
    f = ImageFont.truetype(FONT, int(size * 0.92))  # libass рисует Druk мельче, чем PIL
    words = p.split(); lines, cur = [], ''
    for w in words:
        cand = (cur + ' ' + w).strip()
        if f.getlength(cand.replace('*', '').upper()) <= maxw: cur = cand
        else: lines.append(cur); cur = w
    lines.append(cur)
    return lines
def colorize(line):
    out, on = '', False
    for part in re.split(r'(\*)', line):
        if part == '*': on = not on; out += r'{\1c&H0000E6FF&}' if on else r'{\1c&H00FFFFFF&}'
        else: out += part.upper().replace('-', '-').replace('—', '-')
    return out
ev = []
yc = int(H * 0.40)
for i, p in enumerate(phrases):
    s = scenes[i]; size = 88 if i < 2 else 72
    lines = wrap(p, size)
    body = r'\N'.join(colorize(l) for l in lines)
    ev.append(f"Dialogue: 1,{ts(s['start'] + 0.05)},{ts(s['end'] - 0.05 if i < len(phrases) - 1 else t)},T,,0,0,0,,"
              f"{{\\an5\\pos(540,{yc})\\fs{size}\\fscx90\\fscy90\\t(0,120,\\fscx100\\fscy100)}}{body}")
# хвост: призыв подписаться
ev.append(f"Dialogue: 1,{ts(t)},{ts(total)},T,,0,0,0,,{{\\an5\\pos(540,{yc - 60})\\fs92\\fad(150,0)}}ЖАЗЫЛЫҢЫЗ")
ev.append(f"Dialogue: 1,{ts(t + 0.3)},{ts(total)},O,,0,0,0,,{{\\an5\\pos(540,{yc + 70})\\fad(200,0)}}басқа оқиғалар - профильде")
dim = r"{\an7\pos(0,0)\p1\1c&H000000&\1a&H98&\bord0\shad0}m 0 0 l 1080 0 1080 1920 0 1920{\p0}"
ev.insert(0, f"Dialogue: 0,{ts(0)},{ts(total)},T,,0,0,0,,{dim}")
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T,Druk Wide Cyr,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,2,3,5,0,0,0,1
Style: O,Ouvality,128,&H0000E6FF,&H0000E6FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,0,3,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
(hdir / 'titles.ass').write_text(head + '\n'.join(ev) + '\n', encoding='utf-8')
subprocess.run(['videoagent', 'render', str(hdir), '--music', music, '--no-subs'], check=True, cwd=ROOT, capture_output=True)
out = hdir / f'{hero}_kz.mp4'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(hdir / 'final.mp4'), '-vf', f"subtitles=titles.ass:fontsdir={ROOT / 'fonts'}",
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '4500k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p',
                '-af', 'loudnorm=I=-14:TP=-1.5', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-movflags', '+faststart', str(out)], check=True, cwd=hdir)
print(out, round(total, 1), 's,', len(phrases), 'фраз,', si, 'кадров')
