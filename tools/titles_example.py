"""Крупные заголовки по словам озвучки (ASS) — пример ролика «Месси» (2026-11-28).
Скопируй, поменяй блок «содержание» (между D, O = ... и head = ...), запусти:
  python3 tools/titles_example.py projects/<имя>/project.json projects/<имя>/titles.ass
и вшей: ffmpeg -i final.mp4 -vf "subtitles=titles.ass:fontsdir=fonts" ... (интервалы под заголовками - в settings.subs_hide).
title(lines, end, x, y, align, gap): строки [(размер, [(текст, время_слова, 'druk'|'ouv', 'w'|'y')])].
Druk Wide - капсом; Ouvality ('ouv') - строчными, имена с заглавной, акцент жёлтым. Слева x=0.10, сверху y>=0.16 (безопасная зона).
"""
import json, sys
from PIL import ImageFont
import pathlib
F = str(pathlib.Path(__file__).resolve().parents[1] / 'fonts') + '/'
FONTS = {'druk': ('Druk Wide Cyr', F+'DrukWideCyr-Bold.otf', 1), 'ouv': ('Ouvality', F+'Ouvality-Regular.ttf', 0)}
W, H = 1080, 1920
p = json.load(open(sys.argv[1]))
words = p['words']
def wt(i): return words[i]['start']
def find(token, after=0.0):
    for i, w in enumerate(words):
        if w['start'] >= after - 0.01 and w['text'].lower().strip('.,:?!«»') == token.lower(): return w['start']
    raise SystemExit('no word ' + token)
def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"
ev = []
def title(lines, end, x=0.10, y=0.2, align='left', gap=0.0):
    """lines: [(size, [(text, t, font, color)])]"""
    cy = y * H
    for size, ws in lines:
        widths = []
        for text, t, f, col in ws:
            fnt = ImageFont.truetype(FONTS[f][1], int(size * (2.3 if f == 'ouv' else 1)))
            widths.append(fnt.getlength(text))
        sp = ImageFont.truetype(FONTS['druk'][1], size).getlength(' ') * 0.9
        total = sum(widths) + sp * (len(ws) - 1)
        cx = x * W if align == 'left' else (W - total) / 2
        eff = size * (1.35 if any(w[2] == 'ouv' for w in ws) else 1.0)
        for (text, t, f, col), wd in zip(ws, widths):
            fam, _, bold = FONTS[f]
            c = '&H0000E6FF&' if col == 'y' else '&H00FFFFFF&'
            sz = int(size * (2.3 if f == 'ouv' else 1))
            ev.append(f"Dialogue: 1,{ts(t)},{ts(end)},T,,0,0,0,,{{\\an1\\pos({cx:.0f},{cy + eff:.0f})\\fn{fam}\\b{bold}\\fs{sz}\\1c{c}\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}}{text}")
            cx += wd + sp
        cy += eff * (1.0 + gap)
D, O = 'druk', 'ouv'
sc = {s['index']: s for s in p['scenes']}
title([(96, [('ПОЧЕМУ', find('Почему'), D, 'w')]), (96, [('Месси', find('Месси'), O, 'y')]),
       (96, [('КРУЧЕ', find('круче'), D, 'w')]), (80, [('РОНАЛДУ?', find('Роналду'), D, 'w')])], sc[1]['start'], y=0.16, gap=0.12)
title([(150, [('10', find('10'), D, 'y')]), (64, [('ЛЕТ', find('лет', 5.9), D, 'w')])], sc[3]['start'], align='center', y=0.33, gap=0.1)
title([(130, [('$1000', find('1000'), D, 'y')]), (64, [('В', find('в', 10.5), D, 'w'), ('МЕСЯЦ', find('месяц'), D, 'w')])], sc[4]['start'], align='center', y=0.33, gap=0.1)
title([(150, [('13', find('13'), D, 'y')]), (64, [('ЛЕТ', find('лет', 17.6), D, 'w')])], sc[5]['start'] + 2.2, align='center', y=0.33, gap=0.1)
title([(170, [('8', find('8'), D, 'y')]), (64, [('ЗОЛОТЫХ', find('Золотых'), D, 'w')]), (64, [('МЯЧЕЙ', find('мячей'), D, 'w')])], sc[7]['start'], align='center', y=0.30, gap=0.1)
title([(70, [('ЧЕМПИОН', find('чемпионом'), D, 'w'), ('МИРА', find('мира'), D, 'w')]), (130, [('50', find('50'), D, 'y')]), (64, [('ТРОФЕЕВ', find('трофеев'), D, 'w')])],
      sc[8]['start'], align='center', y=0.28, gap=0.12)
title([(70, [('ИСТОРИЯ', find('история', 35.3), D, 'w'), ('ПРО', find('про', 35.3), D, 'w')]), (110, [('чудо', find('чудо'), O, 'y')])], sc[10]['start'], x=0.12, y=0.17, gap=0.15)
title([(84, [('А', find('А', 36.7), D, 'w'), ('ВЫ', find('вы', 36.7), D, 'w')]), (84, [('ЗА', find('за', 36.7), D, 'w'), ('КОГО?', find('кого'), D, 'y')])],
      p['total'] + 0.5, y=0.17, gap=0.15)
head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: T,Druk Wide Cyr,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,0,4,1,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(sys.argv[2], 'w').write(head + "\n".join(ev) + "\n")
print(len(ev), 'events')
