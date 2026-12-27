"""Стиль «Академия» - ОТДЕЛЬНЫЙ стиль сборки (образец DfnpMzdP3nC, theacademy.sf). Описание: style/academy/STYLE.md
К обычным роликам Артура (tools/kz_build.py, STANDARD.md) отношения не имеет.

python3 tools/academy_build.py <план.json> [--out ролик.mp4] [--draft]
План: {"music": "calm/calm_02", "music_from": 15, "music_db": 0, "voice": "", "scenes": [...]}, пути - от папки плана.
Сцена: {"mode": ..., "text": "строка / строка", "photo": "a.jpg" | "clip": "a.mp4", "from": 0,
        "focus": [x, y], "beats": 5, "sfx": [["hit", 0.0, -3]], "music": false}
mode: flash  - вспышка из 3-4 картинок по 2-3 кадра (photos: [...])
      big    - слово за словом во весь экран на чёрном, сзади мелькают полосы картинки (photos), накопление - "stack": true
      full   - фото/видео на весь экран, медленный наезд, края размыты; строки слева набираются по словам
      card   - фото карточкой на чёрном; "label": {"text", "at": [x, y], "to": [x, y]} - подпись со стрелкой
      punch  - резкая склейка в крупный план того же фото ("zoom"), слово по центру выходит из размытия
      line   - чёрный экран, строка печатается по словам ("fade": true - появляется целиком)
      wipe   - карточка едет слева и накрывает текст прошлой сцены
      load   - полоса загрузки: сквозь неё видно следующий кадр ("photo2"), "count": [от, до]
      white  - белый экран, чёрный текст, фото въезжает справа
"say": полный текст голоса в сцене, "text" тогда - только опорные слова на экране (можно без "text").
Весь голос на экране (субтитры стиля): только "text", без "say". "+строка" - крупная строка (ключевое слово), " // " - следующий блок
сменяет прошлый; "yb": низ блока (доля высоты) вместо "y"; "big": размер крупной строки.
"color": "lime" - неоново-салатовый текст: субтитры-перевод чужой речи.
Финал после голоса: "outro": true, "dur": секунды, "sound": "фраза.wav" - своя речь из видео, "at": [время каждого слова].
С "voice" слова встают на слова голоса (scenes идут подряд по тексту), без голоса - на доли музыки.
"""
import argparse, json, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SFX = ROOT / 'style/academy/sfx'
FONT = str(ROOT / 'style/academy/fonts/Inter-ExtraBold.otf')
W, H, FPS, SR = 1080, 1920, 30, 44100
X0, XMAX, YMIN, YMAX = 108, 928, 300, 1190     # безопасная зона Reels
TRACK, LEAD = -0.045, 0.95                      # буквы сжаты на 4,5 %, шаг строк 0,95 размера
WHITE, BLACK, TINT, LIME = (252, 252, 254), (4, 3, 6), (255, 214, 0), (190, 255, 0)   # LIME - перевод чужой речи ("color": "lime")
SOFT = dict(full=96, card=92, white=96, line=96, wipe=92)   # размер текста по умолчанию
BOXES = []                                      # все надписи - для проверки безопасной зоны

ease = lambda x: 1 - (1 - np.clip(x, 0, 1)) ** 3


# ---------- текст
def font(sz): return ImageFont.truetype(FONT, int(sz))
def tlen(s, sz):
    return font(sz).getlength(s) + TRACK * sz * max(len(s) - 1, 0)
def draw_tracked(d, x, y, s, sz, fill=255):
    """Буквы с отрицательным трекингом (кернинг шрифта сохраняется); y - базовая линия."""
    f = font(sz)
    for i, ch in enumerate(s):
        d.text((x + f.getlength(s[:i + 1]) - f.getlength(ch) + i * TRACK * sz, y), ch, font=f, fill=fill, anchor='ls')
def lines_of(text): return [l.replace('+', '').split() for l in text.split('/') if l.strip()]
def fit(text, want, maxw=XMAX - X0):
    w = max(tlen(' '.join(l), 100) for l in lines_of(text))
    return min(want, int(maxw / w * 100))
