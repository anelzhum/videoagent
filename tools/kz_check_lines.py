"""Проверка ручных переносов « / » в казахских сценариях: какие строки не влезают в 760 px."""
import re, sys
from PIL import ImageFont
F = '/home/user/videoagent/fonts/'
FD = ImageFont.truetype(F + 'DrukWideCyr-Bold.otf', 100); FO = ImageFont.truetype(F + 'Ouvality-Regular.ttf', 100)
s = open(sys.argv[1]).read()
for sec in re.finditer(r'## \d+\. (.+?)\n(.*?)\n\nСипаттама', s, re.S):
    for m in re.finditer(r'^(\d+)\. (.+)$', sec.group(2), re.M):
        i = int(m.group(1)); sd, so = (58, 135) if i <= 2 else (42, 115)
        for line in m.group(2).split(' / '):
            x = 0; acc = False
            for part in re.split(r'(\*)', line):
                if part == '*': acc = not acc; continue
                for w in part.split():
                    x += (FO.getlength(w.lower()) * so / 100 * 0.82 if acc else FD.getlength(w.upper()) * sd / 100 * 0.86) + sd * 0.3
            if x - sd * 0.3 > 760: print(sec.group(1), i, round(x - sd * 0.3), '|', line)
