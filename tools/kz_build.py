"""Дыбыссыз ролик: фразы на экране + музыка + кадры.
python3 tools/kz_build.py <герой> <md-файл сценариев> <папка героя> <music> <sources.json>
sources.json: список кадров по порядку: {"clip": "raw/ID.mp4", "from": сек} | {"photo": "path.jpg"} | {"crop": [w,h,x,y]}
Фразы берутся из раздела «## N. <Заголовок>» md-файла (нумерованные строки), *слово* — жёлтым.
"""
import os, json, re, subprocess, sys
from pathlib import Path
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = str(ROOT / 'fonts/DrukWideCyr-Bold.otf'); OUV = str(ROOT / 'fonts/Ouvality-Regular.ttf')
W, H = 1080, 1920
hero, md, hdir, music, srcf = sys.argv[1:6]
VOICE = sys.argv[6] if len(sys.argv) > 6 else ''
CFG = json.load(open(Path(hdir) / 'config.json')) if (Path(hdir) / 'config.json').exists() else {}   # hook_y, hook_count   # озвучка: слова и фразы встают по таймингам речи
hdir = Path(hdir).resolve()
text = Path(md).read_text(encoding='utf-8')
sec = re.search(r'^## \d+\. ' + re.escape(hero) + r'\s*$(.*?)(?=^## |\Z)', text, re.S | re.M).group(1)
phrases = [m.group(1).strip() for m in re.finditer(r'^\d+\. (.+)$', sec, re.M)]
sources = json.load(open(srcf))
# язык: из config.json, иначе по буквам текста (казахские ә ғ қ ң ө ұ ү һ і → kk). Монтаж для ru и kk одинаковый.
LANG = CFG.get('lang') or ('kk' if re.search(r'[әғқңөұүһіӘҒҚҢӨҰҮҺІ]', ' '.join(phrases)) else 'ru')
LANG = {'kz': 'kk'}.get(LANG, LANG)
print('язык:', LANG)

def dur(p):
    n = len(p.replace('*', '').replace(' / ', ' '))
    return round(max(2.4, n / 16 + 0.8), 2)

# --- таймлайн и кадры
TAIL = CFG.get('tail', 3.2)
PH_MAX = 4.5
CLIP_MAX = 5.0   # один клип — не дольше 5 с за ролик (длинный общий план скучный)
durs = [dur(p) for p in phrases]
WORD_T = None
if VOICE:
    import difflib, numpy as np
    from faster_whisper import WhisperModel
    VOICE = str(Path(VOICE).resolve())
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', VOICE, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True).stdout
    pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    _model = WhisperModel(CFG.get('whisper_model', 'medium'), compute_type='int8')
    norm = lambda x: re.sub(r'[^0-9a-zа-яёәғқңөұүһі]', '', x.lower())
    def _toks(p):
        out = []
        for part in re.split(r'\*', p.replace(' / ', ' ')): out += part.split()
        return out
    sw = [w for p in phrases for w in _toks(p)]
    sc_, sidx = '', []
    for k, w in enumerate(sw):
        n = norm(w); sc_ += n; sidx += [k] * len(n)
    def listen(prompt):
        """Распознать голос и выровнять по буквам: каждому слову сценария — время слова в речи."""
        segs, _ = _model.transcribe(pcm, language=LANG, word_timestamps=True, initial_prompt=prompt)
        heard = [(w.word.strip(), w.start, w.end) for sg in segs for w in sg.words]
        hc, hidx = '', []
        for k, (w, a_, b_) in enumerate(heard):
            n = norm(w); hc += n; hidx += [k] * len(n)
        mp = {}
        for blk in difflib.SequenceMatcher(a=sc_, b=hc, autojunk=False).get_matching_blocks():
            for j in range(blk.size): mp.setdefault(sidx[blk.a + j], heard[hidx[blk.b + j]][1])
        return heard, mp
    # полный текст в подсказке иногда заставляет модель пропустить начало записи — тогда слушаем ещё раз без неё
    heard, mp = listen(' '.join(phrases).replace('*', '').replace(' / ', ' ')[:800])
    if len(mp) < 0.95 * len([w for w in sw if norm(w)]):
        alt = listen(None)
        if len(alt[1]) > len(mp): heard, mp = alt
    # время слова = по совпавшим буквам; несовпавшие слова — между соседними совпавшими (без накопления сдвига)
    WORD_T = [mp.get(k) for k in range(len(sw))]
    last = -1.0
    for k, tt in enumerate(WORD_T):
        if tt is not None and tt < last: WORD_T[k] = None
        elif tt is not None: last = tt
    known = [k for k, tt in enumerate(WORD_T) if tt is not None]
    SYNC = len(known) / max(len([w for w in sw if norm(w)]), 1)
    for k in range(len(sw)):
        if WORD_T[k] is not None: continue
        a = max([j for j in known if j < k], default=None); b = min([j for j in known if j > k], default=None)
        ta = WORD_T[a] if a is not None else 0.0
        tb = WORD_T[b] if b is not None else (heard[-1][2] if heard else ta + 0.4 * (k - (a or 0)))
        ia = a if a is not None else -1; ib = b if b is not None else len(sw)
        WORD_T[k] = ta + (tb - ta) * (k - ia) / (ib - ia)
    print(f'совпадение текста с голосом: {SYNC:.0%}')
    vend = heard[-1][2] if heard else 0
    LOST, k = [], 0   # фразы, где не распозналось ни одного слова: их время — догадка
    for p in phrases:
        n = len(_toks(p))
        if not any(j in known for j in range(k, k + n)): LOST.append(p.replace('*', '').replace(' / ', ' '))
        k += n
    # длительности фраз = от первого слова фразы до первого слова следующей
    starts, k = [], 0
    for p in phrases:
        starts.append(WORD_T[k]); k += len(_toks(p))
    starts[0] = 0.0
    durs = [(starts[i + 1] if i + 1 < len(starts) else vend + 0.4) - starts[i] for i in range(len(starts))]