def block(text, sz, sc):
    """Блоки " // " с крупными "+строками": [(маски слов, номер первого слова)]. Чистый текст - один блок как раньше."""
    out, k = [], 0
    for page in text.split('//'):
        L = [l.strip() for l in page.split('/') if l.strip()]
        zs = [fit(l, sc.get('big', 170) if l[0] == '+' else sz) for l in L]; n = min([z for z, l in zip(zs, L) if l[0] != '+'] or [0])
        zs = [z if l[0] == '+' else n for z, l in zip(zs, L)]; hh = [.74 * z + .19 * min(z, q) for z, q in zip(zs, zs[1:] + zs[-1:])]   # просвет между строками ровный и плотный, по меньшей из двух
        y = sc['yb'] * H - sum(hh) if sc.get('yb') else sc.get('y', .47) * H; ms = []
        for l, z, h in zip(L, zs, hh): ms += word_masks(l, z, X0, y); y += h
        out.append((ms, k)); k += len(ms)
    return out
def word_masks(text, sz, x, y, center=False):
    """[(маска, рамка)] по словам; y - верх блока."""
    out = []
    for i, l in enumerate(lines_of(text)):
        s = ' '.join(l); x0 = (W - tlen(s, sz)) / 2 if center else x
        base = y + 0.74 * sz + i * LEAD * sz
        BOXES.append((s, x0, base - 0.74 * sz, x0 + tlen(s, sz), base + 0.2 * sz))
        pos = 0
        for w in l:
            m = Image.new('L', (W, H)); pre = s[:pos]
            draw_tracked(ImageDraw.Draw(m), x0 + (tlen(pre + 'н', sz) - tlen('н', sz) if pre else 0), base, w, sz)
            out.append(np.asarray(m, np.float32) / 255); pos += len(w) + 1
    return out
def shade(m):
    """Мягкое затемнение под белым текстом на фото: плашки не видно, текст читается."""
    s = cv2.resize(m, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
    return cv2.resize(np.clip(cv2.GaussianBlur(s, (0, 0), 5) * 1.7, 0, 1) * 0.55, (W, H), interpolation=cv2.INTER_LINEAR)[..., None]
def paint(fr, m, col, a=1.0):
    ys = np.where(m.max(1) > 0)[0]
    if not len(ys): return fr
    y0, y1 = ys[0], ys[-1] + 1; k = (m[y0:y1] * a)[..., None]
    fr[y0:y1] = fr[y0:y1] * (1 - k) + np.array(col, np.float32) * k
    return fr


# ---------- картинка
class Src:
    def __init__(s, base, d):
        s.cap = None
        if d.get('clip'):
            s.cap = cv2.VideoCapture(str(base / d['clip'])); s.fps = s.cap.get(5) or 30; s.t0 = d.get('from', 0.0); s.n = -1; s.last = None
        else:
            s.im = np.asarray(ImageOps.exif_transpose(Image.open(base / d['photo'])).convert('RGB'))
    def at(s, t):
        if s.cap is None: return s.im
        n = int((s.t0 + t) * s.fps)
        if s.n < 0 or n < s.n: s.cap.set(cv2.CAP_PROP_POS_FRAMES, n); s.n = n - 1
        while s.n < n:
            ok, f = s.cap.read(); s.n += 1
            if not ok: break
            s.last = f
        if s.last is None: raise SystemExit('видео короче, чем нужно сцене')
        return s.last[..., ::-1]
def warp(im, focus, zoom, box=(0, 0, W, H)):
    """Картинка заполняет box, центр - focus (доли фото), zoom ≥ 1; сдвиг дробный, без дрожания."""
    x0, y0, x1, y1 = box; bw, bh = x1 - x0, y1 - y0; h, w = im.shape[:2]
    k = max(bw / w, bh / h) * zoom
    cx = np.clip(focus[0] * w, bw / 2 / k, w - bw / 2 / k); cy = np.clip(focus[1] * h, bh / 2 / k, h - bh / 2 / k)
    M = np.float32([[k, 0, bw / 2 - k * cx], [0, k, bh / 2 - k * cy]])
    return cv2.warpAffine(im, M, (bw, bh), flags=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
def grade(f):   # чуть контраста и мягкая тень снизу вверх, чтобы белый текст читался
    f = f.astype(np.float32); return np.clip((f - 118) * 1.10 + 112, 0, 255)
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
EDGE = np.clip((np.maximum(np.abs(_xx / W - .5) * 1.95, np.abs(_yy / H - .5) * 1.95) - 0.66) / 0.30, 0, 1)[..., None]
def edge_blur(f):
    """Края кадра уходят в размытие - взгляд держится в центре (главный приём образца)."""
    s = cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA); s = cv2.GaussianBlur(s, (0, 0), 3.2)
    return f * (1 - EDGE) + cv2.resize(s, (W, H), interpolation=cv2.INTER_LINEAR) * EDGE * 0.94
def duo(im, col=TINT):   # фото в одну краску - фактура для полос и вспышек
    g = cv2.cvtColor(im, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255; g = np.clip((g - .15) * 1.35, 0, 1)[..., None]
    return np.array(BLACK, np.float32) * (1 - g) + np.array(col, np.float32) * g
def card_box(im, sc):
    h, w = im.shape[:2]; cw = sc.get('width', 940); ch = min(int(cw * h / w), sc.get('height', 1250)); cy = sc.get('cy', 0.44) * H
    return int((W - cw) / 2), int(cy - ch / 2), int((W + cw) / 2), int(cy + ch / 2)
def put_card(fr, im, sc, zoom, dx=0):
    """Фото как отпечаток: чуть неровная трапеция и мягкий край 3 px."""
    x0, y0, x1, y1 = card_box(im, sc); c = warp(im, sc.get('focus', (.5, .5)), zoom, (0, 0, x1 - x0, y1 - y0)); c = grade(c)
    w, h = x1 - x0, y1 - y0; j = [(4, 3), (-3, 9), (-9, -4), (2, -10)]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]]); dst = np.float32([[x0 + dx + j[i][0] + p[0], y0 + j[i][1] + p[1]] for i, p in enumerate(src)])
    M = cv2.getPerspectiveTransform(src, dst)
    m = cv2.GaussianBlur(cv2.warpPerspective(np.ones((h, w), np.float32), M, (W, H)), (0, 0), 1.6)[..., None]
    return fr * (1 - m) + cv2.warpPerspective(c, M, (W, H), flags=cv2.INTER_LINEAR) * m
