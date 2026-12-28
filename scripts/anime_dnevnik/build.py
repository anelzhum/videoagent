"""Сборка «Дневника» из удачных кадров (бесплатно). python3 scripts/anime_dnevnik/build.py <папка кадров> out.mp4 [папка HD-кадров]
Порядок: дневник -> окно -> автобус -> матч -> Генуя -> белые экраны с выводом."""
import json, os, subprocess, sys, wave
import numpy as np
from multiprocessing import Pool
from PIL import Image, ImageDraw, ImageFilter, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, ROOT + '/tools')
import anime_finish as F
S, OUT = sys.argv[1], sys.argv[2]; HD = sys.argv[3] if len(sys.argv) > 3 else None
D, SR, W, H = ROOT + '/work/dnevnik/', 48000, 1080, 1920
TMP = S + '/build'; os.makedirs(TMP, exist_ok=True)


def seq(n, a, b, k=1.0):  # кадры a..b, растянуть в k раз
    return [(n, a + int(i / k)) for i in range(round((b - a + 1) * k))]


wr1, page, wr2 = seq('A_1', 137, 176, 1.25), [('page', i) for i in range(58)], seq('A_1', 177, 213, 1.35)
win = seq('A_1', 214, 260) + seq('A_1', 261, 284)
bus = seq('A2_3', 6, 18) + seq('A2_3', 19, 80, 1.4) + seq('A2_3', 81, 96, 2.2)  # медленнее: владелица не успевала прочитать
match = seq('B_1', 0, 200) + [('B_1', 211)] * 10 + seq('B_1', 211, 288) + [('B_1', 288)] * 14
# предложение - из первой генерации C_1, начинается с его лица и вопроса (решение владелицы: её финал лучше), брюки дорисованы в fix_frames.py
g1, g2, g3 = seq('C_1', 97, 173), seq('C_1', 174, 200, 1.7) + seq('C_1', 201, 235, 1.15), seq('C_1', 236, 288, 1.15)
T, at = [], {}
for k, v in (('d1', [('card0', i) for i in range(48)]), ('wr1', wr1), ('page', page), ('wr2', wr2), ('win', win), ('bus', bus), ('d2', [('card1', i) for i in range(48)]), ('match', match), ('d3', [('card2', i) for i in range(48)]), ('g1', g1), ('g2', g2), ('g3', g3)):
    at[k] = len(T) / 24; T += v
MAIN = len(T) / 24; END = 16.8; DUR = MAIN + END

# голос и звуки: файл, с, до, куда
g = at['g1']
V = [('A_1', 4.45, 6.15, at['wr1'] + .35), ('A_1', 0, 3.15, at['page'] - .15), ('A_1', 6.3, 8.85, at['wr2'] + .45), ('A_1', 8.9, 12.0, at['win'] + .85),
     ('A2_3', 1.6, 4.0, at['bus'] + 1.4), ('B_1', 0, 12.03, at['match']), ('C_1', 4.75, 7.6, g + 4.75 - 97 / 24), ('C_1', 8.35, 9.7, at['g2'] + 2.15),
     ('end', .05, 4.75, MAIN + .9)]
Z = [('zvuki_A_1', 4.5, 8.5, at['wr1'] + .3, 0), ('zvuki_B_1', .1, 1.95, at['match'] + .1, 0), ('zvuki_B_1', 4.45, 11.2, at['match'] + 4.45, -3)]  # звуки без музыки модели: где она была, кусок не берём
v = {k: V[i][3] for i, k in enumerate(('dear', 'bench', 'can', 'some', 'bus', 'match', 'ask', 'yes'))}
# аниме-звуки (music/sfx, библиотека vidIQ): файл, откуда, сколько, когда, дБ. Смена даты всегда звучит одинаково: тарелка наоборот -> белый экран -> колокольчик
X = [('chime2', 0, 1.85, .15, -7)] + [y for k in ('d2', 'd3') for y in (('rev', 0, 1.93, at[k] - 1.75, -9), ('chime2', 0, 1.85, at[k] + .15, -7))] + [
    ('page1', 0, 1.6, at['wr1'] + .05, -7), ('page2', 0, 2.4, at['page'] - .1, -7), ('rain', 0, at['d2'] - at['bus'] + .3, at['bus'] - .2, -17), ('cheer', 0, 1.97, at['match'] + 6.1, -13),
    ('heart', 0, 1.95, at['g2'] + .05, -13), ('twinkle', 0, .92, v['yes'] + .95, -6), ('chimes', 0, 3.7, MAIN - 1.5, -8), ('page2', 0, 2.4, MAIN + 6.4, -7), ('twinkle', 0, .92, MAIN + 13.2, -6)]
