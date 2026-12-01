#!/usr/bin/env python3
"""Сборщик роликов 4:3 (1440x1080) в стиле «белый лист ↔ кадр» (референс DgFpuyOhPk5).

Начало и конец - вставки Артура (уже 1440x1080 с белым полем под текст),
середина - кадры под озвучку: чередуются «full» (кадр обрезан под 4:3, лицо в кадре)
и «card» (кадр в скруглённой карточке на белом фоне, текст рядом). Текст на экране всегда.

Запуск: python3 tools/wide43_build.py scripts/<план>.json
"""
import json, subprocess, sys, re
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1440, 1080, 30
BIG = str(ROOT / 'fonts/DrukCyr-Super.ttf')
SMALL = str(ROOT / 'fonts/DrukWideCyr-Bold.otf')
RED, YEL, BLACK, WHITE = (225, 6, 0), (255, 212, 0), (20, 20, 20), (255, 255, 255)

plan = json.load(open(sys.argv[1]))
base = ROOT / plan['dir']
src = lambda n: str(base / n)


# ---------- текст ----------
_fonts = {}
def font(path, size):
    k = (path, size)
    if k not in _fonts: _fonts[k] = ImageFont.truetype(path, size)
    return _fonts[k]

KEY = {k.lower() for k in plan['keywords']}
NAMES = {k.lower(): k for k in plan.get('names', [])}

def fix(word):
    core = re.sub(r'[^\w:\-]', '', word)
    low = core.lower()
    low = plan['fix'].get(low, low)
    out = core if plan.get('keep_case') else NAMES.get(low, low)
    tail = word[len(word.rstrip('.,!?)')):]
    tail = tail.replace('.', '')
    return out + (tail if tail in (',', '!', '?') else ''), any(low.strip(',').startswith(k) for k in KEY)

def align(script, ww):
    """Текст сценария на тайминги распознанных слов (по доле символов)."""
    norm = lambda x: re.sub(r'[^\w]', '', x)
    cum, pos = [], 0
    for st, en, w in ww:
        n = max(1, len(norm(w))); cum.append((pos, pos + n, st, en)); pos += n
    words = script.split(); tot = sum(max(1, len(norm(w))) for w in words); out, p = [], 0
    for w in words:
        c = p / tot * pos
        for a0, a1, st, en in cum:
            if c < a1:
                out.append([st + (en - st) * (c - a0) / (a1 - a0), 0, w]); break
        else: out.append([cum[-1][3], 0, w])
        p += max(1, len(norm(w)))
    return out

def chunks(words, t0=0.0):
    """words: [start, end, text] -> чанки по 1-3 слова: [{'t':..., 'words':[(t, text, key)]}]"""
    res, cur = [], []
    small = {'в', 'с', 'на', 'за', 'и', 'а', 'к', 'по', 'у', 'о', 'что', 'ведь', 'не', 'его', 'для', 'это', 'до', 'ал', 'және', 'бұл', 'оның'}
    for s, e, w in words:
        txt, key = fix(w)
        if not txt: continue
        cur.append((s + t0, txt, key))
        end = txt[-1] in ',!?' or w.endswith('.')
        if (len(cur) >= 3 or end) and txt.lower() not in small:
            res.append(cur); cur = []
    if cur: res.append(cur)
    return [{'t': c[0][0], 'words': c} for c in res]

def layout(chunk, box, mode):
    """Раскладка слов чанка в box=(x0,y0,x1,y1). mode: white|full. -> [(x,y,img)]"""
    x0, y0, x1, y1 = box
    bw = x1 - x0
    size = 150 if mode == 'white' else 84
    while True:
        f = font(BIG, size)
        sp = size * 0.22
        ws = [(t, txt, key, f.getbbox(txt)) for t, txt, key in chunk['words']]
        lines, cur, cw = [], [], 0
        for item in ws:
            w = item[3][2] - item[3][0]
            if cur and cw + sp + w > bw:
                lines.append(cur); cur, cw = [], 0
            cur.append(item); cw += (sp if len(cur) > 1 else 0) + w
        lines.append(cur)
        if max(sum(i[3][2] - i[3][0] for i in l) + sp * (len(l) - 1) for l in lines) <= bw or size < 60:
            break
        size -= 8
    lh = size * 0.98
    total = lh * len(lines)
    ystart = (y0 + y1 - total) / 2 if mode == 'white' else y1 - total
    out = []
    for li, l in enumerate(lines):
        lw = sum(i[3][2] - i[3][0] for i in l) + sp * (len(l) - 1)
        x = (x0 + x1 - lw) / 2
        for t, txt, key, bb in l:
            col = (RED if key else BLACK) if mode == 'white' else (YEL if key else WHITE)
            out.append((t, int(x - bb[0]), int(ystart + li * lh), word_img(txt, size, col, mode == 'full')))
            x += bb[2] - bb[0] + sp
    return out

