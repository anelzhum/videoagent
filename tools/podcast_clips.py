#!/usr/bin/env python3
"""Нарезки 9:16 из подкаста (стиль ArchiBall): лица спикеров + наложения + заголовок + субтитры + логотип.

python3 tools/podcast_clips.py analyze <video> <a> <b> <out.json>   - склейки, лица (YuNet), белые плашки
python3 tools/podcast_clips.py render <clip.json> <out.mp4>
python3 tools/podcast_clips.py music <in.mp4> <трек> <out.mp4> [дБ к голосу, -15] [с какой секунды трека]

clip.json:
  video, shots (файл analyze), logo (PNG 9:16 с прозрачностью), emoji (PNG), yunet не нужен
  title: ["БЕЛАЯ СТРОКА", "ЖЁЛТАЯ СТРОКА"]
  parts: [[a, b], ...]          куски исходника, склеиваются подряд (вырезает паузы)
  cam:   [[a, b, "L|C|R"], ...] кто говорит (для общего плана; на крупных планах берётся лицо в кадре)
  split: [[a, b, "C", "R"], ...] деление экрана (только общий план): кто сверху, кто снизу
  words: [[a, b, "слово"], ...] субтитры, время исходника
  overlays: [{"at": [a, b], "src": "x.jpg|x.mp4", "fx": .5, "fy": .4, "ss": 0, "mode": "fill|fit"}]
"""
import json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 25
SW, SH = 3840, 2160