SUBS = [(v['dear'] + .05, v['bench'], 'Dear diary...', 'Қымбатты күнделік...'),
        (v['bench'] + .05, v['bench'] + 3.0, 'He was on the bench again today', 'Ол бүгін де ойынға / шықпады'),
        (v['can'] + .05, v['some'], 'But I know Sherkhan can do it', 'Бірақ Шерханның қолынан / келетініне сенемін'),
        (v['some'] + .05, v['some'] + 3.0, 'One day I’ll see him in that stadium', 'Бір күні мен оны дәл сол / стадионда көремін'),
        (at['bus'] + 1.5, at['d2'] - .2, 'Will I stay a substitute forever?', 'Осылай қосалқы болып / қала берем бе?'),
        (at['match'] + .1, at['match'] + 2.6, 'Sherkhan! You’re on!', 'Шерхан! Сенің кезегің!'),
        (at['match'] + 8.5, at['match'] + 10.1, 'I always knew...', 'Мен әрқашан білдім...'),
        (at['match'] + 10.2, at['d3'] - .2, 'that you could do it!', 'қолыңнан келетінін!'),
        (v['ask'] + .05, v['ask'] + 2.75, 'Will you marry me?', 'Маған тұрмысқа / шығасың ба?'),
        (v['yes'] + .2, v['yes'] + 1.4, 'Yes!', 'Иә!')]
CARDS = [('2024 жыл, Алматы', '2024, Almaty'), ('2025 жыл, Алматы', '2025, Almaty'), ('2026 жыл, Генуя', '2026, Genoa')]  # белые экраны с датой по 2 с (просьба владелицы 2026-12-28)


def card(k, i):
    im = Image.new('L', (W, H), 255); d = ImageDraw.Draw(im); y = 880
    for x, s, c in zip(CARDS[k], (62, 38), (20, 150)):
        d.text((W / 2, y), x, font=ImageFont.truetype(ROOT + '/fonts/EBGaramond-Subs.ttf', s), fill=c, anchor='ma'); y += s * 1.45
    return 255 - (255 - np.asarray(im, np.float32)[..., None].repeat(3, 2)) * min(1, (i + (30 if k == 0 else 1)) / 8, (48 - i) / 6)


def page_img():
    P = 1500; im = Image.new('RGB', (P, 2300), (58, 36, 24)); d = ImageDraw.Draw(im); rng = np.random.default_rng(2)
    for y in range(0, 2300, 190):
        d.line([(0, y), (P, y + 14)], fill=(38, 23, 15), width=7)
    d.rounded_rectangle((150, 330, 1420, 2060), 26, fill=(74, 44, 28), outline=(30, 17, 12), width=8)
    for k in range(5):
        d.rounded_rectangle((196 - k * 3, 370 + k * 3, 1372 + k * 6, 2010 + k * 5), 14, fill=(236 - k * 9, 220 - k * 10, 188 - k * 12), outline=(110, 84, 62), width=3)
    d.rounded_rectangle((196, 370, 1372, 2010), 14, fill=(242, 228, 198), outline=(96, 70, 52), width=5)
    y0, lh = 500, 104
    for y in range(y0, 1980, lh):
        d.line([(230, y), (1340, y)], fill=(196, 182, 166), width=3)
    # настоящая запись Самиры по-казахски, неярко, чтобы взгляд не уходил с субтитров (владелица, 2026-12-28); она же возвращается в концовке
    f = ImageFont.truetype(ROOT + '/fonts/Ouvality-Regular.ttf', 84)
    for n, t in enumerate(['12. Шераның орталық', 'стадионда қақпада', 'ойнағанын көру']):
        d.text((300 + rng.integers(-6, 7), y0 + (n + 3) * lh - 6), t, font=f, fill=(142, 124, 116), anchor='ls')
    im = im.rotate(5, resample=Image.BICUBIC, center=(780, 1150)); a = np.asarray(im.crop((200, 230, 1280, 2150)), np.float32)
    y, x = np.mgrid[0:H, 0:W]; l = np.exp(-(((x - 900) / 900) ** 2 + ((y - 500) / 1300) ** 2))[..., None]
    return a * (np.array([.40, .36, .42]) + l * np.array([.66, .56, .32]))


PAGE = None