demand = sum(durs) + TAIL
clips = [x for x in sources if 'clip' in x and x.get('to', 1e9) - x.get('from', 0) >= 0.8]
photos = [x for x in sources if 'photo' in x]
clip_sum = sum(min(x['to'] - x['from'], CLIP_MAX) for x in clips)
slow = 1.0
if clip_sum + len(photos) * 3.0 < demand and clip_sum:
    slow = min(2.0, (demand - len(photos) * 3.0) / clip_sum * 1.08)
slow = max(slow, CFG.get('slow', 1.0))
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
def avail(x): return PH_MAX + 1.5 if 'photo' in x else min(x['to'] - x['from'], CLIP_MAX) - cons.get(id(x), 0.0)
tail_j = max(order[len(order) // 2:], key=lambda j: avail(pool[j]))   # хвост — из второй половины списка: тематические кадры начала не уходят в конец
if CFG.get('tail_last'): tail_j = order[-1]   # хвост - последний кадр списка
order.remove(tail_j)
pins = {j: pool[j]['at'] for j in order if 'at' in pool[j]}   # кадры, закреплённые за фразой
order = [j for j in order if j not in pins]
t, si, scenes, used = 0.0, 0, [], set()
for i, p in enumerate(phrases):
    d = durs[i]; last = i == len(phrases) - 1
    shots, rem, cur = [], d + (TAIL if last else 0), t
    pj = [j for j, at in pins.items() if at == i + 1 and not last]
    for k, j in enumerate(pj):   # закреплённые кадры делят фразу поровну
        x = pool[j]; take = rem if k == len(pj) - 1 else round(d / len(pj), 3)
        f = str((hdir / (x.get('clip') or x.get('photo'))).resolve()); off = x.get('from', 0.0)
        shots.append(dict(start=round(cur, 3), end=round(cur + take, 3), query='', url=x.get('src', ''), source_start=off,
                          file=f, file_start=off, origin=x.get('src', f), candidates=[], blur=[]))
        used.add(j); cur += take; rem -= take
    while rem > 0.05:
        if last and rem <= avail(pool[tail_j]) + 0.01 and tail_j not in used:
            j = tail_j
        else:
            cand = [j for j in order if j not in used]
            if not cand and tail_j not in used and last:
                cand = [tail_j]   # кадры кончились - хвостовой кадр берёт остаток, без повторов
            if not cand:
                print('WARN: кадры кончились - повтор'); used = {tail_j} if last else set(); cand = [j for j in order]
            j = cand[0]
        x = pool[j]
        if last and j == tail_j and 'clip' in x: take = min(rem, x['to'] - x['from'] - cons.get(id(x), 0.0))
        else: take = min(rem, avail(x) if 'clip' in x else CFG.get('photo_max', PH_MAX) if not (last and j == tail_j) else rem)
        if rem - take < 0.8 and rem - take > 0.05: take = rem if 'photo' in x or avail(x) >= rem else max(take - 0.8, 0.8)
        f = str((hdir / (x.get('clip') or x.get('photo'))).resolve())
        off = x.get('from', 0.0) + cons.get(id(x), 0.0)
        shots.append(dict(start=round(cur, 3), end=round(cur + take, 3), query='', url=x.get('src', ''), source_start=off,
                          file=f, file_start=off, origin=x.get('src', f), candidates=[], blur=[]))
        if 'clip' in x: cons[id(x)] = cons.get(id(x), 0.0) + take
        if 'photo' in x or avail(x) < 0.8: used.add(j)
        cur += take; rem -= take; si += 1
    if CFG.get('cut_on_phrase') and shots:   # новый кадр на каждой фразе (кадр по смыслу, напр. молоко)
        used.update(j_ for j_ in range(len(pool)) if pool[j_].get('clip') and str((hdir / pool[j_]['clip']).resolve()) == shots[-1]['file'])
    scenes.append(dict(index=i, text=p.replace('*', '').replace(' / ', ' '), query='', sources=[], url='', source_start=None, fixed_duration=None,
                       voice='', start=round(t, 3), end=round(cur, 3), shots=shots))
    t += d
total = round(t + TAIL, 3)
scenes[-1]['end'] = total; scenes[-1]['shots'][-1]['end'] = total
_tp = ROOT / 'projects/messi/project.json'
if _tp.exists(): tmpl = json.load(open(_tp))['settings']
else:
    import dataclasses; sys.path.insert(0, str(ROOT)); from videoagent.project import Settings; tmpl = dataclasses.asdict(Settings())
tmpl.update(subtitles=False, music_db=CFG.get('music_db', -17.0) if VOICE else 0.0, subs_hide=[])
proj = dict(title=hero, settings=tmpl, scenes=scenes, voice_file=VOICE, words=[], total=total)
json.dump(proj, open(hdir / 'project.json', 'w'), ensure_ascii=False, indent=1)

# --- титры в стиле Артура: слова появляются по одному, Druk Wide капсом + Ouvality строчными жёлтым
def ts(x):
    return f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
FD = ImageFont.truetype(FONT, 100); FO = ImageFont.truetype(OUV, 100)
K_D, K_O = 0.86, 0.82          # замерено: ширина в libass / ширина в PIL
X0, MAXW = 108, 760            # безопасная зона: x 0.10…0.80
# имена = слова с заглавной не в начале предложения (для Ouvality: имена с заглавной, остальное строчными)
names = set(CFG.get('names', []))   # имена, стоящие первыми в фразе, сборщик сам не узнает — дописать в config
for p in phrases:
    toks = re.sub(r'[*«»"]', '', p).split()
    for k, w in enumerate(toks):
        if k and w[:1].isupper() and not toks[k - 1].endswith(('.', ':', '?', '!')): names.add(w.strip('.,:;!?'))
def tokens(p):
    out, acc = [], False
    for part in re.split(r'(\*)', p):
        if part == '*': acc = not acc; continue
        for w in part.split():
            out.append((w, acc))
    return out
def word_text(w, acc):
    w = w.replace('—', '-')
    if not acc: return w.upper()
    core = w.strip('«».,:;!?"')
    return w if core in names else w.lower()
def layout(p, sd, so, lead):
    """Строки по смыслу: « / » — перенос. Слишком длинный кусок переносится по словам внутри себя."""
    def wlen(txt, acc): return (FO if acc else FD).getlength(txt) * ((so if acc else sd) / 100) * (K_O if acc else K_D)
    lines = []
    for part in (p.split(' / ') if ' / ' in p else [p]):
        cur, x = [], 0.0
        for w, acc in tokens(part):
            txt = word_text(w, acc); wd = wlen(txt, acc); sp = sd * 0.30
            if cur and x + sp + wd > MAXW: lines.append(cur); cur, x = [], 0.0
            if cur: x += sp
            cur.append((txt, acc, x)); x += wd
        if cur: lines.append(cur)
    return lines
ev = []
for i, p in enumerate(phrases):
    s = scenes[i]
    hook = i < CFG.get('hook_count', 2)
    # размер по длине слов (как у Артура, DfxvZ0oxk9A): самый крупный, при котором фраза влезает в 760 px
    # и в ≤ 2 строки (хук) / ≤ 3 строки; короткие слова — крупно, длинные — мельче. Ouvality — пропорционально.
    lo, hi, ratio, maxl = (46, 80, 2.33, 2) if hook else (36, 58, 2.7, 3)
    for sd in range(hi, lo - 1, -2):
        so = round(sd * ratio); lines = layout(p, sd, so, sd * 1.25)
        if len(lines) <= maxl and all(l[-1][2] + (FO if l[-1][1] else FD).getlength(l[-1][0]) * ((so if l[-1][1] else sd) / 100)
                                      * (K_O if l[-1][1] else K_D) <= MAXW for l in lines): break
    lead = sd * 1.25
    n = sum(len(l) for l in lines)
    y0 = int(H * CFG.get('hook_y', 0.17)) if hook else int(H * 0.52)
    # последняя фраза висит до конца хвоста, если нет анимации подписки (она занимает хвост)
    end = s['end'] - 0.05 if i < len(phrases) - 1 else (t if CFG.get('sub_anim', True) else total)
    reveal = min(0.55 * (end - s['start']), 0.32 * n)  # слова набегают за первую половину фразы
    WI = sum(len([w for part in re.split(r'\*', q.replace(' / ', ' ')) for w in part.split()]) for q in phrases[:i])
    k = 0
    ys = [y0 + li * lead for li in range(len(lines))]
    if CFG.get('acc_gap'):   # рукописное слово не наезжает на строку выше: раздвигаем строки, блок остаётся в зоне
        for li in range(1, len(lines)):
            need = 0.0
            for txt, acc, x in lines[li]:
                w_ = (FO if acc else FD).getlength(txt) * ((so if acc else sd) / 100) * (K_O if acc else K_D)
                above = [a for a in lines[li - 1] if a[2] < x + w_ and a[2] + (FO if a[1] else FD).getlength(a[0])
                         * ((so if a[1] else sd) / 100) * (K_O if a[1] else K_D) > x]
                if acc and above: need = max(need, -FO.getbbox(txt, anchor='ls')[1] * so / 100 * K_O + 0.12 * sd)
            push = max(0.0, need - (ys[li] - ys[li - 1]))
            ys[li:] = [v + push for v in ys[li:]]
        up = 0 if hook else ys[-1] - (y0 + (len(lines) - 1) * lead)
        ys = [v - up for v in ys]
    for li, line in enumerate(lines):
        y = ys[li]
        for txt, acc, x in line:
            st = (WORD_T[WI + k] if WORD_T else s['start'] + 0.05 + reveal * k / max(n, 1)); k += 1
            base = y + 0.94 * sd                     # общая базовая линия строки
            if acc:
                tag = f"\\an7\\pos({X0 + x:.0f},{base - 0.80 * so:.0f})\\fnOuvality\\b0\\fs{so}\\1c&H0000E6FF&\\bord0\\shad3"
            else:
                tag = f"\\an7\\pos({X0 + x:.0f},{base - 0.94 * sd:.0f})\\fs{sd}"
            ev.append(f"Dialogue: 1,{ts(st)},{ts(end)},T,,0,0,0,,{{{tag}\\fad(80,0)\\fscx85\\fscy85\\t(0,110,\\fscx100\\fscy100)}}{txt}")
# хвост: только анимация подписки (tools/subscribe_anim.py) — текст «ЖАЗЫЛЫҢЫЗ» не дублируем
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T,Druk Wide Cyr,58,&H00FFFFFF,&H00FFFFFF,&H60000000,&H80000000,-1,0,0,0,100,100,0,0,1,1.5,3,7,0,0,0,1
Style: O,Ouvality,128,&H0000E6FF,&H0000E6FF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,0,3,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
(hdir / 'titles.ass').write_text(head + '\n'.join(ev) + '\n', encoding='utf-8')
# TITLES_ONLY=1 — кадры и звук не менялись: заново вшить только титры в готовый final.mp4
if not (os.environ.get('TITLES_ONLY') and (hdir / 'final.mp4').exists()):
  subprocess.run(['videoagent', 'render', str(hdir), '--music', music, '--no-subs'], check=True, cwd=ROOT, capture_output=True)
out = hdir / (f"{hero}_{LANG}_voice.mp4" if VOICE else f'{hero}_{LANG}.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(hdir / 'final.mp4'), '-vf', f"subtitles=titles.ass:fontsdir={ROOT / 'fonts'}",
                '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-maxrate', '4500k', '-bufsize', '9000k', '-pix_fmt', 'yuv420p',
                '-af', 'loudnorm=I=-14:TP=-1.5', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-movflags', '+faststart', str(out)], check=True, cwd=hdir)
if CFG.get('sub_anim', True):
  anim = hdir / f'sub_{LANG}.mov'
  subprocess.run(['python3', str(ROOT / 'tools/subscribe_anim.py'), '--lang', LANG, '--out', str(anim)], check=True, capture_output=True)
  tmp = hdir / 'with_sub.mp4'
  subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(out), '-itsoffset', f'{t:.3f}', '-i', str(anim), '-filter_complex',
                  '[0:v][1:v]overlay=0:0:eof_action=pass[v]', '-map', '[v]', '-map', '0:a', '-c:v', 'libx264', '-crf', '20',
                  '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-movflags', '+faststart', str(tmp)], check=True)
  tmp.replace(out)
print(out, round(total, 1), 's,', len(phrases), 'фраз,', si, 'кадров')
# автопроверка по STANDARD.md: при ошибке ролик не сдаётся
json.dump(dict(lang=LANG, sync=SYNC if VOICE else None, lost=LOST if VOICE else [], x0=X0, maxw=MAXW, ev=ev), open(hdir / 'build_meta.json', 'w'), ensure_ascii=False)
rc = subprocess.run(['python3', str(ROOT / 'tools/check_build.py'), str(hdir), str(out)]).returncode
if rc: sys.exit('ПРОВЕРКА НЕ ПРОЙДЕНА — ролик не сдавать, исправить ошибки выше')
