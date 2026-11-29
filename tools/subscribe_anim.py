"""Анимация подписки для концовки: карточка профиля Артура + палец нажимает кнопку «Подписаться».
python3 tools/subscribe_anim.py --lang kk|ru --out anim.mov [--bg video.mp4 --start sec]   (ProRes 4444 с альфой)
Аватар: assets/arthur_avatar.png (круг). Без логотипов Instagram — только своя карточка.
"""
import argparse, math, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS, DUR = 1080, 1920, 30, 3.2
INTER = '/usr/share/fonts/opentype/inter/Inter-{}.otf'
TXT = {'kk': ('Жазылу', 'Жазылдыңыз', '246 мың жазылушы', 'БАСҚА ОҚИҒАЛАР - ПРОФИЛЬДЕ'),
       'ru': ('Подписаться', 'Вы подписаны', '246 тыс. подписчиков', 'ДРУГИЕ ИСТОРИИ - В ПРОФИЛЕ')}
DRUK = str(ROOT / 'fonts/DrukWideCyr-Bold.otf')
SCALE = 0.72

def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3
def font(w, s): return ImageFont.truetype(INTER.format(w), s)

def card(lang, pressed, press_scale):
    cw, ch = 860, 360
    im = Image.new('RGBA', (cw, ch), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, cw - 1, ch - 1), 44, fill=(255, 255, 255, 245))
    av = Image.open(ROOT / 'assets/arthur_avatar.png').convert('RGBA').resize((170, 170))
    ring = Image.new('RGBA', (186, 186), (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse((0, 0, 185, 185), outline=(255, 230, 0, 255), width=6)
    im.alpha_composite(ring, (32, 32)); im.alpha_composite(av, (40, 40))
    d.text((240, 52), 'Artur Askaruly', font=font('Bold', 46), fill=(20, 20, 20))
    nick = 'archibaaall'; f = font('SemiBold', 34)
    d.text((240, 112), nick, font=f, fill=(70, 70, 70))
    bx = 240 + f.getlength(nick) + 12; d.ellipse((bx, 118, bx + 34, 152), fill=(56, 151, 240))
    d.line((bx + 9, 136, bx + 15, 143, bx + 26, 127), fill='white', width=4)
    d.text((240, 160), TXT[lang][2], font=font('Regular', 30), fill=(90, 90, 90))
    label = TXT[lang][1] if pressed else TXT[lang][0]
    bw, bh = 780, 96; x0, y0 = (cw - bw) // 2, 236
    btn = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); bd = ImageDraw.Draw(btn)
    bd.rounded_rectangle((0, 0, bw - 1, bh - 1), 26, fill=(239, 239, 239) if pressed else (0, 149, 246))
    ft = font('Bold', 40); tw = ft.getlength(label + (' ✓' if pressed else ''))
    bd.text(((bw - tw) / 2, 24), label + (' ✓' if pressed else ''), font=ft, fill=(20, 20, 20) if pressed else 'white')
    if press_scale != 1.0:
        btn = btn.resize((int(bw * press_scale), int(bh * press_scale)), Image.LANCZOS)
    im.alpha_composite(btn, (x0 + (bw - btn.width) // 2, y0 + (bh - btn.height) // 2))
    return im

def cursor(scale=1.0):
    """Обычный курсор-стрелка: белый с чёрной обводкой."""
    pts = [(0, 0), (0, 100), (24, 78), (42, 118), (60, 110), (42, 72), (74, 72)]
    im = Image.new('RGBA', (90, 130), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(x + 4, y + 4) for x, y in pts], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255), width=6)
    if scale != 1.0: im = im.resize((int(90 * scale), int(130 * scale)), Image.LANCZOS)
    return im

def frame(t, lang):
    can = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    a = ease(t / 0.35)                                   # карточка выезжает снизу
    pressed = t >= 1.35
    ps = 1.0 - 0.06 * math.sin(math.pi * min(1, max(0, (t - 1.2) / 0.3))) if 1.2 <= t <= 1.5 else 1.0
    c = card(lang, pressed, ps)
    c = c.resize((int(c.width * SCALE), int(c.height * SCALE)), Image.LANCZOS)   # кнопка меньше
    cx, cy = (W - c.width) // 2, int((H - c.height) / 2 - 40 + (1 - a) * 200)  # по центру кадра
    sh = Image.new('RGBA', c.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((0, 0, c.width - 1, c.height - 1), int(44 * SCALE), fill=(0, 0, 0, 110))
    can.alpha_composite(sh.filter(ImageFilter.GaussianBlur(18)), (cx, cy + 14))
    c.putalpha(Image.eval(c.getchannel('A'), lambda v: int(v * a)))
    can.alpha_composite(c, (cx, cy))
    if t >= 0.3:                                         # подпись под кнопкой: Druk, одна строка
        b = ease((t - 0.3) / 0.35); txt = TXT[lang][3]
        size = 36; fd = ImageFont.truetype(DRUK, size)
        while fd.getlength(txt) > 820: size -= 2; fd = ImageFont.truetype(DRUK, size)
        tl = Image.new('RGBA', (W, 120), (0, 0, 0, 0)); td = ImageDraw.Draw(tl)
        tx0 = (W - fd.getlength(txt)) / 2
        td.text((tx0 + 3, 33), txt, font=fd, fill=(0, 0, 0, 150)); td.text((tx0, 30), txt, font=fd, fill=(255, 255, 255, 255))
        tl.putalpha(Image.eval(tl.getchannel('A'), lambda v: int(v * b)))
        can.alpha_composite(tl, (0, cy + c.height + 4))
    if 0.5 <= t <= 2.5:                                  # курсор подъезжает и нажимает
        m = ease((t - 0.5) / 0.65)
        tx, ty = cx + int(520 * SCALE), cy + int(290 * SCALE)
        fx, fy = int(W + 40 - (W + 40 - tx) * m), int(H - (H - ty) * m)
        f = cursor(0.88 if 1.2 <= t <= 1.45 else 1.0)
        if t > 2.1: f.putalpha(Image.eval(f.getchannel('A'), lambda v: int(v * max(0, 1 - (t - 2.1) / 0.4))))
        can.alpha_composite(f, (fx, fy))
        if 1.25 <= t <= 1.7:                             # круг-«тап»
            r = int(30 + 90 * (t - 1.25) / 0.45); al = int(160 * (1 - (t - 1.25) / 0.45))
            ImageDraw.Draw(can).ellipse((tx - r, ty - r, tx + r, ty + r), outline=(255, 255, 255, al), width=6)
    return can

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--lang', default='kk'); ap.add_argument('--out', required=True)
    ap.add_argument('--bg'); ap.add_argument('--start', type=float, default=0.0)
    a = ap.parse_args()
    tmp = Path(tempfile.mkdtemp())
    for i in range(int(DUR * FPS)):
        frame(i / FPS, a.lang).save(tmp / f'{i:04d}.png')
    if a.bg:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a.start), '-i', a.bg, '-framerate', str(FPS), '-i', str(tmp / '%04d.png'),
                        '-filter_complex', f'[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}[b];[b][1:v]overlay=0:0',
                        '-t', str(DUR), '-an', '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', a.out], check=True)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', str(tmp / '%04d.png'),
                        '-c:v', 'prores_ks', '-profile:v', '4444', '-pix_fmt', 'yuva444p10le', a.out], check=True)
    print(a.out)
