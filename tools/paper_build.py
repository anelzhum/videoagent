"""Бумажный коллаж (в духе Vox): фото-карточки на бумаге в клетку + текст по словам + музыка, без голоса.
python3 tools/paper_build.py <папка проекта>   (в папке scenes.json, см. projects/whatif)
Текст - по STANDARD.md: Druk Wide капсом, акцент Ouvality строчными (имена с заглавной) на жёлтом маркере #FFE600,
всё в безопасной зоне (x 108..868, y >= 300), справа снизу пусто. Фото двигаются справа налево.
"""
import json, math, random, re, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30
PD = Path(sys.argv[1]).resolve()
CFG = json.load(open(PD / 'scenes.json'))
PREVIEW = '--preview' in sys.argv
md = (ROOT / CFG['script']).read_text(encoding='utf-8')
sec = re.search(r'^## \d+\. ' + re.escape(CFG['section']) + r'\s*$(.*?)(?=^## |\Z)', md, re.S | re.M).group(1)
phrases = [m.group(1).strip() for m in re.finditer(r'^\d+\. (.+)$', sec, re.M)]
assert len(phrases) == len(CFG['scenes']), (len(phrases), len(CFG['scenes']))

INK, PAPER, GRID, YEL = (26, 24, 22), (239, 231, 214), (214, 203, 180), (255, 230, 0)
FD_P = str(ROOT / 'fonts/DrukWideCyr-Bold.otf'); FO_P = str(ROOT / 'fonts/Ouvality-Regular.ttf')
X0, MAXW, Y_TEXT = 108, 800, 300
TAIL = CFG.get('tail_sec', 3.0)

def dur(p):
    n = len(p.replace('*', '').replace(' / ', ' '))
    return round(max(2.6, n / 15 + 1.0), 2)
durs = [dur(p) for p in phrases]
starts = np.cumsum([0] + durs[:-1]).tolist()
total = sum(durs) + TAIL
NF = int(total * FPS)