def arrow(at, to):
    """Стрелка от подписи к герою: дуга толщиной 15 px с круглыми концами."""
    m = Image.new('L', (W * 2, H * 2)); d = ImageDraw.Draw(m); a, b = np.array(at, float) * 2, np.array(to, float) * 2
    n = np.array([b[1] - a[1], -(b[0] - a[0])]); c = (a + b) / 2 + n * (0.28 if n[1] < 0 else -0.28)
    P = [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b) for t in np.linspace(0, 1, 60)]
    def stroke(ps, w=30):
        for p in ps: d.ellipse((p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2), fill=255)
        d.line(ps, fill=255, width=w, joint='curve')
    stroke(P); an = np.arctan2(b[1] - c[1], b[0] - c[0])
    for s in (2.55, -2.55): stroke([tuple(b), (b[0] + 96 * np.cos(an + s), b[1] + 96 * np.sin(an + s))])
    return np.asarray(m.resize((W, H), Image.LANCZOS), np.float32) / 255


# ---------- сцены: каждая - функция «время → кадр»
def make(sc, base, prev=None):
    mode = sc['mode']; D = sc['t1'] - sc['t0']; wt = sc['wt']; txt = sc.get('text', '')
    solid = lambda c: np.full((H, W, 3), c, np.float32)
    src = Src(base, sc) if sc.get('photo') or sc.get('clip') else None
    focus = sc.get('focus', (.5, .5)); z0 = sc.get('zoom', 1.0); push = sc.get('push', 0.03)     # наезд 3 % в секунду
    y = sc.get('y', 0.47) * H
    sh = []; shc = {}; rich = '+' in txt or '//' in txt or bool(sc.get('yb'))
    def pages(fr, B, t, col=WHITE):
        on = [b for b in B if t >= wt[b[1]]]
        if not on: return fr
        ms, k = on[-1]; n = sum(t >= x for x in wt[k:k + len(ms)])
        if col == WHITE and src is not None:
            q = (k, n)
            if q not in shc: shc[q] = shade(np.minimum(sum(ms[:n]), 1))
            fr = fr * (1 - shc[q])
        for m in ms[:n]: fr = paint(fr, m, LIME if sc.get('color') == 'lime' else col)
        return fr
    def typed(fr, ms, t, col=WHITE):
        if isinstance(ms, tuple): return pages(fr, ms[0], t, col)
        n = sum(t >= x for x in wt[:len(ms)])
        if col == WHITE and src is not None and n:      # тень под уже появившимися словами
            if not sh: sh.extend(shade(np.minimum(sum(ms[:i + 1]), 1)) for i in range(len(ms)))
            fr = fr * (1 - sh[n - 1])
        for m, s in zip(ms, wt):
            if t >= s: fr = paint(fr, m, col)
        return fr
    if mode == 'flash':
        ims = [np.asarray(Image.open(base / p).convert('RGB')) for p in sc['photos']]
        looks = [lambda f: f, lambda f: duo(f), lambda f: 255 - duo(f, (255, 255, 255)), lambda f: 255 - f]
        def fn(t):
            k = int(t * FPS / 2.5); im = ims[k % len(ims)]
            return looks[k % 4](warp(im, (.5, .4), 1 + .35 * (k % 3))).astype(np.float32)
    elif mode == 'big':
        tex = [duo(warp(np.asarray(Image.open(base / p).convert('RGB')), (.5, .4), 1.25)) for p in sc['photos']]
        groups = [g.strip() for g in txt.split('/')]; stack = sc.get('stack')
        ms = []
        if stack:
            sz = fit(txt, sc.get('size', 230)); hh = sz * LEAD * len(groups); ms = [None] * len(groups)
            allm = word_masks(txt, sz, X0, 0.39 * H - hh / 2); k = 0
            for i, g in enumerate(groups):
                n = len(g.split()); ms[i] = sum(allm[k:k + n]); k += n
        else:
            for g in groups:
                sz = fit(g, sc.get('size', 300)); ms.append(sum(word_masks(g, sz, X0, 0.39 * H - sz / 2)))
        starts, k = [], 0
        for g in groups: starts.append(wt[k]); k += len(g.split())
        rng = np.random.default_rng(7)
        bars = []
        for _ in range(int(D * FPS / 3) + 2):   # новая полоса каждые 3 кадра: узкая, широкая или блок снизу
            r = rng.random(); w = int(W * (rng.uniform(.02, .10) if r < .55 else rng.uniform(.22, .38))); x = int(rng.uniform(0, W - w))
            bars.append((x, 0, x + w, H) if r < .85 else (x, int(H * rng.uniform(.5, .62)), min(x + int(W * .45), W), H))
        def fn(t):
            i = max([j for j, s in enumerate(starts) if t >= s], default=-1); q = int(t * FPS / 3); fr = solid(BLACK)
            x0, y0, x1, y1 = bars[q]; fin = t > D - sc.get('fill', 0.17); tx = tex[(q // 4) % len(tex)]
            if fin: fr = tx * 0.62
            else: fr[y0:y1, x0:x1] = tx[y0:y1, x0:x1] * 0.8
            if i >= 0:
                for m in (ms[:i + 1] if stack else ms[i:i + 1]): fr = paint(fr, m, WHITE)
            return fr
    elif mode == 'punch':
        sz = fit(txt, sc.get('size', 170)); m = sum(word_masks(txt, sz, 0, sc.get('y', .5) * H, center=True)); msh = shade(m)
        def fn(t):
            fr = edge_blur(grade(warp(src.at(t), focus, z0 * (1 + push * t))))
            u = t - wt[0]
            if u < 0: return fr
            b = 16 * (1 - ease(u / 0.42))                 # резкость наводится за 0,4 с
            fr = fr * (1 - msh * float(ease(u / 0.3)))
            return paint(fr, cv2.GaussianBlur(m, (0, 0), b) if b > .4 else m, WHITE)
    elif mode in ('full', 'card', 'wipe'):
        ms = (block(txt, sc.get('size', SOFT[mode]), sc),) if rich else word_masks(txt, fit(txt, sc.get('size', SOFT[mode])), sc.get('x', X0), y) if txt else []
        lab = sc.get('label'); lm = None
        if lab:
            ls = lab.get('size', 88); ax, ay = lab['at']
            lm = np.maximum(arrow((ax + tlen(lab['text'], ls) / 2, ay - (20 if lab['to'][1] < ay else -ls)), lab['to']), sum(word_masks(lab['text'], ls, ax, ay)))
            wt = wt[len(lab['text'].split()) if not lab.get('extra') else 0:] if rich else wt[-len(ms):] if ms else wt; lsh = shade(lm)
        under = prev(1e3) if mode == 'wipe' and prev else None
        def fn(t):
            if mode == 'full': fr = edge_blur(grade(warp(src.at(t), focus, z0 * (1 + push * t))))
            else:
                p = ease(t / 0.75) if mode == 'wipe' else 1
                fr = under.copy() if under is not None and p < .80 else solid(BLACK)
                fr = put_card(fr, src.at(t), sc, z0 * (1 + push * t), int((p - 1) * W))
            if lm is not None and t >= lab.get('t', 0.08): fr = paint(fr * (1 - lsh), lm, WHITE)
            return typed(fr, ms, t)
    elif mode == 'line':
        ms = (block(txt, sc.get('size', SOFT['line']), dict(y=.36) | sc),) if rich else word_masks(txt, fit(txt, sc.get('size', SOFT['line'])), X0, sc.get('y', .36) * H, center=sc.get('center', False))
        def fn(t):
            if sc.get('fade'): return paint(solid(BLACK), sum(ms), WHITE, .35 + .65 * float(np.clip(t / .45, 0, 1)))
            return typed(solid(BLACK), ms, t)
    elif mode == 'load':
        im2 = np.asarray(Image.open(base / sc['photo2']).convert('RGB')); a, b = sc['count']; n = 16
        inner = warp(im2, sc.get('focus2', (.5, .4)), 1.1).astype(np.float32); inner = np.clip(inner * 1.15 + 18, 0, 255)
        bg0 = cv2.GaussianBlur(warp(src.at(0), focus, z0 * 1.05), (0, 0), 14)
        def fn(t):
            p = float(np.clip(t / (D - 0.08), 0, 1)); fr = grade(bg0) * 0.55; m = Image.new('L', (W, H)); d = ImageDraw.Draw(m)
            hw = (0.24 + 0.14 * p) * W; cy = 0.40 * H; hh = 74 + 26 * p; th = 13          # рамка растёт вместе с загрузкой
            d.rectangle((W / 2 - hw, cy - hh, W / 2 + hw, cy + hh), outline=255, width=th)
            x0, x1 = W / 2 - hw + 26, W / 2 + hw - 26; st = (x1 - x0) / n
            for i in range(int(p * n + 1e-6)): d.rectangle((x0 + i * st, cy - hh + 26, x0 + (i + .72) * st, cy + hh - 26), fill=255)
            k = (np.asarray(m, np.float32) / 255)[..., None]; fr = fr * (1 - k) + inner * k
            lbl = Image.new('L', (W, H)); s = str(int(round(a + (b - a) * p))); draw_tracked(ImageDraw.Draw(lbl), (W - tlen(s, 150)) / 2, cy - hh - 50, s, 150)
            return paint(fr, np.asarray(lbl, np.float32) / 255, WHITE)
    elif mode == 'white':
        ms = (block(txt, sc.get('size', SOFT['white']), dict(y=.17) | sc),) if rich else word_masks(txt, fit(txt, sc.get('size', SOFT['white'])), X0, sc.get('y', .17) * H)
        def fn(t):
            p = ease((t - sc.get('in', .15)) / 0.3)
            return typed(put_card(solid(WHITE), src.at(t), sc, z0 * (1 + push * t), int((1 - p) * W * 1.1)), ms, t, BLACK)
    else: raise SystemExit(f'неизвестный mode: {mode}')
    return fn


# ---------- время
def beat_grid(path, t0):
    """Темп и первая доля после t0: (секунд на долю, смещение)."""
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(t0), '-t', '40', '-i', path, '-ac', '1', '-ar', '11025', '-f', 's16le', '-'],
                                     capture_output=True, check=True).stdout, np.int16) / 32768.
    hop = 110; S = np.log1p(100 * np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(a, 512)[::hop] * np.hanning(512), axis=1)))
    o = np.maximum(np.diff(S, axis=0), 0).mean(1); fps = 11025 / hop; best = (-1, 0, 0)
    for bpm in np.arange(84, 150, .25):
        p = fps * 60 / bpm; k = np.arange(int(len(o) / p) - 1)
        v = [o[np.round(k * p + f).astype(int)].mean() for f in np.arange(0, p, 1)]
        if max(v) > best[0]: best = (max(v), p / fps, int(np.argmax(v)) / fps)
    return best[1], best[2]
