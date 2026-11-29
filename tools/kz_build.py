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
    return round(max(2.6, n / 15 + 0.9), 2)

# --- таймлайн и кадры
t, shots_all, si, scenes, used = 0.0, [], 0, [], set()
TAIL = 3.2
for i, p in enumerate(phrases):
    d = dur(p); parts = 2 if d > 4.3 else 1
    shots = []
    for k in range(parts):
        st = t + d * k / parts; en = t + d * (k + 1) / parts
        need = (en - st) + (TAIL if i == len(phrases) - 1 and k == parts - 1 else 0)
        # первый неиспользованный кадр, которого хватает на всю длину (короткий фрагмент «залезет» в соседний кадр)
        cand = [j for j in range(len(sources)) if j not in used and
                ('photo' in sources[j] or sources[j].get('to', 1e9) - sources[j].get('from', 0) >= need - 0.05)]
        if not cand:
            cand = [j for j in range(len(sources)) if 'photo' in sources[j]] or list(range(len(sources)))
            print('WARN: не хватило кадров на', round(need, 1), 'с - повтор')
        j = cand[0]; used.add(j); s = sources[j]; si += 1
        f = str((hdir / (s.get('clip') or s.get('photo'))).resolve())
        shots.append(dict(start=round(st, 3), end=round(en, 3), query='', url=s.get('src', ''), source_start=s.get('from', 0.0),
                          file=f, file_start=s.get('from', 0.0), origin=s.get('src', f), candidates=[], blur=[]))
    scenes.append(dict(index=i, text=p.replace('*', ''), query='', sources=[], url='', source_start=None, fixed_duration=None,
                       voice='', start=round(t, 3), end=round(t + d, 3), shots=shots))
    t += d
TAIL = 3.2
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
