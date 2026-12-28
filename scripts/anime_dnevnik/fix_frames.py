"""Бесплатные правки кадров «Дневника» (480x854). Кадры A_1, A2_3, B_1, C_1 лежат в <папка>/<имя>/0000.png, результат - <папка>/fix/<имя>/.
  python3 scripts/anime_dnevnik/fix_frames.py <папка>"""
import cv2, os, sys
import numpy as np
from multiprocessing import Pool
S = sys.argv[1]
R = lambda n, i: cv2.imread(f'{S}/{n}/{i:04d}.png')


def soft(m, r=1.0):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), r)[..., None]


def A(i, f):  # прожектор стадиона за окном горит с начала плана, а не включается сам
    if i < 196:
        src = R('A_1', 197); m = np.zeros(f.shape[:2], np.float32); m[0:205, 300:480] = 1
        m[:, :] = cv2.GaussianBlur(m, (0, 0), 7); hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
        head = (f[..., 2].astype(int) > f[..., 0].astype(int) + 4).astype(np.uint8)  # голова тёплая, окно синее
        head = cv2.dilate(cv2.morphologyEx(head, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((5, 5), np.uint8)); head[:, 330:] = 0
        m = (m * (1 - cv2.GaussianBlur(head.astype(np.float32), (0, 0), 1.5)))[..., None]
        f = f * (1 - m) + src * m
    return f


def B(i, f):
    b, g, r = [f[..., k].astype(int) for k in range(3)]
    if 152 <= i <= 186:  # каша вместо номера на спине в прыжке: закрасить цветом формы
        red = ((r > 110) & (r > g + 60) & (r > b + 60)).astype(np.uint8)
        body = cv2.morphologyEx(red, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
        body = cv2.erode(body, np.ones((5, 5), np.uint8))
        lt = ((g > 95) & (b > 95) & (r > 140)).astype(np.uint8) * body
        thick = cv2.morphologyEx(lt, cv2.MORPH_OPEN, np.ones((4, 4), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(thick, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)))
        m = np.zeros_like(lt)
        for k in range(1, n):
            if st[k, 4] > 60:
                m[lab == k] = 1
        m = cv2.dilate(m, np.ones((7, 7), np.uint8)) * body * (1 - ((r > 130) & (g < 60) & (b < 70)).astype(np.uint8))
        if m.any():
            f = cv2.inpaint(f, m, 4, cv2.INPAINT_TELEA)
    if i >= 201:  # серая тетрадь на трибуне -> тот же коричневый дневник
        sat = np.max(f, 2).astype(int) - np.min(f, 2)
        flat = cv2.absdiff(f, cv2.GaussianBlur(f, (0, 0), 3)).max(2)
        m = ((sat < 14) & (r > 165) & (r < 214) & (flat < 9)).astype(np.uint8)
        x, y = (290, 420) if i < 222 else (287, 436) if i < 238 else (248, 412)  # точка на обложке
        n, lab, st, ce = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
        keep = np.zeros_like(m)
        for k in range(1, n):
            x0, y0, w, h, s = st[k]
            top = x0 > 180 and x0 + w < 345 and 375 < ce[k][1] < 465 and h < 105 and s > (900 if i < 232 or i > 237 else 200) and abs(ce[k][0] - x) < 60
            low = x0 > 235 and x0 + w < 300 and 480 < ce[k][1] < 580 and s > 150 and w < 45 and h < 75 and i < 238
            if top or low:
                keep[lab == k] = 1
        keep = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        a = soft(cv2.dilate(keep, np.ones((7, 7), np.uint8)), .8)
        skin = soft(((r > 150) & (r > b + 25)).astype(np.uint8), .6)
        f = f * (1 - a * (1 - skin)) + f * np.array([.20, .27, .43], np.float32) * a * (1 - skin)
    return f


def C(i, f):
    if 53 <= i < 95 or i >= 236:  # шорты с гольфами -> тёмные брюки
        q = f if i < 268 else R('C_1', 267)  # во вспышке солнца маску берём с последнего спокойного кадра
        b, g, r = [q[..., k].astype(np.float32) for k in range(3)]
        m = ((r > 95) & (r > b * 1.45) & (r > g * 1.12)).astype(np.uint8)
        z = np.zeros_like(m)
        for poly in ([(176, 548), (262, 548), (262, 610), (190, 625), (150, 612)], [(118, 690), (150, 672), (216, 668), (216, 742), (118, 742)]):
            cv2.fillPoly(z, [np.array(poly)], 1)
        m = cv2.morphologyEx(m * z, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        keep = np.zeros_like(m)
        for k in range(1, n):
            if st[k, 4] > 250:
                keep[lab == k] = 1
        a = soft(cv2.dilate(keep, np.ones((3, 3), np.uint8)), .8)
        l = np.clip((.114 * b + .587 * g + .299 * r) / 190, 0, 1.2)[..., None]
        c = np.array([30, 34, 44], np.float32) + l * np.array([14, 22, 34], np.float32)
        if i >= 268:  # брюки светлеют вместе с кадром
            p0, p1 = [np.median(x[600:640, 80:130].reshape(-1, 3), 0) for x in (q, f)]
            c = 255 - (255 - c) * ((255 - p1) / np.maximum(1, 255 - p0))
        f = f * (1 - a) + c * a
    return f


def C2(i, f):  # новое предложение: ровный цвет брюк; крупный план кадрируем выше бретелек (на общем плане платье с рукавами)
    if i >= 54:
        return f[22:577, 90:402]
    b, g, r = [cv2.GaussianBlur(f[..., k], (0, 0), 1.2).astype(int) for k in range(3)]
    m = ((g >= b + 2) & (r > 34) & (r < 75) & (g > 26) & (r - b < 34)).astype(np.uint8); z = np.zeros_like(m)
    for poly in ([(174, 552), (252, 548), (262, 600), (240, 630), (176, 620)], [(140, 690), (190, 676), (208, 730), (190, 756), (140, 752)]):
        cv2.fillPoly(z, [np.array(poly)], 1)
    a = soft(cv2.morphologyEx(m * z, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)), 1.5)
    return f * (1 - a) + (f * np.array([.92, .68, .68], np.float32)) * a


def one(a):
    n, i = a; f = R(n, i)
    f = {'A_1': A, 'B_1': B, 'C_1': C, 'C2_1': C2}.get(n, lambda i, f: f)(i, f)
    cv2.imwrite(f'{S}/fix/{n}/{i:04d}.png', np.clip(f, 0, 255).astype(np.uint8))


if __name__ == '__main__':
    J = []
    for n in ('A_1', 'A2_3', 'B_1', 'C_1', 'C2_1'):
        os.makedirs(f'{S}/fix/{n}', exist_ok=True); J += [(n, i) for i in range(len(os.listdir(f'{S}/{n}')))]
    Pool(4).map(one, J, 8)