def norm(x): return re.sub(r'[^0-9a-zа-яёәғқңөұүһі]', '', x.lower())
def hear(a):
    """Распознать кусок голоса: (звук 16 кГц, сдвиг, язык) -> [[слово, начало, конец]]. Без initial_prompt: с ним whisper терял начало."""
    from faster_whisper import WhisperModel
    segs, _ = WhisperModel('medium', compute_type='int8', cpu_threads=2).transcribe(a[0], language=a[2], word_timestamps=True, condition_on_previous_text=False)
    return [[w.word, round(w.start + a[1], 3), round(w.end + a[1], 3)] for s in segs for w in s.words]
def voice_words(voice, words, lang):
    import difflib, hashlib
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', voice, '-ac', '1', '-ar', '16000', '-f', 's16le', '-'], capture_output=True, check=True).stdout
    cache = Path(voice).with_suffix('.words.json'); key = hashlib.md5(raw).hexdigest() + lang
    old = json.loads(cache.read_text()) if cache.exists() else {}
    if old.get('key') == key: heard = old['words']
    else:
        x = np.frombuffer(raw, np.int16).astype(np.float32) / 32768; cut = 0
        if len(x) > 30 * 16000:                     # длинный голос - две части, разрез в самой тихой паузе у середины
            w = 4800; m = len(x) // 2; r = range(m - 6 * 16000, m + 6 * 16000, 800)
            cut = min(r, key=lambda q: float((x[q:q + w] ** 2).sum())) + w // 2
        parts = [(x[:cut], 0, lang), (x[cut:], cut / 16000, lang)] if cut else [(x, 0, lang)]
        with ProcessPoolExecutor(2) as ex: heard = [w for p in ex.map(hear, parts) for w in p]
        cache.write_text(json.dumps(dict(key=key, words=heard), ensure_ascii=False))
    A = [(c, i) for i, w in enumerate(words) for c in norm(w)]; B = [(c, i) for i, w in enumerate(heard) for c in norm(w[0])]; T = {}
    for b in difflib.SequenceMatcher(a=''.join(c for c, _ in A), b=''.join(c for c, _ in B), autojunk=False).get_matching_blocks():
        for j in range(b.size): T.setdefault(A[b.a + j][1], heard[B[b.b + j][1]][1])
    ks = sorted(T); print(f'совпадение текста с голосом: {len(ks) / max(len(words), 1):.0%}')
    if len(ks) < 0.6 * len(words): sys.exit('текст не совпал с голосом')
    return np.maximum.accumulate(np.interp(range(len(words)), ks, [T[k] for k in ks])), heard[-1][2]
