"""Автопроверка ролика по style/arthur/STANDARD.md — одна для рус и каз.
python3 tools/check_build.py <папка героя> <ролик.mp4>
Запускается сам в конце tools/kz_build.py. Код выхода 1 = есть ОШИБКИ, ролик не сдавать.
Проверяет: буквы есть в шрифтах, текст в безопасной зоне, без длинного тире, кадры не повторяются,
текст совпадает с голосом, громкость −14 LUFS. Раскадровку на логотипы/надписи смотреть глазами (STANDARD.md).
"""
import json, re, subprocess, sys
from pathlib import Path
from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H = 1080, 1920
hdir, video = Path(sys.argv[1]), Path(sys.argv[2])
meta = json.load(open(hdir / 'build_meta.json'))
proj = json.load(open(hdir / 'project.json'))
errors, warns = [], []

FONTS = {'druk': ImageFont.truetype(str(ROOT / 'fonts/DrukWideCyr-Bold.otf'), 100),
         'ouv': ImageFont.truetype(str(ROOT / 'fonts/Ouvality-Regular.ttf'), 100)}
NOTDEF = {k: (f.getmask('\U0010FFFD').getbbox(), bytes(f.getmask('\U0010FFFD'))) for k, f in FONTS.items()}
def has_glyph(key, ch):
    return ch.isspace() or (FONTS[key].getmask(ch).getbbox(), bytes(FONTS[key].getmask(ch))) != NOTDEF[key]

# --- текст: буквы в шрифте, безопасная зона, тире
missing = set()
for line in meta['ev']:
    m = re.search(r'\\pos\((\d+),(\d+)\).*?\\fs(\d+)', line)
    txt = line.rsplit('}', 1)[-1]
    ouv = '\\fnOuvality' in line
    key = 'ouv' if ouv else 'druk'
    for ch in txt:
        if not has_glyph(key, ch): missing.add((key, ch))
    if '—' in txt: errors.append(f'длинное тире в тексте: {txt}')
    x, y, fs = int(m.group(1)), int(m.group(2)), int(m.group(3))
    wd = FONTS[key].getlength(txt) * fs / 100 * (0.82 if ouv else 0.86)
    if x < 0.09 * W or x + wd > 0.87 * W:
        errors.append(f'текст вне безопасной зоны по ширине (x {x}-{x + wd:.0f} px): «{txt}» — добавить перенос « / »')
    if y < 0.14 * H or y + fs > 0.66 * H:
        errors.append(f'текст вне безопасной зоны по высоте (y {y} px): «{txt}»')
    elif y + fs > 0.62 * H:
        warns.append(f'текст низко (y {y} px), близко к краю зоны: «{txt}»')
for key, ch in sorted(missing):
    errors.append(f'в шрифте {"Ouvality" if key == "ouv" else "Druk Wide"} нет буквы «{ch}» — будет квадрат')

# --- кадры не повторяются
seen = []
for sc in proj['scenes']:
    for sh in sc['shots']:
        a = sh.get('file_start') or 0.0; b = a + sh['end'] - sh['start']
        for f, a2, b2 in seen:
            if f == sh['file'] and min(b, b2) - max(a, a2) > 0.3:
                errors.append(f'повтор кадра: {Path(f).name} {a:.1f}-{b:.1f} с (уже был {a2:.1f}-{b2:.1f}) на {sh["start"]:.1f} с ролика')
                break
        seen.append((sh['file'], a, b))

# --- текст совпадает с голосом
if meta.get('sync') is not None:
    if meta['sync'] < 0.6: errors.append(f'текст сценария совпал с голосом только на {meta["sync"]:.0%} — прислан не тот текст или не та озвучка?')
    elif meta['sync'] < 0.8: warns.append(f'текст совпал с голосом на {meta["sync"]:.0%} — проверить, что слова появляются вовремя')

for p in meta.get('lost', []):
    errors.append(f'фраза не найдена в голосе, её время - догадка: «{p}»')

# --- громкость
r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(video), '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
lufs = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
if lufs:
    I = float(lufs[-1])
    if abs(I + 14) > 1.5: errors.append(f'громкость {I} LUFS, нужно −14')
else:
    warns.append('не удалось измерить громкость')

print(f'\n=== ПРОВЕРКА ПО STANDARD.md ({meta["lang"]}) ===')
for w in warns: print('  ⚠', w)
for e in errors: print('  ✗', e)
if not errors: print('  ✓ автопроверка пройдена. Дальше — раскадровка глазами: логотипы, надписи, букмекеры.')
sys.exit(1 if errors else 0)