_wimg = {}
def word_img(txt, size, col, shadow):
    k = (txt, size, col, shadow)
    if k in _wimg: return _wimg[k]
    f = font(BIG, size)
    pad = 30
    bb = f.getbbox(txt)
    im = Image.new('RGBA', (bb[2] + pad * 2, int(size * 1.3) + pad * 2), (0, 0, 0, 0))
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((pad + 3, pad + 5), txt, font=f, fill=(0, 0, 0, 200))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(7)))
    ImageDraw.Draw(im).text((pad, pad), txt, font=f, fill=col + (255,))
    _wimg[k] = (im, pad)
    return _wimg[k]

def draw_text(frame, items, t):
    for ts, x, y, (im, pad) in items:
        if t < ts: continue
        k = min(1.0, (t - ts) / 0.16)
        e = 1 - (1 - k) ** 3
        dy = int((1 - e) * 26)
        a = im if k >= 1 else Image.fromarray((np.array(im) * np.array([1, 1, 1, e])).astype(np.uint8))
        frame.alpha_composite(a, (x - pad, y - pad + dy))


# ---------- кадры ----------
def ffmpeg_frames(path, start, dur, vf, w, h):
    cmd = ['ffmpeg', '-loglevel', 'error', '-ss', str(start), '-t', str(dur + 0.2), '-i', path,
           '-vf', vf + f',fps={FPS}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    last = None
    n = int(round(dur * FPS))
    for _ in range(n):
        b = p.stdout.read(w * h * 3)
        if len(b) == w * h * 3: last = Image.frombytes('RGB', (w, h), b)
        yield last
    p.kill()

def blurred(img, boxes):
    for x, y, w, h in boxes:
        reg = img.crop((x, y, x + w, y + h)).filter(ImageFilter.GaussianBlur(14))
        img.paste(reg, (x, y))
    return img

def photo(name, crop, blur=()):
    im = blurred(Image.open(src(name)).convert('RGB'), blur)
    return im.crop(tuple(crop))

def rounded(im, r=34):
    m = Image.new('L', im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), r, fill=255)
    out = im.convert('RGBA'); out.putalpha(m)
    return out

_shadow = {}
def shadow(size):
    if size not in _shadow:
        s = Image.new('RGBA', (size[0] + 120, size[1] + 120), (0, 0, 0, 0))
        ImageDraw.Draw(s).rounded_rectangle((60, 70, 60 + size[0], 70 + size[1]), 34, fill=(0, 0, 0, 90))
        _shadow[size] = s.filter(ImageFilter.GaussianBlur(22))
    return _shadow[size]

def shot_frames(sh, dur):
    """Кадры шота как PIL RGBA 1440x1080 без текста + box для текста + mode."""
    kind = sh['kind']
    if kind == 'arthur':
        for fr in ffmpeg_frames(src(sh['src']), 0, dur, 'scale=1440:1080', W, H):
            yield fr.convert('RGBA')
        return
    if kind == 'full':
        zw, zh = int(W * 1.1), int(H * 1.1)
        if sh['src'].endswith('.jpg'):
            base_im = photo(sh['src'], sh['crop'], sh.get('blur', ())).resize((zw, zh), Image.LANCZOS)
            gen = (base_im for _ in range(int(round(dur * FPS))))
        else:
            x, y, w, h = sh['crop']
            gen = ffmpeg_frames(src(sh['src']), sh['start'], dur, f'crop={w}:{h}:{x}:{y},scale={zw}:{zh}', zw, zh)
        n = int(round(dur * FPS))
        for i, fr in enumerate(gen):
            z = 1.1 - 0.1 * (i / max(1, n - 1)) if sh.get('zoom', 'out') == 'out' else 1.0 + 0.1 * (i / max(1, n - 1))
            cw, ch = W * z / 1.1 * 1.1 / z, 0
            cw, ch = zw / z, zh / z
            ox, oy = (zw - cw) / 2, (zh - ch) / 2
            yield fr.resize((W, H), Image.BILINEAR, box=(ox, oy, ox + cw, oy + ch)).convert('RGBA')
        return
    # card
    ch_ = 960
    if sh['src'].endswith('.jpg'):
        cw_ = 720
        im = rounded(photo(sh['src'], sh['crop'], sh.get('blur', ())).resize((cw_, ch_), Image.LANCZOS))
        gen = (im for _ in range(int(round(dur * FPS))))
    else:
        cw_ = 540
        gen = (rounded(f) for f in ffmpeg_frames(src(sh['src']), sh['start'], dur, f'scale={cw_}:{ch_}', cw_, ch_))
    left = sh['side'] == 'left'
    cx = 90 if left else W - 90 - cw_
    sd = shadow((cw_, ch_))
    for i, card in enumerate(gen):
        k = min(1.0, i / 9); e = 1 - (1 - k) ** 3
        off = int((1 - e) * (-80 if left else 80))
        fr = Image.new('RGBA', (W, H), (250, 250, 248, 255))
        fr.alpha_composite(sd, (cx + off - 60, 60 - 60))
        c = card if k >= 1 else Image.fromarray((np.array(card) * np.array([1, 1, 1, e])).astype(np.uint8))
        fr.alpha_composite(c, (cx + off, 60))
        yield fr