def shown(sc): return ((sc['label']['text'] + ' ') if sc.get('label') and not sc['label'].get('extra') else '') + sc.get('text', '').replace('/', ' ').replace('+', '')   # extra - подписи нет в голосе
def spoken(sc): return sc.get('say') or shown(sc)
def key_times(sc, T):
    """Опорные слова экрана встают на те же слова голоса; цифры и другие несовпавшие - рядом с соседними."""
    show = shown(sc).split()
    if not sc.get('say') or not show: return [T[min(i, len(T) - 1)] for i in range(len(show))] if T else []
    say = [norm(w) for w in sc['say'].split()]; out = [None] * len(show); j = len(say)
    for i in range(len(show) - 1, -1, -1):          # с конца: короткое слово цепляется за ближайшее к своей фразе
        k = next((k for k in range(j - 1, -1, -1) if norm(show[i]) and say[k] == norm(show[i])), None)
        if k is not None: out[i] = T[k]; j = k
    ks = [i for i, x in enumerate(out) if x is not None]
    if not ks and not sc.get('text'): return [T[0]] * len(show)
    if not ks: print(f'  ⚠ слов экрана нет в голосе: «{shown(sc)}»'); return [T[0] + .12 * i for i in range(len(show))]
    first = ks[0]; out = [out[i] if out[i] is not None else (max(T[0], out[first] - .25 * (first - i)) if i < first else None) for i in range(len(out))]
    ks = [i for i, x in enumerate(out) if x is not None]
    return [out[i] if out[i] is not None else float(np.interp(i, ks + [ks[-1] + 9], [out[q] for q in ks] + [out[ks[-1]] + 1.8])) for i in range(len(out))]