# ---------- бумага: клетка, волокна, виньетка (статично) + зерно (меняется 10 раз/с)
rng = np.random.default_rng(7)
bg = Image.new('RGB', (W, H), PAPER); d = ImageDraw.Draw(bg)
for x in range(0, W, 54): d.line([(x, 0), (x, H)], fill=GRID, width=2 if x % 270 == 0 else 1)
for y in range(0, H, 54): d.line([(0, y), (W, y)], fill=GRID, width=2 if y % 270 == 0 else 1)
fib = rng.normal(0, 1, (H // 4, W // 4)).astype(np.float32)
fib = np.array(Image.fromarray(((fib * 18) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)).astype(np.float32) - 128
yy, xx = np.mgrid[0:H, 0:W]
vig = 1 - 0.28 * (((xx - W / 2) / (W / 1.2)) ** 2 + ((yy - H / 2) / (H / 1.2)) ** 2)
BG = (np.array(bg).astype(np.float32) + fib[..., None] * 0.35) * vig[..., None]
GRAINS = [rng.normal(0, 6, (H // 2, W // 2)).astype(np.float32) for _ in range(4)]
GRAINS = [np.array(Image.fromarray((g + 128).clip(0, 255).astype(np.uint8)).resize((W, H))).astype(np.float32) - 128 for g in GRAINS]

# ---------- текст
FD = {s: ImageFont.truetype(FD_P, s) for s in (48, 60)}
FO = {s: ImageFont.truetype(FO_P, s) for s in (112, 130)}
names = set()
for p in phrases:
    for m in re.finditer(r'\*([^*]+)\*', p):
        for w in m.group(1).split():
            if w[:1].isupper(): names.add(w.strip('.,:;!?«»'))
def tokens(p):
    out, acc = [], False
    for part in re.split(r'(\*)', p):
        if part == '*': acc = not acc; continue
        for w in part.split(): out.append((w, acc))
    return out
def word_text(w, acc):
    w = w.replace('—', '-')
    if not acc: return w.upper()
    return w if w.strip('«».,:;!?"') in names else w.lower()
def layout(p, hook):
    sd, so = (60, 130) if hook else (48, 112)
    fd, fo = FD[sd], FO[so]
    lines = []
    for part in p.split(' / '):
        cur, x = [], 0.0
        for w, acc in tokens(part):
            t = word_text(w, acc); wd = (fo if acc else fd).getlength(t); sp = sd * 0.32
            if cur and x + sp + wd > MAXW: lines.append(cur); cur, x = [], 0.0
            if cur: x += sp
            cur.append((t, acc, x, wd)); x += wd
        if cur: lines.append(cur)
    return lines, sd, so
def ease(t): t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3
def back(t):
    t = max(0.0, min(1.0, t)); c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def draw_text(img, p, t0, tl, hook, y0=Y_TEXT):
    """Слова появляются по одному за первую половину фразы; акцент - Ouvality на маркере."""
    lines, sd, so = layout(p, hook)
    n = sum(len(l) for l in lines); reveal = min(1.6, 0.30 * n)
    lead = sd * 1.55; k = 0; d = ImageDraw.Draw(img)
    marks = Image.new('RGBA', img.size, (0, 0, 0, 0)); md_ = ImageDraw.Draw(marks)
    words = []
    for li, line in enumerate(lines):
        base = y0 + li * lead + sd
        for txt, acc, x, wd in line:
            st = t0 + 0.08 + reveal * k / max(n, 1); k += 1
            a = tl - st
            if a < 0: continue
            words.append((txt, acc, X0 + x, base, wd, a))
    for txt, acc, x, base, wd, a in words:      # маркер рисуется слева направо (как рука)
        if acc:
            pr = ease(a / 0.35); h = sd * 0.62
            rnd = random.Random(hash(txt) & 0xffff)
            pts = [(x - 8, base - h * 0.95 + rnd.uniform(-3, 3)), (x - 8 + (wd + 16) * pr, base - h * 1.0 + rnd.uniform(-3, 3)),
                   (x - 8 + (wd + 16) * pr, base + 6 + rnd.uniform(-2, 2)), (x - 8, base + 8 + rnd.uniform(-2, 2))]
            md_.polygon(pts, fill=YEL + (235,))
    img.alpha_composite(marks)
    for txt, acc, x, base, wd, a in words:
        s = back(a / 0.18) if a < 0.18 else 1.0
        f = FO[so] if acc else FD[sd]
        if s >= 0.999:
            d.text((x, base), txt, font=f, fill=INK + (255,), anchor='ls')
        else:   # pop: слово чуть меньше и растёт до 100%
            fs = max(8, int((so if acc else sd) * (0.8 + 0.2 * s)))
            ff = ImageFont.truetype(FO_P if acc else FD_P, fs)
            d.text((x, base), txt, font=ff, fill=INK + (int(255 * min(1, a / 0.1)),), anchor='ls')

# ---------- фото-карточки
cache = {}
def card(path, cw, ch, crop=None):
    key = (path, cw, ch, tuple(crop or ()))
    if key in cache: return cache[key]
    im = Image.open(PD / path).convert('RGB')
    if crop:
        a, b, c, e = crop; im = im.crop((int(a * im.width), int(b * im.height), int(c * im.width), int(e * im.height)))
    r = cw / ch
    if im.width / im.height > r:
        nw = int(im.height * r); im = im.crop(((im.width - nw) // 2, 0, (im.width - nw) // 2 + nw, im.height))
    else:
        nh = int(im.width / r); top = int((im.height - nh) * 0.25); im = im.crop((0, top, im.width, top + nh))
    im = im.resize((cw, ch), Image.LANCZOS)
    B = 16
    c_ = Image.new('RGBA', (cw + 2 * B, ch + 2 * B), (250, 248, 242, 255)); c_.paste(im, (B, B))
    tape = Image.new('RGBA', (170, 46), (236, 224, 190, 190))
    c_.alpha_composite(tape, ((cw + 2 * B - 170) // 2, 0))
    cache[key] = c_
    return c_
def place(img, c, cx, cy, ang, scale, alpha=1.0):
    if scale != 1.0: c = c.resize((max(1, int(c.width * scale)), max(1, int(c.height * scale))), Image.BILINEAR)
    c = c.rotate(ang, resample=Image.BICUBIC, expand=True)
    sh = Image.new('RGBA', c.size, (0, 0, 0, 0)); sh.putalpha(c.getchannel('A').point(lambda v: int(v * 0.42 * alpha)))
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    img.alpha_composite(sh, (int(cx - c.width / 2 + 12), int(cy - c.height / 2 + 18)))
    if alpha < 1: c.putalpha(c.getchannel('A').point(lambda v: int(v * alpha)))
    img.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))

def draw_scene(img, i, tl):
    sc = CFG['scenes'][i]; t0 = starts[i]; D = durs[i] if i < len(durs) - 1 else durs[i] + TAIL
    a = tl - t0; drift = -60 * (a / D)                 # движение справа налево
    cards = sc['cards']; CY = 1010
    def ent(delay=0.0): return ease((a - delay) / 0.4)
    if len(cards) == 1:
        e = ent(); c = card(cards[0], 720, 600, sc.get('crop'))
        place(img, c, W / 2 + 30 + drift, CY + 120 * (1 - e), -2.0 + 1.2 * (a / D), 0.94 + 0.06 * e + 0.03 * a / D, e)
    elif sc.get('seq'):          # вторая карточка ложится поверх первой на середине фразы
        e1, e2 = ent(), ent(D * 0.45)
        place(img, card(cards[0], 560, 640), 380 + drift, CY + 120 * (1 - e1), -5, 0.95 + 0.05 * e1, e1)
        if e2 > 0: place(img, card(cards[1], 560, 640), 640 + drift + 200 * (1 - e2), CY + 40, 4, 1.0, e2)
    elif sc.get('swap'):         # две карточки меняются местами
        e = ent(); s = ease((a - D * 0.45) / 0.7)
        xl, xr = 330, 760
        cr = sc.get('crops', [None, None]); ca, cb = card(cards[0], 420, 560, cr[0]), card(cards[1], 420, 560, cr[1])
        ya, yb = CY - 30 * math.sin(math.pi * s) * 4, CY + 30 * math.sin(math.pi * s) * 4
        place(img, ca, xl + (xr - xl) * s + drift * 0.5, ya + 120 * (1 - e), -4 + 8 * s, 1.0, e)
        place(img, cb, xr - (xr - xl) * s + drift * 0.5, yb + 120 * (1 - e), 4 - 8 * s, 1.0, e)
    else:
        e1, e2 = ent(), ent(0.25)
        place(img, card(cards[0], 430, 580), 320 + drift, CY + 120 * (1 - e1), -4, 0.95 + 0.05 * e1, e1)
        place(img, card(cards[1], 430, 580), 770 + drift, CY + 30 + 120 * (1 - e2), 3.5, 0.95 + 0.05 * e2, e2)

def frame(f):
    tl = f / FPS
    i = max(k for k in range(len(starts)) if starts[k] <= tl)
    arr = BG + GRAINS[int(tl * 10) % 4][..., None] * 0.5
    zoom = 1 + 0.03 * tl / total                       # почти незаметный наезд камеры
    img = Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert('RGBA')
    draw_scene(img, i, tl)
    in_tail = tl >= sum(durs)
    if not in_tail: draw_text(img, phrases[i], starts[i], tl, hook=(i == 0))
    else:
        draw_text(img, CFG['tail'], sum(durs), tl, hook=False)
    if zoom > 1.0005:
        zw, zh = int(W / zoom), int(H / zoom)
        img = img.crop(((W - zw) // 2, (H - zh) // 2, (W - zw) // 2 + zw, (H - zh) // 2 + zh)).resize((W, H), Image.BILINEAR)
    fade = min(1.0, tl / 0.4)                          # въезд из мягкого фокуса
    if fade < 1: img = img.filter(ImageFilter.GaussianBlur(8 * (1 - fade)))
    return img.convert('RGB')

if PREVIEW:
    for tl in [float(x) for x in sys.argv[sys.argv.index('--preview') + 1].split(',')]:
        frame(int(tl * FPS)).save(PD / f'prev_{tl:.1f}.jpg', quality=88)
    sys.exit()

silent = PD / 'video.mp4'
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', str(silent)], stdin=subprocess.PIPE)
for f in range(NF):
    p.stdin.write(frame(f).tobytes())
    if f % 150 == 0: print(f'{f}/{NF}', flush=True)
p.stdin.close(); p.wait()
# музыка - единственный звук: ровно, -14 LUFS, затухание 2 с
out = PD / (PD.name + '.mp4')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(silent), '-i', str(ROOT / CFG['music']), '-filter_complex',
                f"[1:a]atrim=0:{total:.2f},asetpts=N/SR/TB,loudnorm=I=-14:TP=-1.5,afade=t=out:st={total - 2:.2f}:d=2[a]",
                '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-ar', '44100', '-shortest',
                '-movflags', '+faststart', str(out)], check=True)
print(out, round(total, 1), 's')
