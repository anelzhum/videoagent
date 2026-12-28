"""Образцы для переделки предложения: распущенные прямые волосы дорисованы поверх кадров C_1 (бесплатно). python3 ref_genoa.py <папка кадров>/fix/C_1"""
import cv2, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
D, K = sys.argv[1], 4; OUT = os.path.dirname(os.path.abspath(__file__))


def spline(p, n=24):
    p = np.array(p, float); q = np.vstack([p[0], p, p[-1]]); o = []
    for i in range(1, len(q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = q[i - 1:i + 3]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o + [p[-1]])


def hair(im, outer, inner, lines, base, dark, light, lw):
    L = Image.new('RGBA', (im.width * K, im.height * K)); d = ImageDraw.Draw(L)
    a, b = spline(outer), spline(inner); m = min(len(a), len(b)); a, b = a[np.linspace(0, len(a) - 1, 90).astype(int)], b[np.linspace(0, len(b) - 1, 90).astype(int)]
    poly = [tuple(x * K) for x in np.vstack([a, b[::-1]])]; d.polygon(poly, fill=base)
    for f, col, w in lines:
        c = a * (1 - f) + b * f; s, e = (0, 90) if col is dark else (18, 46); c = c[s:e]; d.line([tuple(x * K) for x in c], fill=col, width=int(w * K), joint='curve')
    for c in (a, b):
        d.line([tuple(x * K) for x in c], fill=dark, width=int(lw * K), joint='curve')
    L = L.resize(im.size, Image.LANCZOS); im.paste(L, (0, 0), L)


base, dark, light = (58, 36, 27, 255), (32, 17, 14, 255), (108, 70, 50, 255)
w = cv2.imread(D + '/0085.png'); m = np.zeros(w.shape[:2], np.uint8); cv2.rectangle(m, (404, 168), (432, 212), 255, -1); w = cv2.inpaint(w, m, 5, cv2.INPAINT_TELEA)
im = Image.fromarray(w[..., ::-1])
hair(im, [(396, 142), (412, 160), (418, 195), (424, 240), (436, 290), (441, 345), (437, 372)], [(372, 172), (380, 190), (386, 215), (392, 245), (398, 290), (404, 340), (412, 366)],
     [(.25, dark, .8), (.5, dark, .7), (.75, dark, .8), (.38, light, 1.2), (.6, light, 1)], base, dark, light, 1.2)
im.crop((0, 0, 480, 854)).save(OUT + '/ref_genoa_wide.png')