def schedule(plan, base, music):
    ALL = plan['scenes']; S = [s for s in ALL if not s.get('outro')]; beat, off = beat_grid(music, plan.get('music_from', 0)); plan['music_from'] = plan.get('music_from', 0) + off
    print(f'темп {60 / beat:.1f} BPM')
    if plan.get('voice'):
        words = [w for s in S for w in spoken(s).split()]; T, end = voice_words(str(base / plan['voice']), words, plan.get('lang', 'ru'))
        lead = sum(s.get('beats', 1) * beat for s in S if s['mode'] == 'flash'); plan['voice_at'] = lead; T = T + lead; k = 0
        for s in S: s['_n'] = len(spoken(s).split()); s['_t'] = list(T[k:k + s['_n']]); k += s['_n']
        t = 0.0
        for i, s in enumerate(S):
            s['t0'] = t; nx = next((q['_t'][0] for q in S[i + 1:] if q['_t']), end + lead + plan.get('tail', 1.5))
            silent = [q for q in S[i + 1:]]; gap = 0
            for q in silent:                       # немые сцены (load) забирают время перед следующей фразой
                if q['_t']: break
                gap += q.get('beats', 2) * beat
            t = s['t0'] + s.get('beats', 2) * beat if not s['_t'] else max(nx - gap - 0.04, s['_t'][-1] + .25)
            s['t1'] = t; s['wt'] = [max(x - s['t0'], 0) for x in key_times(s, s['_t'])]
    else:
        n = 0.0
        for s in S:
            s['t0'] = n * beat; n += s.get('beats', max(2, round(len(s['say'].split()) / 2.6 / beat)) if s.get('say') else 4)
            s['t1'] = n * beat; D = s['t1'] - s['t0']; ws = shown(s).split(); N = len(ws)
            if s['mode'] == 'big':                # каждая группа - на свою долю
                s['wt'] = [i * beat * s.get('step', 1) for i, g in enumerate(s['text'].split('/')) for _ in g.split()]
            elif s['mode'] == 'punch': s['wt'] = [0.10] * N
            else:
                a = .55 if s['mode'] in ('wipe', 'white') else .1
                s['wt'] = [a + i * min(.27, max(D * .55 - a, .2) / max(N, 1)) for i in range(N)]
        S[-1]['t1'] += plan.get('tail', 1.5)
    t = S[-1]['t1']
    for s in ALL[len(S):]: s['t0'] = t; t += s['dur']; s['t1'] = t; s['wt'] = s.get('at', [0.0] * len(shown(s).split()))
    S = ALL
    for s in S: s['t0'] = round(s['t0'] * FPS) / FPS; s['t1'] = round(s['t1'] * FPS) / FPS
    return beat