def text_box(sh):
    kind = sh['kind']
    if kind == 'arthur':
        return tuple(sh['box']), 'white'
    if kind == 'full':
        return (90, 560, W - 90, 1010), 'full'
    cw_ = 720 if sh['src'].endswith('.jpg') else 540
    if sh['side'] == 'left':
        return (90 + cw_ + 50, 120, W - 60, 960), 'white'
    return (60, 120, W - 90 - cw_ - 50, 960), 'white'


# ---------- сборка ----------
def main():
    vo = json.load(open(src(plan['voice_words'])))
    a, b = plan['voice_cut']
    intro = plan['intro']; outro = plan['outro']
    t_mid = intro['dur']
    mid_words = [w for w in vo if a <= w[0] < b]
    if plan.get('script'):
        mid_words = align(plan['script'], mid_words)
    for i in range(len(mid_words) - 1, 0, -1):  # «23 00» -> «23:00»
        if re.fullmatch(r'\d{1,2}', mid_words[i-1][2].strip('.,')) and re.fullmatch(r'[.:]?\d\d', mid_words[i][2]):
            mid_words[i-1] = [mid_words[i-1][0], mid_words[i][1], mid_words[i-1][2].strip('.,') + ':' + mid_words[i][2].lstrip('.:')]
            del mid_words[i]
    all_chunks = []
    if intro.get('script'):
        all_chunks += chunks(align(intro['script'], json.load(open(src(intro['words'])))))
    for c in intro.get('text', []) if not intro.get('script') else []:
        all_chunks += chunks([[c[0], c[0] + .3, w] for w in c[1].split()] if False else
                             [[c[0] + i * 0.18, 0, w] for i, w in enumerate(c[1].split())])
    all_chunks += chunks(mid_words, t_mid - a)
    t_out = t_mid + (b - a)
    if outro.get('script'):
        all_chunks += chunks(align(outro['script'], json.load(open(src(outro['words'])))), t_out)
    for c in outro.get('text', []) if not outro.get('script') else []:
        all_chunks += chunks([[t_out + c[0] + i * 0.18, 0, w] for i, w in enumerate(c[1].split())])
    t_tail = t_out + outro['dur']
    for c in plan['tail']['text']:
        all_chunks += chunks([[t_tail + c[0] + i * 0.18, 0, w] for i, w in enumerate(c[1].split())])
    total = t_tail + plan['tail']['dur']
    for c in all_chunks:
        print(f"{c['t']:6.2f}  " + ' '.join(('*' + w + '*') if k else w for _, w, k in c['words']))

    # шоты на общей шкале
    shots = [dict(intro, kind='arthur', t0=0, t1=t_mid)]
    for s in plan['shots']:
        shots.append(dict(s, t0=t_mid + s['a'] - a, t1=t_mid + s['b'] - a))
    # склейку двигаем на начало ближайшей фразы: текст следующего кадра не мелькает на предыдущем
    starts = sorted(c['t'] for c in all_chunks)
    for i in range(1, len(shots) - 0):
        if i >= len(shots) or i == 1: continue
        b0 = shots[i]['t0']
        near = [t for t in starts if b0 - 1.0 < t < b0 - 0.01 and t > shots[i - 1]['t0'] + 0.8]
        if near:
            nb = max(near)
            while True:  # цепочка близких фраз - режем по самой ранней
                prev = [t for t in starts if nb - 0.9 < t < nb - 0.01 and t > shots[i - 1]['t0'] + 0.8]
                if not prev: break
                nb = min(prev)
            shots[i - 1]['t1'] = shots[i]['t0'] = nb
    shots.append(dict(outro, kind='arthur', t0=t_out, t1=t_out + outro['dur']))
    shots.append(dict(kind='tail', t0=t_tail, t1=total))

    out = base / 'build'; out.mkdir(exist_ok=True)
    enc = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                            '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium',
                            '-crf', '18', '-pix_fmt', 'yuv420p', str(out / 'video.mp4')], stdin=subprocess.PIPE)
    fi = 0
    for sh in shots:
        n = int(round(sh['t1'] * FPS)) - fi
        if sh['kind'] == 'tail':
            gen = (Image.new('RGBA', (W, H), (250, 250, 248, 255)) for _ in range(n)); box, mode = (160, 200, W - 160, 880), 'white'
        else:
            gen = shot_frames(sh, n / FPS); box, mode = text_box(sh)
        cache = {}
        for fr in gen:
            if fr is None: fr = Image.new('RGBA', (W, H), (250, 250, 248, 255))
            fr = fr.copy()
            t = fi / FPS
            cur = [c for c in all_chunks if c['t'] <= t + 1e-6]
            if cur:
                c = cur[-1]
                if id(c) not in cache: cache[id(c)] = layout(c, box, mode)
                draw_text(fr, cache[id(c)], t)
            enc.stdin.write(fr.convert('RGB').tobytes())
            fi += 1
        print('шот', sh['kind'], sh.get('src', ''), f"{sh['t0']:.2f}-{sh['t1']:.2f}", flush=True)
    enc.stdin.close(); enc.wait()

    # звук: Артур + озвучка + Артур, музыка ровно на music_db тише, лимитер
    def lufs(f):
        r = subprocess.run(['ffmpeg', '-i', f, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
        return float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
    ref = (lufs(src(intro['src'])) + lufs(src(outro['src']))) / 2
    g_in, g_out = -14 - lufs(src(intro['src'])), -14 - lufs(src(outro['src']))
    g_vo = -14 - lufs(src(plan['voice']))
    print(f'Артур {ref:.1f} LUFS, озвучка подгоняется к той же громкости')
    aud = out / 'voice.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y',
                    '-i', src(intro['src']), '-ss', str(a), '-to', str(b), '-i', src(plan['voice']), '-i', src(outro['src']),
                    '-filter_complex',
                    f"[0:a]atrim=0:{intro['dur']},asetpts=N/SR/TB,volume={g_in}dB,aresample=48000,aformat=channel_layouts=stereo[x];"
                    f"[1:a]volume={g_vo}dB,aresample=48000,aformat=channel_layouts=stereo[y];"
                    f"[2:a]atrim=0:{outro['dur']},asetpts=N/SR/TB,volume={g_out}dB,aresample=48000,aformat=channel_layouts=stereo[z];"
                    f"[x][y][z]concat=n=3:v=0:a=1,apad=whole_dur={total}[v]", '-map', '[v]', str(aud)], check=True)
    md = plan.get('music_db', -17)
    # музыку выравниваем по громкости (у треков бывает тихое вступление), затем плавный спад к концу
    flat = out / 'music_flat.wav'
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-stream_loop', '-1', '-ss', str(plan.get('music_start', 0)), '-i', str(ROOT / 'music' / plan['music']),
                    '-t', str(total), '-af', 'dynaudnorm=f=500:g=31:m=30:p=0.9', str(flat)], check=True)
    r0, r1 = plan.get('music_ramp', [0, 0])
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', str(out / 'video.mp4'), '-i', str(aud),
                    '-i', str(flat),
                    '-filter_complex',
                    f"[2:a]atrim=0:{total},volume={-14 + md - lufs(str(flat))}dB,volume='pow(10,({r0}+({r1}-{r0})*t/{total})/20)':eval=frame,aresample=48000,aformat=channel_layouts=stereo,"
                    f"afade=t=out:st={total - 2}:d=2[m];[1:a][m]amix=inputs=2:normalize=0,alimiter=limit=0.89[a]",
                    '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest',
                    str(out / plan['out'])], check=True)
    print('Готово:', out / plan['out'], f'{total:.2f} c')

main()