def page_frame(i):
    global PAGE
    if PAGE is None:
        PAGE = page_img().astype(np.float32)
    f, m = PAGE.copy(), Image.new('L', (W, H)); d = ImageDraw.Draw(m); rng = np.random.default_rng(7); j = i // 2 * 2
    for _ in range(26):  # тени капель с окна ползут по странице
        x, y, s, sp = rng.integers(0, W), rng.integers(-200, H), rng.integers(7, 18), rng.uniform(1, 7)
        y = y + sp * j; d.ellipse((x - s, y - s * 1.3, x + s, y + s * 1.3), fill=110); d.line([(x, y - 160), (x, y)], fill=60, width=int(s * .6))
    return f * (1 - np.asarray(m.filter(ImageFilter.GaussianBlur(5)), np.float32)[..., None] / 255 * .30)


def load(p):
    return np.asarray(Image.open(p).convert('RGB').resize((W, 1922), Image.LANCZOS), np.float32)[1:1921]


def over(f, p, k):
    q = np.asarray(Image.open(p), np.float32); a = q[..., 3:] / 255 * k; return f * (1 - a) + q[..., :3] * a


def frame(i):
    n, j = T[i]; t = i / 24
    f = card(int(n[4:]), j) if n[:4] == 'card' else page_frame(j) if n == 'page' else load(f'{HD}/{n}/{j:04d}.jpg' if HD else f'{S}/fix/{n}/{j:04d}.png')
    for k, (a, b, *_) in enumerate(SUBS):
        if a <= t < b: f = over(f, f'{TMP}/s{k}.png', 1)
    r = min([round(at[k] * 24) - i for k in ('d2', 'd3') if at[k] * 24 > i] + [len(T) - i])  # сцена мягко уходит в белый экран
    if r <= 8 and n[:4] != 'card': f = f + (255 - f) * (1 - (r - 1) / 8)
    return np.clip(f, 0, 255).astype(np.uint8).tobytes()