# ---------- звук
def audio(plan, base, music, beat, out):
    S = plan['scenes']; total = S[-1]['t1']; N = int(total * SR)
    def load(p, ss=0, af=None):
        c = ['ffmpeg', '-v', 'error', '-ss', str(ss), '-i', str(p), '-t', str(total + 1)] + (['-af', af] if af else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
        return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
    mix = np.zeros((N + SR * 3, 2), np.float32)
    def add(a, t, db=0.0):
        i = max(int(t * SR), 0); a = a[:len(mix) - i]; mix[i:i + len(a)] += a * 10 ** (db / 20)
    mu = load(music, plan['music_from'], 'loudnorm=I=-14:TP=-2'); g = np.ones(N, np.float32)
    for s in S:                                    # "music": false - музыка обрывается, остаётся голос или тишина
        if s.get('music') is False: g[int(s['t0'] * SR):int(s['t1'] * SR)] = 0
    k = int(.012 * SR); g = np.convolve(np.pad(g, (k // 2, k - k // 2 - 1), mode='edge'), np.ones(k) / k, 'valid')
    e = int(next((s['t0'] for s in S if s.get('outro')), total) * SR); f = int(1.6 * SR); g[e - f:e] *= np.linspace(1, 0, f) ** 1.5; g[e:] = 0
    for s in S:
        if s.get('sound'): add(load(base / s['sound'], 0, 'loudnorm=I=-15:TP=-2'), s['t0'])
    mu = mu[:N] * g[:len(mu), None]; add(mu, 0, plan.get('music_db', -14 if plan.get('voice') else 0))
    if plan.get('voice'): add(load(base / plan['voice'], 0, 'loudnorm=I=-14:TP=-2'), plan['voice_at'])
    DEF = dict(flash=[['glitch', 0, -8]], punch=[['sub', 0, -3]], wipe=[['slide', 0, 0], ['sub', .05, -4]], load=[['whoosh', 0, -8]],
               white=[['whoosh', .12, -6]], card=[['shutter', 0, -9]], full=[['shutter', 0, -11]])
    log = []
    for s in S:
        L = s.get('sfx', DEF.get(s['mode'], []))
        if s['mode'] == 'big' and 'sfx' not in s:  # низкий удар на каждое новое слово
            L = [['hit', x, -7] for x in sorted(set(s['wt']))]
        if s['mode'] == 'line' and 'sfx' not in s and not s.get('fade'): L = [['key', x, -5] for x in s['wt']]
        for name, dt, db in L:
            a = load(SFX / f'{name}.m4a')
            if name == 'hit': a = a[:int(max(beat, .3) * SR)]; a[-2000:] *= np.linspace(1, 0, 2000)[:, None]
            t = s['t0'] + dt
            if name in ('riser', 'swell'): t = s['t1'] - len(a) / SR + dt     # нарастание заканчивается ровно на склейке
            add(a, t, db); log.append((round(t, 2), name))
    print('звуки:', log)
    raw = out.with_suffix('.f32'); mix[:N].tofile(raw); src = ['-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', str(raw)]
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *src, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])   # ровное усиление + лимитер: обрывы музыки не «подтягиваются»
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *src, '-af', f'volume={-13.6 - I:.2f}dB,alimiter=limit=0.84:level=false', str(out)], check=True); raw.unlink()


