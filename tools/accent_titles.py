"""Титры Артура по озвучке: акцентные заголовки + мелкие субтитры по одному слову, когда заголовка нет.
python3 tools/accent_titles.py <текст.txt> <звук> <out.ass> [--lang ru] [--end СЕК]
Разметка текста (фразы — по строкам):
  *слово*   — акцент: Ouvality строчными, жёлтым (имена с заглавной)
  ^СЛОВО^   — в заголовок белым Druk Wide капсом (рядом с акцентом)
  #18 лет#  — крупная цифра по центру: Druk Cyr Super, жёлтая цифра + белое слово
Заголовок встаёт на своём слове и висит до конца фразы (≥1.2 с). Субтитры — все слова, кроме слов заголовка;
  строка с «!» в начале — хук (заголовок повторяет фразу, субтитров нет).
Безопасная зона: x 0.10–0.80, заголовок y ≈ 0.17, цифры y ≈ 0.30, субтитры y ≈ 0.59 (внутри рамки) по центру.
"""
import argparse, difflib, re, subprocess
import numpy as np
from faster_whisper import WhisperModel
from PIL import ImageFont

ap = argparse.ArgumentParser()
ap.add_argument('text'); ap.add_argument('audio'); ap.add_argument('out')
ap.add_argument('--lang', default='ru'); ap.add_argument('--end', type=float, default=0)
a = ap.parse_args()
W, H = 1080, 1920
ROOT = __import__('pathlib').Path(__file__).resolve().parents[1]
FD = ImageFont.truetype(str(ROOT / 'fonts/DrukWideCyr-Bold.otf'), 100)
FO = ImageFont.truetype(str(ROOT / 'fonts/Ouvality-Regular.ttf'), 100)

phrases = [l.strip() for l in open(a.text, encoding='utf-8') if l.strip() and not l.startswith('#!')]
HOOK = {i for i, p in enumerate(phrases) if p.startswith('!')}          # «!» в начале — большой заголовок-хук
phrases = [p.lstrip('!') for p in phrases]
# токены: (слово, вид) вид: '' | 'acc' | 'cap' | 'num'
def toks(p):
    out = []
    for m in re.finditer(r'\*([^*]+)\*|\^([^^]+)\^|#([^#]+)#|(\S+)', p):
        g = next(i for i in range(1, 5) if m.group(i))
        kind = {1: 'acc', 2: 'cap', 3: 'num', 4: ''}[g]
        for w in m.group(g).split(): out.append((w, kind))
    return out
T = [toks(p) for p in phrases]
flat = [(w, k, i) for i, t in enumerate(T) for w, k in t]

raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', a.audio, '-map', '0:a:0', '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
segs, _ = WhisperModel('small', compute_type='int8').transcribe(pcm, language=a.lang, word_timestamps=True)
heard = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
norm = lambda x: re.sub(r'[^0-9a-zа-яёәғқңөұүһі]', '', x.lower())
hc, hi = '', []
for k, (w, s_, e_) in enumerate(heard): n = norm(w); hc += n; hi += [k] * len(n)
sc, si = '', []
for k, (w, _, _) in enumerate(flat): n = norm(w); sc += n; si += [k] * len(n)
st, en = {}, {}
for b in difflib.SequenceMatcher(a=sc, b=hc, autojunk=False).get_matching_blocks():
    for j in range(b.size):
        st.setdefault(si[b.a + j], heard[hi[b.b + j]][1]); en[si[b.a + j]] = heard[hi[b.b + j]][2]
S, E, last = [], [], 0.0
for k in range(len(flat)):
    s_ = st.get(k, last + 0.05); s_ = max(s_, last); S.append(s_); E.append(max(en.get(k, s_ + 0.3), s_ + 0.15)); last = s_
END = a.end or (E[-1] + 1.5)
# конец фразы = начало следующей
pstart = {}
for k, (_, _, i) in enumerate(flat): pstart.setdefault(i, S[k])
pend = {i: (pstart[i + 1] if i + 1 in pstart else END) for i in pstart}

def ts(x): return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
def disp(w, kind):
    w = w.replace('—', '-').rstrip('.,;:!')
    if kind == 'acc':
        core = w.strip('«».,:;!?"')
        return w if core[:1].isupper() else w.lower()
    return w.upper()