def pcm(p, *a):
    return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', *a, '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def audio(music, ss, dst):
    n = int(DUR * SR); o = np.zeros((n, 2), np.float32); sfx = o.copy(); src = {}
    for f, a, b, t in V:
        if f not in src:
            src[f] = pcm(ROOT + '/scripts/anime_dnevnik/end_voice.mp3' if f == 'end' else ROOT + f'/scripts/anime_dnevnik/golos_{f}.mp3')
        x = src[f][int(a * SR):int(b * SR)].copy()
        if f == 'end':  # голос из CapCut - на уровень голоса Самиры в дневнике
            lv = lambda q: np.percentile(np.sqrt((q[:len(q) // 2400 * 2400].reshape(-1, 4800) ** 2).mean(1)), 85); x *= lv(src['A_1'][int(9 * SR):int(12 * SR)]) / lv(x)
        x *= {'A2_3': 2.1}.get(f, 1)  # голос Шерхана в автобусе был тише остальных
        k = int(.05 * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; x[-k * 2:] *= np.linspace(1, 0, k * 2)[:, None]
        i = int(t * SR); o[i:i + len(x)] += x[:n - i]
    for f, a, b, t, g in Z:
        x = pcm(ROOT + f'/scripts/anime_dnevnik/{f}.mp3')[int(a * SR):int(b * SR)].copy(); k = int(.12 * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; x[-k:] *= np.linspace(1, 0, k)[:, None]
        i = int(t * SR); sfx[i:i + len(x)] += x[:n - i] * 10 ** (g / 20)
    for f, a, l, t, g in X:
        x = pcm(ROOT + f'/music/sfx/{f}.mp3')[int(a * SR):int((a + l) * SR)].copy(); k = int(.15 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]
        i = int(t * SR); sfx[i:i + len(x)] += x[:n - i] * 10 ** (g / 20)
    # музыка: ровная громкость с первой секунды, всегда одинаковая
    y = pcm(music); m = np.zeros((n, 2), np.float32); c = int(.5 * SR)  # одна мелодия, три настроения: дневник / матч / предложение; переход на белых экранах с датой
    ends = [at['d2'] + .4, at['d3'] + .4, DUR]
    for j, s in enumerate(ss):
        i0 = int(ends[j - 1] * SR) - c if j else 0; l = int(ends[j] * SR) - i0; z = y[int(s * SR):int(s * SR) + l].copy()
        if j: z[:c] *= np.sin(np.linspace(0, np.pi / 2, c))[:, None]
        if j < len(ss) - 1: z[-c:] *= np.cos(np.linspace(0, np.pi / 2, c))[:, None]
        m[i0:i0 + len(z)] += z
    B = 2400; q = n // B + 1; blk = lambda x: np.sqrt(np.pad(x ** 2, ((0, q * B - n), (0, 0))).reshape(q, -1).mean(1) + 1e-9)
    gs = lambda x, s: np.convolve(np.pad(x, 200, 'edge'), (w := np.exp(-.5 * (np.arange(-120, 121) / s) ** 2)) / w.sum(), 'same')[200:-200]
    for _ in range(2):  # два прохода: редкие тихие ноты подтянуть к общей громкости
        m *= (10 ** (np.clip(np.interp(np.arange(n) / SR, np.arange(q) * B / SR + .025, -23.5 - 20 * np.log10(np.sqrt(gs(blk(m) ** 2, 26)))), -20, 22) / 20))[:, None].astype(np.float32)
    lev = 20 * np.log10(np.sqrt(gs(blk(m) ** 2, 40))); tb = np.arange(q) * B / SR + .025  # всегда одна громкость (правило владелицы): под голосом не приглушать, рост трека выровнять
    db = np.interp(np.arange(n) / SR, tb, -23.5 - lev) + np.interp(np.arange(n) / SR, [0, .05, DUR - 1.5, DUR - .05], [-20, 0, 0, -60])
    print('музыка, дБ по секундам:', (20 * np.log10(blk(m * (10 ** (db / 20))[:, None])))[10::40].round().astype(int).tolist())
    o += sfx + m * (10 ** (db / 20))[:, None].astype(np.float32); o = np.tanh(o)
    with wave.open(TMP + '/a.wav', 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((o * 32767).astype(np.int16).tobytes())
    j = subprocess.run(['ffmpeg', '-i', TMP + '/a.wav', '-af', 'loudnorm=I=-14:TP=-1.2:LRA=20:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; j = json.loads(j[j.rindex('{'):])
    return f"volume={-14 - float(j['input_i']):.2f}dB,alimiter=limit=0.76:level=false:attack=2:release=60"  # простое усиление: loudnorm сам качает громкость


if __name__ == '__main__':
    print({k: round(x, 2) for k, x in at.items()}, 'основная', round(MAIN, 2), 'всего', round(DUR, 2))
    for k, (a, b, e, z) in enumerate(SUBS):
        F.BOTTOM = 1440 if e == 'Yes!' else 1440  # на крупном лице - под губами, а не на них
        F.sub_png(e, z, f'{TMP}/s{k}.png')
    ln = audio(ROOT + '/music/' + os.environ.get('TRACK', 'anime/dnevnik') + '.mp3', [float(x) for x in os.environ.get('SS', '0,32.27,55.2').split(',')], TMP + '/a.wav')
    enc = ['-c:v', 'libx264', '-crf', '16', '-preset', 'veryfast', '-pix_fmt', 'yuv420p']
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', '24', '-i', '-', *enc, TMP + '/v1.mp4'], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(frame, range(len(T)), 6): p.stdin.write(b)
    p.stdin.close(); p.wait()
    txt = []  # концовка: сдвинуть времена на начало белых экранов
    for r in open(ROOT + '/scripts/anime_dnevnik/end_en_kk.txt', encoding='utf-8').read().splitlines():
        if r.startswith('---') and r.split()[1] != '99': q = r.split(); r = f'--- {float(q[1]) + MAIN + .3:.2f} {q[2]}'
        elif r.startswith('img '): q = r[4:].split('|', 1); z = [float(x) + MAIN + .3 for x in q[0].split()]; r = f'img {z[0]:.2f} {z[1]:.2f}|{q[1].replace("@", ROOT + "/work/dnevnik/")}'
        elif '|' in r and not r.startswith('#'): q = r.split('|', 1); z = q[0].split(); r = f'{float(z[0]) + MAIN + .3:.2f} {" ".join(z[1:])}|{q[1]}'
        txt.append(r)
    open(TMP + '/end.txt', 'w', encoding='utf-8').write('\n'.join(txt)); Image.new('RGB', (W, H), (255, 255, 255)).save(TMP + '/w.png')
    F.end_video(TMP + '/end.txt', TMP + '/w.png', MAIN, DUR, TMP + '/v2.mp4')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', TMP + '/v1.mp4', '-i', TMP + '/v2.mp4', '-i', TMP + '/a.wav', '-filter_complex', '[0:v][1:v]concat=n=2:v=1:a=0[v]', '-map', '[v]', '-map', '2:a',
                    *enc, '-af', ln, '-ar', '48000', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', OUT], check=True)