# ---------- сборка
def render_scene(a):
    i, plan, base, out, crf = a; cv2.setNumThreads(1); S = plan['scenes']; s = S[i]
    prev = make(S[i - 1], base) if s['mode'] == 'wipe' and i else None
    BOXES.clear(); fn = make(s, base, prev); n = round((s['t1'] - s['t0']) * FPS)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264',
                          '-preset', 'veryfast', '-crf', str(crf), '-threads', '1', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
    for k in range(n): p.stdin.write(np.clip(fn(k / FPS), 0, 255).astype(np.uint8).tobytes())
    p.stdin.close()
    if p.wait(): raise SystemExit('ffmpeg упал')
    return i, list(BOXES)
def check(plan, boxes, video):
    err = []; f = font(100); nd = bytes(f.getmask('\U0010FFFD'))
    for t, x0, y0, x1, y1 in boxes:
        if x0 < X0 - 8 or x1 > XMAX + 8 or y0 < YMIN - 8 or y1 > YMAX + 8: err.append(f'текст вне безопасной зоны: «{t}» x {x0:.0f}-{x1:.0f}, y {y0:.0f}-{y1:.0f}')
        bad = [c for c in t if not c.isspace() and bytes(f.getmask(c)) == nd]
        if bad: err.append(f'в шрифте нет букв {bad}: «{t}»')
        if '—' in t: err.append(f'длинное тире: «{t}»')
    seen = {}
    for i, s in enumerate(plan['scenes'], 1):
        k = (s.get('photo') or s.get('clip'), round(s.get('from', 0)))
        jump = s['mode'] == 'punch' or (s.get('zoom', 1) >= 1.5 and seen.get(k) == i - 1)   # прыжок в крупный план того же фото - приём стиля
        if k[0] and k in seen and not jump: err.append(f'повтор кадра: {k[0]} в сценах {seen[k]} и {i}')
        if k[0]: seen.setdefault(k, i)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(video), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    I = float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1])
    if abs(I + 14) > 1.5: err.append(f'громкость {I} LUFS, нужно -14')
    print(f'громкость {I} LUFS'); [print('  ✗', e) for e in err]
    if not err: print('  ✓ проверка пройдена, дальше - раскадровка глазами')
    return err
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('plan'); ap.add_argument('--out'); ap.add_argument('--draft', action='store_true')
    a = ap.parse_args(); pf = Path(a.plan).resolve(); base = pf.parent; plan = json.load(open(pf)); out = Path(a.out or pf.with_suffix('.mp4')).resolve()
    music = base / plan['music'] if (base / plan['music']).exists() else ROOT / 'music' / (plan['music'] + ('' if plan['music'].endswith('.m4a') else '.m4a'))
    beat = schedule(plan, base, str(music)); work = out.parent / (out.stem + '_parts'); work.mkdir(parents=True, exist_ok=True)
    jobs = [(i, plan, base, work / f'{i:02d}.mp4', 26 if a.draft else 17) for i in range(len(plan['scenes']))]
    with ProcessPoolExecutor(4) as ex:
        fa = ex.submit(audio, plan, base, music, beat, work / 'mix.wav'); R = list(ex.map(render_scene, jobs)); fa.result()
    (work / 'l.txt').write_text(''.join(f"file '{j[3].name}'\n" for j in jobs))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', str(work / 'l.txt'), '-i', str(work / 'mix.wav'), '-c:v', 'libx264', '-preset',
                    'veryfast' if a.draft else 'medium', '-crf', '20', '-maxrate', '8000k', '-bufsize', '16000k', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                    '-movflags', '+faststart', str(out)], check=True)
    err = check(plan, [b for _, bs in R for b in bs], out)
    print(out, f"{plan['scenes'][-1]['t1']:.1f} с, сцены:", ' '.join(f"{s['mode']}@{s['t0']:.2f}" for s in plan['scenes']))
    sys.exit(1 if err else 0)


if __name__ == '__main__': main()