def analyze(video, a, b, out, yunet='a/yunet.onnx'):
    w, h = 960, 540
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', str(a), '-i', video, '-t', str(b - a), '-an', '-vf',
                          f'scale={w}:{h}:flags=fast_bilinear', '-pix_fmt', 'bgr24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    det = cv2.FaceDetectorYN.create(yunet, '', (w, h), 0.6)
    prev, shots, n = None, [], 0
    while True:
        r = p.stdout.read(w * h * 3)
        if len(r) < w * h * 3:
            break
        f = np.frombuffer(r, np.uint8).reshape(h, w, 3)
        s = cv2.resize(f, (48, 27), interpolation=cv2.INTER_AREA).astype(np.int16)
        if prev is None or np.abs(s - prev).mean() > 14:
            shots.append(dict(f0=n, faces=[], white=[]))
        prev = s
        if n % 5 == 0:
            _, fc = det.detect(f)
            L = [] if fc is None else [[round(float(v) * 4) for v in x[:4]] for x in fc]
            shots[-1]['faces'].append([n, L])
            shots[-1]['white'].append([n, round(float((f[h // 2:].min(2) > 235).mean()), 3)])
        n += 1
    for i, s in enumerate(shots):
        s['f1'] = shots[i + 1]['f0'] if i + 1 < len(shots) else n
        s['t0'], s['t1'] = round(a + s['f0'] / 25, 2), round(a + s['f1'] / 25, 2)
        ws = [max(x[2] for x in L if x[1] < 1500) for _, L in s['faces'] if any(x[1] < 1500 for x in L)]  # мелкое фото на плашке не считать
        s['wide'] = bool((np.median(ws) if ws else 0) < 260)
        s['plate'] = max([v for _, v in s['white']] or [0]) > .03
    json.dump(shots, open(out, 'w'))
    for s in shots:
        m = s['faces'][len(s['faces']) // 2][1] if s['faces'] else []
        print(s['t0'], s['t1'], 'WIDE' if s['wide'] else 'close', sorted(m), 'PLATE' if s['plate'] else '')


# ---------- текст ----------
def font(name, size):
    return ImageFont.truetype(f'{ROOT}/fonts/{name}', size)


def text_layer(lines, y, shadow=5):
    """lines: [(текст, шрифт, цвет, шаг вниз)] по центру; -> RGBA 1080x1920"""
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d, ds = ImageDraw.Draw(im), ImageDraw.Draw(sh)
    for t, f, c, dy in lines:
        d.text((W / 2, y), t, font=f, fill=c, anchor='ms')
        ds.text((W / 2 + 3, y + shadow), t, font=f, fill=(0, 0, 0, 215), anchor='ms', stroke_width=2, stroke_fill=(0, 0, 0, 160))
        y += dy
    out = sh.filter(ImageFilter.GaussianBlur(3)); out.alpha_composite(im)
    return out


def fit(t, name, width, mx):
    s = mx
    while font(name, s).getlength(t) > width:
        s -= 1
    return font(name, s)


class Layer:
    """RGBA-картинка, наложение только в её bbox"""
    def __init__(self, im):
        x0, y0, x1, y1 = im.getbbox(); a = np.asarray(im)[y0:y1, x0:x1].astype(np.float32)
        self.box = (x0, y0, x1, y1); self.al = a[..., 3:] / 255; self.c = a[..., 2::-1] * self.al

    def put(self, f):
        x0, y0, x1, y1 = self.box; r = f[y0:y1, x0:x1]
        f[y0:y1, x0:x1] = (r * (1 - self.al) + self.c).astype(np.uint8)


SPLIT_H, SPLIT_FACE = 736, (.58, .21)  # высота окна спикера в исходнике; центр лица в верхней и нижней половине (нижнее лицо - выше субтитра и логотипа)


def split_boxes(shot, pair):
    """окна (x, y, w, h) в исходнике для верхней и нижней половины"""
    w, B = SPLIT_H * 9 // 8, []
    for who, fc in zip(pair, SPLIT_FACE):
        p = window(shot, who); cx, cy = np.median([q[1] for q in p]), np.median([q[2] for q in p])
        B.append((int(min(max(cx - w / 2, 0), SW - w)) // 2 * 2, int(max(cy - SPLIT_H * fc, 0)) // 2 * 2, w, SPLIT_H))
    return B


def warp(img, cx, cy, h):
    """вырезать окно 9:16 высотой h с центром cx,cy"""
    k = H / h; M = np.float32([[k, 0, W / 2 - cx * k], [0, k, H / 2 - cy * k]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_AREA if k < .8 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


# ---------- план кадров ----------
def build_segments(spec, shots):
    segs = []  # [src0, src1, shot, who]
    for a, b in spec['parts']:
        cuts = {a, b}
        for s in shots:
            cuts |= {s['t0'], s['t1']}
        for c in spec.get('cam', []):
            for v in c[:2]:
                s = next((s for s in shots if s['t0'] <= v < s['t1']), None)
                if s and s['wide']:
                    cuts.add(v)
        for c in spec.get('split', []):
            cuts |= set(c[:2])
        cuts = sorted(round(c * FPS) / FPS for c in cuts if a <= c <= b)
        cuts = sorted(set(cuts))
        for x, y in zip(cuts, cuts[1:]):
            m = (x + y) / 2
            s = next(s for s in shots if s['t0'] <= m < s['t1'])
            who = next((c[2] for c in spec.get('cam', []) if c[0] <= m < c[1]), None)
            if s['wide'] and who is None:
                who = segs[-1][3][0] if segs and segs[-1][3] else 'C'
            sp = next((c[2] + c[3] for c in spec.get('split', []) if c[0] <= m < c[1]), None)
            if sp and not s['wide']:
                sys.exit(f'split {x}-{y}: крупный план, второго спикера в кадре нет')
            segs.append([x, y, s, sp or (who if s['wide'] else None)])
    out = []
    for s in segs:  # не дробить один и тот же план и убрать огрызки
        if out and out[-1][2] is s[2] and out[-1][3] == s[3] and abs(out[-1][1] - s[0]) < .001:
            out[-1][1] = s[1]
        else:
            out.append(s)
    return out


ZONES = {'L': (0, 1400), 'C': (1400, 2600), 'R': (2600, 3840)}


def window(shot, who):
    """окно кадрирования: список (кадр, cx, cy), h"""
    pts = []
    for n, L in shot['faces']:
        L = [x for x in L if x[2] > 60 and x[1] < 1500]
        if shot['wide']:
            L = [x for x in L if ZONES[who][0] <= x[0] + x[2] / 2 < ZONES[who][1]]
        if L:
            x = max(L, key=lambda x: x[2] * x[3]); pts.append((n, x[0] + x[2] / 2, x[1] + x[3] / 2))
    if not pts:
        cx = {'L': 940, 'C': 1880, 'R': 3230, None: SW / 2}[who]; pts = [(0, cx, 860)]
    return pts


def statics(spec):
    # статичные слои
    t1, t2 = spec['title']
    f1 = fit(t1, 'DrukWideCyr-Bold.otf', 900, 60); f2 = fit(t2, 'DrukWideCyr-Bold.otf', 900, 60)
    y1 = 212
    title = text_layer([(t1, f1, 'white', int(f2.size * .82) + 14), (t2, f2, '#FFD60A', 0)], y1)
    w2 = max(f1.getlength(t1), f2.getlength(t2))
    if spec.get('emoji'):
        e = Image.open(spec['emoji']).convert('RGBA').resize((124, 124), Image.LANCZOS)
        ex = int(min(W / 2 + f1.getlength(t1) / 2 - 80, 900)); base = Image.new('RGBA', (W, H)); base.alpha_composite(e, (ex, int(y1 - f1.size * .72) - 112))
        base.alpha_composite(title); title = base
    title = Layer(title)
    logo = Layer(Image.open(spec['logo']).convert('RGBA').resize((W, H), Image.LANCZOS))
    return title, logo


def render(specf, out):
    spec = json.load(open(specf)); sh = spec['shots']; shots = [x for f in ([sh] if isinstance(sh, str) else sh) for x in json.load(open(f))]; [x.setdefault('plate', False) for x in shots]; video = spec['video']
    segs = build_segments(spec, shots)
    title, logo = statics(spec)
    # время исходника -> время ролика
    def o(t):
        acc = 0
        for a, b in spec['parts']:
            if t < a: return acc
            if t <= b: return acc + t - a
            acc += b - a
        return acc
    total = sum(round((s[1] - s[0]) * FPS) for s in segs)
    subs = []
    for a, b, w in spec['words']:
        x, y = o(a), o(b)
        w = w.strip('.,«»:;')
        if y - x > .02 and w not in ('-', ''): subs.append([x, y, w, next((i for i, q in enumerate(spec['parts']) if q[0] - .01 <= a < q[1]), 0)])
    subs.sort()
    grp = []
    for s in subs:  # очень короткие слова склеиваем со следующим
        if grp and (grp[-1][1] - grp[-1][0] < .16 or len(grp[-1][2]) <= 2 or (s[1] - s[0] < .12)) and len(grp[-1][2] + s[2]) <= 15 and s[3] == grp[-1][3] and s[0] - grp[-1][1] < .25 and ' ' not in grp[-1][2]:
            grp[-1][1] = s[1]; grp[-1][2] += ' ' + s[2]
        else:
            grp.append(list(s))
    for i, g in enumerate(grp):  # без мигания в мелких паузах
        nx = grp[i + 1][0] if i + 1 < len(grp) else total / FPS
        if nx - g[1] < .5: g[1] = nx
    sublayers = {}
    ov = []
    for v in spec.get('overlays', []):
        x, y = o(v['at'][0]), o(v['at'][1]); d = dict(v, a=round(x * FPS), b=round(y * FPS))
        if v['src'].lower().endswith(('.mp4', '.mov', '.webm')):
            r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(v.get('ss', 0)), '-i', v['src'], '-t', str((d['b'] - d['a']) / FPS + .2), '-an', '-r', str(FPS),
                                '-vf', "scale=-2:'max(1920,ih)':flags=lanczos" + (',' + v['vf'] if v.get('vf') else ''), '-f', 'image2pipe', '-c:v', 'mjpeg', '-q:v', '2', '-'], capture_output=True).stdout
            fr, p0 = [], 0
            while True:
                q = r.find(b'\xff\xd8', p0)
                if q < 0: break
                e = r.find(b'\xff\xd9', q); fr.append(r[q:e + 2]); p0 = e + 2
            d['frames'] = fr
        else:
            im = Image.open(v['src']).convert('RGB')
            if im.height < 1920 * 1.3:
                k = 1920 * 1.3 / im.height; im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
            if v.get('pad'):  # голова у верхнего края: нарастить верх фоном этого же фото (доля высоты, x чистого фона)
                a_ = np.asarray(im).astype(np.float32); ph = int(im.height * v['pad'][0]); fe = int(im.height * .03); cw = im.height * 9 // 16
                x0 = int(min(max(im.width * v['pad'][1] - cw / 2, 0), im.width - cw)); X0 = int(min(max(im.width * v.get('fx', .5) - cw / 2, 0), im.width - cw))
                a_ = a_[:, X0:X0 + cw]; bg = np.asarray(im).astype(np.float32)[:ph + fe, x0:x0 + cw][::-1]
                m_ = np.linspace(0, 1, fe)[:, None, None]; bg[-fe:] = bg[-fe:] * (1 - m_) + a_[:fe] * m_
                im = Image.fromarray(np.vstack([bg, a_[fe:]]).astype(np.uint8)); d['fx'] = .5
            d['img'] = np.asarray(im)[:, :, ::-1].copy()
        ov.append(d)

    # края вставок - ровно на склейки: иначе между ними мелькает обрывок плана в несколько кадров
    n, edges = 0, [0]
    for x, y, *_ in segs:
        n += round((y - x) * FPS); edges.append(n)
    for q in ov:
        for key in ('a', 'b'):
            e = min(edges, key=lambda e: abs(e - q[key]))
            if abs(e - q[key]) <= 8: q[key] = e
    for q, w_ in zip(ov, ov[1:]):
        if abs(w_['a'] - q['b']) <= 8: q['b'] = w_['a']

    # лёгкое затемнение под заголовком, субтитрами и логотипом - чтобы белый текст читался на светлых вставках
    yy = np.arange(H, dtype=np.float32); shade = 1 - .42 * np.exp(-((yy - 235) / 130) ** 2) - .45 * np.exp(-((yy - 1370) / 120) ** 2); shade = shade[:, None, None].astype(np.float32)

    def ovframe(d, n):
        L = max(1, d['b'] - d['a']); u = (n - d['a']) / L
        if 'frames' in d:
            f = cv2.imdecode(np.frombuffer(d['frames'][min(n - d['a'], len(d['frames']) - 1)], np.uint8), 1); z = 1
        else:
            f = d['img']; z = 1.0 - .07 * u if d.get('z', 1) > 0 else .93 + .07 * u
        h, w = f.shape[:2]
        if d.get('mode') == 'fit':
            bg = warp(f, w / 2, h / 2, min(h, w * 16 / 9)); bg = cv2.resize(cv2.GaussianBlur(cv2.resize(bg, (270, 480)), (0, 0), 14), (W, H)); bg = (bg * .6).astype(np.uint8)
            k = W / w * (1.0 + .05 * u) * d.get('k', 1); M = np.float32([[k, 0, W / 2 - w * d.get('fx', .5) * k], [0, k, 880 - h / 2 * k]])
            cv2.warpAffine(f, M, (W, H), dst=bg, flags=cv2.INTER_AREA if k < .8 else cv2.INTER_CUBIC, borderMode=cv2.BORDER_TRANSPARENT); return bg
        wh = min(h, w * 16 / 9) * z * d.get('k', 1); ww = wh * 9 / 16
        cx = min(max(w * d.get('fx', .5) + (.02 * w * (u - .5) if 'img' in d else 0), ww / 2), w - ww / 2); cy = min(max(h * d.get('fy', .5), wh / 2), h - wh / 2)
        return warp(f, cx, cy, wh)

    # звук
    fl = ''.join(f"[0:a]atrim={a - spec['parts'][0][0] + 1}:{b - spec['parts'][0][0] + 1},asetpts=PTS-STARTPTS,afade=t=in:d=0.02,afade=t=out:st={b - a - .03}:d=0.03[a{i}];" for i, (a, b) in enumerate(spec['parts']))
    fl += ''.join(f'[a{i}]' for i in range(len(spec['parts']))) + f"concat=n={len(spec['parts'])}:v=0:a=1,highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120[x]"
    span = spec['parts'][-1][1] - spec['parts'][0][0] + 3; wav = out + '.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(spec['parts'][0][0] - 1), '-t', str(span), '-i', video, '-vn', '-filter_complex', fl, '-map', '[x]', '-ar', '48000', wav], check=True)
    m = subprocess.run(['ffmpeg', '-i', wav, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex('{'):m.rindex('}') + 1]); g = -14 - float(j['input_i'])
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a',
                            '-af', f'volume={g:.2f}dB,alimiter=limit=0.84:level=false:attack=3:release=60', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                            '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    n = 0; info = []
    for x, y, s, who in segs:
        N = round((y - x) * FPS); i_ = len(info); hold = 0
        if N < 10 and i_ + 1 < len(segs) and abs(segs[i_ + 1][0] - y) < .001:  # огрызок плана: держим первый кадр следующего
            hold, x, s, who = N, *(segs[i_ + 1][k] for k in (0, 2, 3)); N = 1
        info.append([round(n / FPS, 2), who or 'close', round(x, 2), s['plate']])
        allov = all(any(d['a'] <= k < d['b'] for d in ov) for k in range(n, n + max(N, hold)))
        pr = None
        two = who and len(who) == 2
        if two and not allov:
            t0f = 0; bx = split_boxes(s, who); rw, rh = bx[0][2], SPLIT_H * 2
            pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{x - .001:.3f}', '-i', video, '-frames:v', str(N), '-an', '-filter_complex',
                                   '[0:v]split[p][q];' + ''.join(f'[{i}]crop={b[2]}:{b[3]}:{b[0]}:{b[1]}[{i}1];' for i, b in zip('pq', bx)) + '[p1][q1]vstack,format=bgr24',
                                   '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
        elif not allov:
            pts = window(s, who); t0f = s['f0'] + (x - s['t0']) * FPS
            loc = [p for p in pts if t0f - 10 <= p[0] <= t0f + N + 10] or pts
            cxm, cym = np.median([p[1] for p in loc]), np.median([p[2] for p in loc])
            wd = s['wide']
            h = spec.get('wide_h', 1180) if wd else (1430 if s['plate'] and not spec.get('plate_y') else 2160)
            ks = np.array([p[0] for p in loc]); xs = np.array([p[1] for p in loc]); track = xs.max() - xs.min() > (110 if wd else 260)
            if track:
                xs = np.convolve(np.pad(xs, 7, 'edge'), np.hanning(17)[1:-1] / np.hanning(17)[1:-1].sum(), 'valid')
            x0, x1 = (xs.min(), xs.max()) if track else (cxm, cxm); hw = h * 9 / 32
            rx0 = int(max(0, min(x0 - hw - 8, SW - 2 * hw - 8))) // 2 * 2; rx1 = int(min(SW, max(x1 + hw + 8, 2 * hw + 8))) // 2 * 2
            cy = min(max(cym + h * (.11 if wd else .13), h / 2), SH - h / 2)
            if s['plate'] and not wd and not spec.get('plate_y'): cy = max(min(cy, spec.get('plate_top', 1570) - h / 2), h / 2)
            if s['plate'] and wd: cy = max(min(cy, spec.get('plate_top', 1570) - h / 2 - 6), h / 2)
            ry0 = int(max(0, cy - h / 2 - 4)) // 2 * 2; ry1 = int(min(SH, cy + h / 2 + 4)) // 2 * 2
            rw, rh = rx1 - rx0, ry1 - ry0
            pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{x - .001 if x > .01 else 0:.3f}', '-i', video, '-frames:v', str(N), '-an', '-vf', f'crop={rw}:{rh}:{rx0}:{ry0},format=bgr24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
        f = None
        for k in range(hold or N):
            if pr and k < N:
                r = pr.stdout.read(rw * rh * 3)
                if len(r) == rw * rh * 3: f = np.frombuffer(r, np.uint8).reshape(rh, rw, 3)
                if not two and s['plate'] and spec.get('plate_y') and not wd and k >= 0:
                    p0, p1 = spec['plate_y'][0] - ry0, spec['plate_y'][1] - ry0; f = f.copy()
                    u = np.linspace(0, 1, p1 - p0)[:, None, None]; A = cv2.GaussianBlur(f[p0 - 40:p0], (0, 0), 18)[-1].astype(np.float32); B = cv2.GaussianBlur(f[p1:p1 + 40], (0, 0), 18)[0].astype(np.float32)
                    f[p0:p1] = (A[None] * (1 - u) + B[None] * u).astype(np.uint8)
            d = next((d for d in ov if d['a'] <= n < d['b']), None)
            if d: fr = (ovframe(d, n) * shade).astype(np.uint8)
            elif two:
                fr = (cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC) * shade).astype(np.uint8); fr[H // 2 - 3:H // 2 + 3] = 255
            else:
                cx = np.interp(t0f + k, ks, xs) if track else cxm
                cx = min(max(cx, hw), SW - hw); fr = warp(f, cx - rx0, cy - ry0, h)
            title.put(fr); logo.put(fr)
            g_ = next((g for g in grp if g[0] <= n / FPS < g[1]), None)
            if g_:
                w = g_[2].upper()
                if w not in sublayers: sublayers[w] = Layer(text_layer([(w, fit(w, 'Montserrat-Black.ttf', 880, 58), 'white', 0)], 1348))
                sublayers[w].put(fr)
            enc.stdin.write(fr.tobytes()); n += 1
        if pr: pr.stdout.close(); pr.wait()
    enc.stdin.close(); enc.wait(); os.remove(wav)
    json.dump(info, open(out + '.segs.json', 'w')); print(out, f'{n / FPS:.1f} s, gain {g:.1f} dB')


def add_tail(specf, clip, out):
    """концовка spec['tail']: оригинал видео со своим звуком на размытом фоне, не растянут; заголовок, логотип и титры на своих местах.
    tail: {src, ss, to, crop: [x, y, w, h] в долях, y: верх картинки, subs: [[с, по, текст] от начала исходника]}"""
    spec = json.load(open(specf)); t = spec['tail']; title, logo = statics(spec); D = t['to'] - t['ss']; N = round(D * FPS)
    x, y, w, h = t['crop']; c = f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y}"; cut = ['-ss', str(t['ss']), '-t', str(D + .2), '-i', t['src']]
    pr = subprocess.Popen(['ffmpeg', '-v', 'error', *cut, '-an', '-filter_complex',
                           f"[0:v]fps={FPS},{c},split[p][q];[p]crop=min(iw\\,ih*9/16):ih,scale=270:480,gblur=sigma=14,scale={W}:{H}:flags=bicubic,eq=brightness=-0.12[b];"
                           f"[q]scale={W}:-2:flags=lanczos[f];[b][f]overlay=0:{t.get('y', 330)},format=bgr24", '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    tv, ta = out + '.t.mp4', out + '.t.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *cut, '-vn', '-ac', '2', '-ar', '48000', '-af', f'highpass=f=70,acompressor=threshold=-24dB:ratio=3:attack=8:release=150,afade=t=in:d=0.05,afade=t=out:st={D - .5}:d=0.5', '-t', str(D), ta], check=True)
    g = -14 - lufs(ta)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p',
                            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', tv], stdin=subprocess.PIPE)
    L = {q[2]: Layer(text_layer([(q[2].upper(), fit(q[2].upper(), 'Montserrat-Black.ttf', 880, 58), 'white', 0)], 1348)) for q in t.get('subs', [])}; fr = None
    for n in range(N):
        r = pr.stdout.read(W * H * 3)
        if len(r) == W * H * 3: src = r
        fr = np.frombuffer(src, np.uint8).reshape(H, W, 3).copy(); title.put(fr); logo.put(fr)
        q = next((q for q in t.get('subs', []) if q[0] <= t['ss'] + n / FPS < q[1]), None)
        if q: L[q[2]].put(fr)
        enc.stdin.write(fr.tobytes())
    enc.stdin.close(); enc.wait(); pr.stdout.close(); pr.wait()
    lst = out + '.txt'; open(lst, 'w').write(''.join(f"file '{os.path.abspath(f)}'\n" for f in (clip, tv)))
    vd = float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=duration', '-of', 'csv=p=0', clip], capture_output=True, text=True).stdout)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', clip, '-i', ta, '-filter_complex',
                    f'[1:a]aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{vd}[a];[2:a]volume={g:.2f}dB,alimiter=limit=0.84:level=false,aformat=channel_layouts=stereo[b];[a][b]concat=n=2:v=0:a=1[x]',
                    '-map', '0:v', '-map', '[x]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', out], check=True)
    for f in (tv, ta, lst): os.remove(f)
    print(out, f'{vd + D:.1f} s')


def lufs(f, *pre):
    m = subprocess.run(['ffmpeg', '-nostats', *pre, '-i', f, '-vn', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    return float(m[m.rindex('I:') + 2:].split()[0])


def add_music(src, track, out, db=-15., ss=0.):
    """музыка под голос: на db LU тише голоса, приглушается под речью; картинка не пережимается, итог -14 LUFS"""
    dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', src], capture_output=True, text=True).stdout)
    g = -14 + db - lufs(track, '-ss', str(ss), '-t', str(dur))
    mix = (f'[1:a]aresample=48000,volume={g:.2f}dB,afade=t=in:d=0.4,afade=t=out:st={dur - 1.2:.2f}:d=1.2[m];[0:a]aresample=48000,asplit[v][k];'
           '[m][k]sidechaincompress=threshold=0.05:ratio=2:attack=30:release=350[d];[v][d]amix=inputs=2:duration=first:normalize=0')
    inp = ['ffmpeg', '-v', 'error', '-y', '-i', src, '-ss', str(ss), '-t', str(dur), '-i', track]
    tmp = out + '.wav'
    subprocess.run(inp + ['-filter_complex', mix + '[x]', '-map', '[x]', tmp], check=True)
    fix = -14 - lufs(tmp)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-i', tmp, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', f'volume={fix:.2f}dB,alimiter=limit=0.84:level=false:attack=3:release=60',
                    '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', out], check=True)
    os.remove(tmp); print(out, f'музыка {g:+.1f} dB, итог {lufs(out):.1f} LUFS')


if __name__ == '__main__':
    if sys.argv[1] == 'analyze': analyze(sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5])
    elif sys.argv[1] == 'music': add_music(*sys.argv[2:5], *map(float, sys.argv[5:7]))
    elif sys.argv[1] == 'tail': add_tail(*sys.argv[2:5])
    else: render(sys.argv[2], sys.argv[3])