POP = r'\fad(80,0)\fscx85\fscy85\t(0,110,\fscx100\fscy100)'
ev, busy, hide = [], [], set()
X0, MAXW = 108, 760
for i, t in enumerate(T):
    ks = [k for k, f in enumerate(flat) if f[2] == i and f[1]]
    if not ks: continue
    a0 = S[ks[0]]; a1 = max(pend[i] - 0.05, a0 + 1.2)
    if i in HOOK:   # хук как у Артура: жёлтая строка Druk Cyr, крупный белый Druk Wide, рукописный акцент
        busy.append((pstart[i] - 0.1, pend[i]))
        y, x, prev = 300, 0.0, None
        FC = ImageFont.truetype(str(ROOT / 'fonts/DrukCyr-Super.ttf'), 100)
        for k in ks:
            w, kind = flat[k][0], flat[k][1]; txt = disp(w, kind)
            if kind == 'num': fs, tag, step, f_, kk = 185, "\\fnDruk Cyr\\b0\\fs185\\1c&H0000E6FF&", 170, FC, 0.76
            elif kind == 'cap': fs, tag, step, f_, kk = 110, "\\fs110", 118, FD, 0.86
            else: fs, tag, step, f_, kk = 230, "\\fnOuvality\\b0\\fs230\\1c&H0000E6FF&\\bord0\\shad3", 150, FO, 0.82
            wd = f_.getlength(txt) * fs / 100 * kk
            if prev is not None and (kind != prev or x + 25 + wd > 860): y += pstep; x = 0.0
            elif x: x += 25
            yy = y - (60 if kind == 'acc' else 0)
            ev.append(f"Dialogue: 1,{ts(S[k])},{ts(pend[i] - 0.05)},T,,0,0,0,,{{\\an7\\pos({108 + x:.0f},{yy}){tag}{POP}}}{txt}")
            x += wd; prev, pstep = kind, step
        continue
    hide.update(ks)
    nums = [k for k in ks if flat[k][1] == 'num']
    if nums:   # крупная цифра по центру: первое слово жёлтым, остальное белым
        y = int(H * 0.30)
        txt = ''.join((r'{\1c&H0000E6FF&}' if j == 0 else r'{\1c&H00FFFFFF&} ') + disp(flat[k][0], 'num') for j, k in enumerate(nums))
        ev.append(f"Dialogue: 2,{ts(S[nums[0]])},{ts(a1)},N,,0,0,0,,{{\\an8\\pos(540,{y}){POP}}}{txt}")
    rest = [k for k in ks if flat[k][1] != 'num']
    # строки заголовка: Druk капс 58 / Ouvality 135, перенос по ширине
    x, y, lines = 0.0, int(H * 0.17), []
    for k in rest:
        w, kind = flat[k][0], flat[k][1]; txt = disp(w, kind)
        acc = kind == 'acc'; fs = 135 if acc else 58
        wd = (FO if acc else FD).getlength(txt) * fs / 100 * (0.82 if acc else 0.86)
        if x and x + 18 + wd > MAXW: x = 0.0; y += 105
        if x: x += 18
        base = y + 0.94 * 58
        if acc: tag = f"\\an7\\pos({X0 + x:.0f},{base - 0.80 * fs:.0f})\\fnOuvality\\b0\\fs{fs}\\1c&H0000E6FF&\\bord0\\shad3"
        else: tag = f"\\an7\\pos({X0 + x:.0f},{y:.0f})\\fs58"
        ev.append(f"Dialogue: 1,{ts(S[k])},{ts(a1)},T,,0,0,0,,{{{tag}{POP}}}{txt}")
        x += wd
# субтитры: по одному слову, строчными, только когда нет заголовка
for k, (w, kind, i) in enumerate(flat):
    s_ = S[k]; e_ = S[k + 1] if k + 1 < len(flat) and S[k + 1] - s_ < 1.2 else E[k] + 0.25
    if k in hide or any(b0 <= s_ < b1 for b0, b1 in busy): continue   # субтитры пропускаем только у слов заголовка
    txt = w.replace('—', '-').strip('«»"').lower() if not w[:1].isupper() or k == 0 or flat[k - 1][0][-1:] in '.?!' else w.strip('«»"')
    txt = txt.rstrip('.,:;!?') or txt
    if txt[:1].isupper() and (k == 0 or flat[k - 1][0][-1:] in '.?!'): txt = txt.lower()
    ev.append(f"Dialogue: 0,{ts(s_)},{ts(e_)},S,,0,0,0,,{{\\an5\\pos(540,{int(H * 0.59)})}}{txt}")
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T,Druk Wide Cyr,58,&H00FFFFFF,&H00FFFFFF,&H60000000,&H80000000,-1,0,0,0,100,100,0,0,1,1.5,3,7,0,0,0,1
Style: S,Druk Wide Cyr,48,&H00FFFFFF,&H00FFFFFF,&H60000000,&H80000000,-1,0,0,0,100,100,0,0,1,1.5,2,5,0,0,0,1
Style: N,Druk Cyr,230,&H00FFFFFF,&H00FFFFFF,&H60000000,&H80000000,0,0,0,0,100,100,1,0,1,2,4,8,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(a.out, 'w', encoding='utf-8').write(head + '\n'.join(ev) + '\n')
print(a.out, len(ev), 'событий, конец', round(END, 2))
