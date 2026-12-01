---
name: "voiceover-overlays"
description: "Монтаж Reels для Артура по озвучке. Текст, субтитры и вставки появляются ровно на произносимых словах, в стиле Артура, Druk Wide, с учётом безопасных зон Instagram."
---

# Монтаж Reels Артура по озвучке

Вход: озвучка Артура или видео со звуком; плюс футаж, фото и скриншоты к фразам, если есть.
Выход: готовый ролик 1080x1920 MP4 со звуком. По запросу ещё прозрачный слой наложений (ProRes 4444 .mov) для монтажки.

Конвейер: `transcribe.py` (слова с таймкодами) → Claude пишет `plan.json` (сцены и наложения, привязанные к номерам слов) → `render.py` рисует кадры кодом → проверка кадров → отдача файла.

## Правила пользователя (обязательно)
1. **Шрифт.** Весь текст на видео набирается шрифтом **Druk Wide** (для русского нужна версия с кириллицей, Druk Wide Cyr). Ищи файлы (DrukWide*.otf/ttf) в приложенных файлах или на связанном компьютере: ~/Library/Fonts, /Library/Fonts, C:\Windows\Fonts, папка проекта. Положи их в `~/vo/fonts/`: рендерер подхватит сам, если в имени файла есть `druk` и `wide`. Если файла нет, рендерь на запасном Unbounded Black, прямо скажи об этом и попроси файл шрифта.
2. **Орфография.** Перед тем как ставить текст в кадр, проверь написание КАЖДОГО слова, а имена и фамилии футболистов и других людей — по источникам через веб-поиск. Whisper путает имена («Садио Мане» он слышит как «с Адио Маннея»), поэтому сверяй с источником, а не со слухом.
3. **Синхрон.** Текст, вставки и картинки показывают ровно то, что Артур говорит в эту секунду. Слово не появляется раньше, чем прозвучало.
4. **Безопасные зоны Reels.** Схема: кадр 1080x1920, рабочая сетка 1012x1440 по центру. Сверху и снизу по 240 px слепой зоны, по бокам по 34 px, справа внизу вырез под кнопки (x > 900, y > 1340). Ничего важного туда не ставь. Текст делай умеренным: строка не шире ~78% кадра. Рендерер сам ужимает и сдвигает элементы внутрь зоны (SAFE/MAXW в render.py).
5. **Рамка зон — только для проверки.** `--guides` подсвечивает слепые зоны розовым, это опора для тебя. В итоговом видео рамки НЕ должно быть: финал рендерь без `--guides`, файлы с подсветкой пользователю не отправляй и удаляй.
6. **Картинки.**
   - Фото реальных людей (футболистов, публичных лиц) можно брать из интернета самому (разрешение владельца, 2026-11-28), но не от ФИФА/УЕФА (их сайты, соцсети, официальные фото и графика турниров) и без вшитых надписей.
   - Предметы, места, флаги, стадионы и т. п. подбирай сам из интернета, если сеть позволяет. Сначала проверь доступ: `curl -s -o /dev/null -w '%{http_code}' https://upload.wikimedia.org/`. Если сайты закрыты, скажи, что доступ включается в настройках Claude (раздел про доступ к сети для выполнения кода; в рабочем аккаунте это делает владелец организации), и попроси прислать картинки или ссылки.
   - Флаги и простые иконки можно нарисовать кодом.
7. **Trial reels.** По просьбе делай вариант с другим первым кадром или другим текстом/положением хука, иначе Instagram сочтёт ролик дублем.
8. **Готовый ролик с вшитыми субтитрами.** Если прислали уже смонтированное видео с вшитыми субтитрами, не дублируй их: ставь только вставки и плашки, в стороне от существующего текста. Видео — фон всей сцены: `"bg": {"type":"video","src":..., "move":"push","zoom":1.0}`, `"grain":0`, `"vignette":0`.

## Стиль Артура (по умолчанию)
Разбор его роликов «5 фактов о Баку» и «Фарерские острова».
- **Хук (первые 1–3 с).** Артур в кадре. Большой заголовок прижат влево и вверх (`align:"left"`, pos ≈ [0.08, 0.22]). Строки почти без интервала (`gap: 0.02`), Druk Wide капсом, белый. Одно-два акцентных слова врезаются каллиграфическим скриптом жёлтым (`"callig"`, accent): «5 ФАКТОВ о *Баку* КОТОРЫЕ ВАС ТОЧНО *Удивят*». Крупная цифра — отдельным title слева размером на 2 строки. Ключевое слово можно выделить жёлтым в Druk Wide: «ЭТО НЕ **ИИ**». Каждое слово появляется на своём слове в озвучке.
- **Субтитры.** Всё время, одно слово за раз, капсом, Druk Wide, белые, мелко (≈40 px), по центру внизу (y ≈ 0.8, внутри безопасной зоны), без подложки, с лёгкой тенью: `global` → `captions`. Числа пишутся цифрами («$27 000 000», «2016», «350», «КМ/Ч»), имена иностранцев — латиницей капсом, как в оригинале (VERSTAPPEN, HAMILTON). Правки слов — через `fix`, лишнее — через `skip`.
- **Заголовок факта.** «1. БАКИНСКОЕ ТАКСИ» — Druk Wide, белый, левый верхний угол (pos ≈ [0.06, 0.16], align left, size 56–64). Висит всю секцию факта и появляется на словах «Первый факт…». Вариант: крупная цифра «1.» шрифтом `serifnum` слева внизу или сбоку от субтитра.
- **Подписи-скрипты.** Короткая фраза жирным рукописным (`"script"`, белый): «*Фарерские Острова*», «*Овец здесь* больше *Чем людей*». Смешивай: скрипт + мелкое слово Druk Wide между строками.
- **Цвета.** Почти всё белое, единственный акцент — жёлтый (#FFE600). Без плашек и подложек.
- **Картинка = сказанное.** На каждую фразу свой план, кадр иллюстрирует слова буквально: «лондонские кэбы» → такси; «президент» → вырезанный по контуру человек (PNG) в левом нижнем углу (`image`, без рамки); «350 км/ч» → камера из болида; «как оказались» → знаки вопроса поверх (`cloud` из «?» шрифтом `serif`). Артур в кадре — на хуке, личных репликах и рекламе; на фактах — тематические кадры.
- **Доказательства.** Когда звучит цифра или факт («около 56 500 человек», «уровень преступности — один из самых низких»), вставляется скриншот ответа поисковика/источника с подсвеченной фразой (`image`, w ≈ 0.85, pos по центру).
- **Динамика.** Новый план каждые ~1.5–2.5 с (медиана 1.5–2.2 с). Склейки резкие (`"transition":"cut"`), без эффектных переходов. Финал — призыв («Отправь это видео тому, с кем хотел бы здесь побывать») или рекламная интеграция.
- **Звук.** Под голосом весь ролик тихая фоновая музыка (`"music"`, `"music_db": -24`; трек даёт пользователь). На хуке глубокий басовый удар (`"hits": ["#N"]` — синтезируется кодом). На склейках эффектов нет. Голос всегда главный.

## Стиль explainer (по запросу)
Референсы Vox/earnedits: новая сцена на каждую фразу с whip-переходами; заголовок «мелкая белая строка + крупная акцентная»; буквы влетают (`slam`); жёлтая рваная плашка с именем (`tag`); красный стикер (`sticker`); жёлтая кнопка (`button`); счётчик денег/года (`counter`); подписи вокруг объекта (`labels`); облако слов (`cloud`); список с крестиками (`checklist`); зерно и виньетка.

## Шаг 0. Подготовка (один раз за сессию)
```bash
mkdir -p ~/vo/fonts && cd ~/vo
pip install --break-system-packages -q faster-whisper opencv-python-headless pillow numpy 2>/dev/null || pip install -q faster-whisper opencv-python-headless pillow numpy
for u in "unbounded/Unbounded%5Bwght%5D.ttf Unbounded.ttf" "playfairdisplay/PlayfairDisplay-Italic%5Bwght%5D.ttf PlayfairItalic.ttf" "playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf Playfair.ttf" "inter/Inter%5Bopsz,wght%5D.ttf Inter.ttf" "lobster/Lobster-Regular.ttf Lobster.ttf" "greatvibes/GreatVibes-Regular.ttf GreatVibes.ttf"; do set -- $u; [ -f fonts/$2 ] || curl -sSfL "https://raw.githubusercontent.com/google/fonts/main/ofl/$1" -o fonts/$2; done
ls fonts
```
Затем запиши два скрипта из раздела «Скрипты» ниже в `~/vo/transcribe.py` и `~/vo/render.py` дословно (через Write).

### Модель Whisper
`transcribe.py` сначала пробует скачать `small` с huggingface. Если сеть его не пускает (в облачной среде huggingface обычно закрыт), собери ту же модель Whisper small (CTranslate2 int8, MIT) из npm. Это только веса, без кода; скрипты пакета не запускаются:
```bash
mkdir -p ~/vo/npm && cd ~/vo/npm && for i in 0 1 2 3; do npm pack -q @skillninja/shortmovie-telop-model-p$i >/dev/null && mkdir -p p$i && tar xzf skillninja-shortmovie-telop-model-p$i-1.0.0.tgz -C p$i; done
mkdir -p ~/vo/whisper-small && cp p0/package/{config.json,preprocessor_config.json,tokenizer.json,vocabulary.json} ~/vo/whisper-small/
cat p0/package/model.bin.part0 p1/package/model.bin.part1 p2/package/model.bin.part2 p3/package/model.bin.part3 > ~/vo/whisper-small/model.bin
sha256sum ~/vo/whisper-small/model.bin   # должно быть ca732cb1379efc49417d028465f543d83a39de2c61f3027678de103dc404ce73
```
Если хеш не совпал — не используй модель и удали папку.

## Шаг 1. Озвучка → слова
```bash
mkdir -p ~/vo/jobs/NAME && cd ~/vo/jobs/NAME
ffmpeg -v error -y -i "<озвучка или видео>" -vn -ac 1 -c:a aac voice.m4a
python3 ~/vo/transcribe.py voice.m4a --lang ru
```
Получишь `words.json` и `words.txt` вида `0:Пять@0.03 1:фактов@0.29 ...`. В плане `"#12"` — начало слова 12, `"#12e"` — его конец. Прочитай words.txt целиком. Выпиши имена, фамилии, названия и числа и проверь их написание поиском. Исправленное написание ставь в план; время всё равно берётся по номеру слова.

## Шаг 2. Материал
Разложи присланные кадры, фото и скриншоты по фразам, по смыслу. Чего не хватает, подбери по правилу 6. Если фонов совсем нет, используй цветные фоны `"type":"color"` и скажи, что это заглушки.

## Шаг 3. План `plan.json`
```json
{
  "audio": "voice.m4a", "words": "words.json", "size": [1080, 1920], "fps": 30,
  "accent": "#FFE600", "grain": 0, "vignette": 0,
  "music": "music.mp3", "music_db": -24, "hits": ["#3"],
  "global": [{"kind": "captions", "from": "#0", "to": "#294", "fix": {"3": "БАКУ"}}],
  "scenes": [
    {"start": "#0", "transition": "cut", "bg": {"type": "video", "src": "clips/hook.mp4", "move": "push", "zoom": 1.04},
     "items": [
       {"kind": "title", "align": "left", "pos": [0.08, 0.22], "gap": 0.02, "lines": [
         {"size": 110, "words": [["5", "#0"], ["ФАКТОВ", "#1"]]},
         {"size": 110, "words": [["о", "#2"], ["Баку", "#3", "accent", "callig"]]},
         {"size": 60, "words": [["КОТОРЫЕ", "#4"], ["ВАС", "#5"], ["ТОЧНО", "#6"]]},
         {"size": 60, "words": [["Удивят", "#7", "accent", "callig"]]}]}
     ]},
    {"start": "#8", "bg": {"type": "video", "src": "clips/taxi.mp4"},
     "items": [{"kind": "title", "align": "left", "pos": [0.06, 0.16], "lines": [{"size": 60, "words": [["1.", "#8"], ["БАКИНСКОЕ", "#12"], ["ТАКСИ", "#13"]]}]}]}
  ]
}
```
- **Сцена** = один план (фраза). Длится от своего `start` до `start` следующей. Элементы сцены уходят в её конце или в своё `end`. `global` — элементы на весь ролик (субтитры).
- **Фон `bg`:**
  - `image` (src, move: push|pull|left|right|up|down|still, amount, rot, dim, blur);
  - `video` (src, from — секунда начала, zoom, speed);
  - `color` (color, grid). Пути — относительно plan.json.
- **Переход** `transition`: cut (стиль Артура) | whip | flash | zoom | blur | fade. `punch: ["#N"]` — короткий зум-толчок фона на слове.
- **Звук:** `music` + `music_db` — фоновая музыка; `hits` — басовые удары на словах; `hit_db` — их громкость (по умолчанию -6).
- **Элементы** (`pos` — доли кадра [x, y]; `size` — px при ширине 1080; цвета: white, accent, yellow, orange, red, green, blue, dark, #HEX; `t` — `"#N"` или секунды):
  - `captions` — субтитры по одному слову: `from`, `to`, `fix`, `skip`, `pos` [0.5, 0.8], `size` 40, `case` — `"lower"` (строчными — правило владельца) или капс по умолчанию.
  - `title` — строки слов. Слово: `[текст, "#N"]`, `[текст, "#N", цвет]` или `[текст, "#N", цвет, шрифт]`. Шрифты: heavy (Druk Wide) | callig (каллиграфия) | script (жирный рукописный) | serifnum (цифры с засечками) | serif (курсив) | sans. Параметры: `align` center|left; `gap` (0.02 — плотно, как у Артура); у строки `dx`/`dy` — сдвиг в долях размера, для наложения скрипта на капс; `anim` slam|pop|fade|rise|type.
  - `image` — `src` (PNG-вырезка человека/предмета, скриншот, фото), `t`, `pos`, `w`, `rot`, `border`, `anim` pop|drop|slide.
  - explainer-набор: `serif`, `tag`, `sticker`, `button`, `counter` (`style:"type"` для годов), `labels`, `cloud`, `checklist`.

## Шаг 4. Рендер и проверка
```bash
cd ~/vo/jobs/NAME
python3 ~/vo/render.py plan.json --preview --guides -o check.mp4     # только для проверки, пользователю НЕ отправлять
ffmpeg -v error -y -i check.mp4 -vf "fps=1.5,scale=180:-1,tile=8x6" -frames:v 1 sheet.jpg
```
Посмотри `sheet.jpg` (Read), а при необходимости и крупные кадры на словах. Проверь:
- в розовые зоны ничего не заходит;
- текст не перекрывает лицо без нужды;
- нет опечаток;
- слова появляются в момент произнесения;
- вставка соответствует сказанному.

Исправь план и перерендерь. Финал — без `--guides`:
```bash
python3 ~/vo/render.py plan.json -o final.mp4
python3 ~/vo/render.py plan.json --alpha -o overlay.mov    # только наложения на прозрачном фоне — если попросили
rm -f check.mp4 sheet.jpg
```
Отдай файл через SendUserFile. Если связан компьютер пользователя, положи файл и в его папку проекта.

## Скрипты

### ~/vo/transcribe.py
```python
#!/usr/bin/env python3
"""Voice (audio or video file) -> words.json [{i,w,s,e}] + words.txt with word timings (faster-whisper).
Usage: python3 transcribe.py voice.m4a [--lang ru] [--model small] [--out DIR]"""
import argparse, json, os, subprocess, sys
import numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("audio"); ap.add_argument("--lang", default="ru")
ap.add_argument("--model", default=os.environ.get("VO_WHISPER", "small")); ap.add_argument("--out", default=".")
a = ap.parse_args()
from faster_whisper import WhisperModel
cands = [a.model, os.path.expanduser("~/vo/whisper-small")]
m = None
for c in cands:
    try: m = WhisperModel(c, device="cpu", compute_type="int8"); print("model:", c); break
    except Exception as e: print("model failed:", c, type(e).__name__)
if m is None: sys.exit("No Whisper model available - see SKILL.md 'Модель Whisper'")
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", a.audio, "-f", "f32le", "-ac", "1", "-ar", "16000", "-"], capture_output=True).stdout
segs, _ = m.transcribe(np.frombuffer(raw, np.float32), language=a.lang, word_timestamps=True, vad_filter=False)
words = []
for s in segs:
    for w in s.words:
        t = w.word.strip()
        if t: words.append({"i": len(words), "w": t, "s": round(w.start + 0.03, 2), "e": round(w.end, 2)})
json.dump(words, open(os.path.join(a.out, "words.json"), "w"), ensure_ascii=False, indent=0)
with open(os.path.join(a.out, "words.txt"), "w") as f:
    line = []
    for w in words:
        line.append(f'{w["i"]}:{w["w"]}@{w["s"]}')
        if w["w"][-1] in ".?!" or len(line) >= 12: f.write(" ".join(line) + "\n"); line = []
    if line: f.write(" ".join(line) + "\n")
print(open(os.path.join(a.out, "words.txt")).read())
```

### ~/vo/render.py
```python
#!/usr/bin/env python3
"""Voiceover overlay renderer: plan.json (+ words.json + voice audio) -> 9:16 MP4 (or alpha MOV).
Usage: python3 render.py plan.json [-o out.mp4] [--alpha] [--preview] [--guides] [--from S --to S]
"""
import json, math, os, random, subprocess, sys, argparse
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
COLORS = {"white": "#FFFFFF", "accent": "#FFE600", "yellow": "#FFE600", "orange": "#FF7A00",
          "red": "#E3202B", "dark": "#141414", "black": "#000000", "green": "#3DDC4A", "blue": "#2D7BFF"}

def rgb(c):
    c = COLORS.get(c, c).lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def e_out(p): return 1 - (1 - p) ** 3
def e_back(p, s=1.9): p -= 1; return 1 + (s + 1) * p ** 3 + s * p ** 2
def e_inout(p): return 3 * p * p - 2 * p * p * p

# ---------------- fonts ----------------
def find_font(role):
    d = os.path.join(HERE, "fonts")
    names = sorted(os.listdir(d)) if os.path.isdir(d) else []
    pick = lambda keys: next((os.path.join(d, n) for n in names if all(k in n.lower() for k in keys)), None)
    if role == "heavy":
        return (pick(["druk", "wide", "super"]) or pick(["druk", "wide", "heavy"]) or pick(["druk", "wide", "bold"])
                or pick(["druk", "wide"]) or (os.path.join(d, "Unbounded.ttf"), "Black"))
    if role == "serif": return (os.path.join(d, "PlayfairItalic.ttf"), "Black Italic")
    if role == "sans": return (os.path.join(d, "Inter.ttf"), "SemiBold")
    if role == "sansbold": return (os.path.join(d, "Inter.ttf"), "ExtraBold")
    if role == "script": return pick(["lobster"]) or os.path.join(d, "Lobster.ttf")          # bold handwritten: «Овец здесь»
    if role == "callig": return pick(["greatvibes"]) or os.path.join(d, "GreatVibes.ttf")    # calligraphic accent: «Баку», «Удивят»
    if role == "serifnum": return (os.path.join(d, "Playfair.ttf"), "Black")                # big fact numbers «1.»
_fc = {}
def font(role, size):
    k = (role, int(size))
    if k not in _fc:
        f = find_font(role); var = None
        if isinstance(f, tuple): f, var = f
        ft = ImageFont.truetype(f, int(size))
        if var:
            try: ft.set_variation_by_name(var)
            except Exception: pass
        _fc[k] = ft
    return _fc[k]

# ---------------- sprites ----------------
class Sprite:
    def __init__(self, arr, ax, ay): self.a, self.ax, self.ay = arr, ax, ay  # RGBA uint8, anchor (px in sprite)

_tc = {}
def text_sprite(text, role, size, color, shadow=0.55, stroke=0, stroke_color="dark"):
    k = (text, role, int(size), color, shadow, stroke, stroke_color)
    if k in _tc: return _tc[k]
    ft = font(role, size)
    pad = int(size * 0.35) + stroke
    l, t, r, b = ft.getbbox(text, stroke_width=stroke)
    w, h = max(1, r - l) + 2 * pad, max(1, b - t) + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("L", (w, h), 0)
        ImageDraw.Draw(sh).text((pad - l, pad - t + size * 0.07), text, font=ft, fill=255, stroke_width=stroke)
        sh = sh.filter(ImageFilter.GaussianBlur(size * 0.07))
        im.paste((0, 0, 0, 255), (0, 0), sh.point(lambda v: int(v * shadow)))
    ImageDraw.Draw(im).text((pad - l, pad - t), text, font=ft, fill=rgb(color) + (255,),
                            stroke_width=stroke, stroke_fill=rgb(stroke_color) + (255,))
    cap = ft.getbbox("H")  # anchor: left of advance, vertical middle of cap height
    s = Sprite(np.array(im), pad - l, pad - t + (cap[1] + cap[3]) / 2)
    _tc[k] = s
    return s

def box_sprite(w, h, fill, radius=0, outline=None, ow=0, shadow=0.45, torn=False, seed=0):
    sc = 2
    W, H = int(w * sc), int(h * sc); pad = int(40 * sc)
    im = Image.new("RGBA", (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
    if torn:
        rnd = random.Random(seed); pts = []
        n = 14
        for i in range(n + 1): pts.append((pad + W * i / n, pad + rnd.uniform(-6, 6) * sc))
        for i in range(6): pts.append((pad + W + rnd.uniform(-5, 5) * sc, pad + H * i / 5))
        for i in range(n, -1, -1): pts.append((pad + W * i / n, pad + H + rnd.uniform(-6, 6) * sc))
        for i in range(5, -1, -1): pts.append((pad + rnd.uniform(-5, 5) * sc, pad + H * i / 5))
        shape = lambda d, off, f: d.polygon([(x, y + off) for x, y in pts], fill=f)
    else:
        shape = lambda d, off, f: d.rounded_rectangle([pad, pad + off, pad + W, pad + H + off], radius=radius * sc, fill=f,
                                                       outline=(rgb(outline) + (255,)) if outline else None, width=ow * sc)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); shape(ImageDraw.Draw(sh), 10 * sc, (0, 0, 0, int(255 * shadow)))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(10 * sc)))
    shape(ImageDraw.Draw(im), 0, rgb(fill) + (255,))
    im = im.resize((im.width // sc, im.height // sc), Image.LANCZOS)
    return Sprite(np.array(im), pad // sc + w / 2, pad // sc + h / 2)

def img_sprite(path, width, border=0, shadow=0.5):
    im = Image.open(path).convert("RGBA")
    h = int(im.height * width / im.width); im = im.resize((int(width), h), Image.LANCZOS)
    if border:
        b = Image.new("RGBA", (im.width + 2 * border, im.height + 2 * border), (250, 248, 240, 255)); b.paste(im, (border, border), im); im = b
    pad = 40
    out = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    if shadow:
        a = im.split()[3]; sh = Image.new("L", out.size, 0); sh.paste(a, (pad, pad + 12))
        sh = sh.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * shadow)); out.paste((0, 0, 0, 255), (0, 0), sh)
    out.alpha_composite(im, (pad, pad))
    return Sprite(np.array(out), out.width / 2, out.height / 2)

def blit(frame, sp, x, y, scale=1.0, alpha=1.0, rot=0.0, blur=0.0, sx=None):
    """Draw sprite with its anchor at (x,y). frame: HxWx3 BGR uint8 or HxWx4 BGRA."""
    if alpha <= 0.003 or scale <= 0.01: return
    a = sp.a; sxv = scale if sx is None else sx
    r = math.radians(rot); c_, s_ = math.cos(r), math.sin(r)
    A = np.array([[c_ * sxv, s_ * scale], [-s_ * sxv, c_ * scale]])
    tvec = np.array([x, y]) - A @ np.array([sp.ax, sp.ay])
    M = np.hstack([A, tvec[:, None]])
    h, w = a.shape[:2]
    c = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1]], float) @ M.T
    x0, y0 = int(max(0, math.floor(c[:, 0].min()) - 2)), int(max(0, math.floor(c[:, 1].min()) - 2))
    x1, y1 = int(min(frame.shape[1], math.ceil(c[:, 0].max()) + 2)), int(min(frame.shape[0], math.ceil(c[:, 1].max()) + 2))
    if x1 <= x0 or y1 <= y0: return
    M2 = M.copy(); M2[0, 2] -= x0; M2[1, 2] -= y0
    s = cv2.warpAffine(a, M2, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    if blur > 0.5:
        k = int(blur) * 2 + 1; s = cv2.GaussianBlur(s, (k, k), blur / 2)
    sa = s[:, :, 3:4].astype(np.float32) / 255.0 * alpha
    src = s[:, :, [2, 1, 0]].astype(np.float32)  # RGBA->BGR
    reg = frame[y0:y1, x0:x1]
    if frame.shape[2] == 3:
        reg[:] = (src * sa + reg.astype(np.float32) * (1 - sa)).astype(np.uint8)
    else:
        da = reg[:, :, 3:4].astype(np.float32) / 255.0
        oa = sa + da * (1 - sa)
        col = (src * sa + reg[:, :, :3].astype(np.float32) * da * (1 - sa)) / np.maximum(oa, 1e-4)
        reg[:, :, :3] = col.astype(np.uint8); reg[:, :, 3:4] = (oa * 255).astype(np.uint8)

# ---------------- Instagram Reels safe zone (1080x1920 frame, 1012x1440 grid) ----------------
SAFE = {"x0": 108 / 1080, "x1": 929 / 1080, "y0": 307 / 1920, "y1": 1536 / 1920,  # STANDARD.md: text x 0.10-0.86, y 0.16-0.80   # blind zones top/bottom 240px
        "nx": 896 / 1080, "ny": 1056 / 1920}                                          # bottom-right buttons notch
MAXW = 0.70  # max text/plate width as share of frame width

def safe_center(x, y, hw, hh, W, H):
    """clamp a box centre (px) with half-size hw,hh into the safe zone"""
    x = min(max(x, SAFE["x0"] * W + hw), SAFE["x1"] * W - hw)
    y = min(max(y, SAFE["y0"] * H + hh), SAFE["y1"] * H - hh)
    if x + hw > SAFE["nx"] * W and y + hh > SAFE["ny"] * H:      # would sit under the like/comment buttons
        x2 = SAFE["nx"] * W - hw
        if x2 - hw >= SAFE["x0"] * W: x = x2
        else: y = SAFE["ny"] * H - hh
    return x, y

def draw_guides(frame, W, H):
    """pink blind zones - for checking only, never in the final video"""
    ov = frame.copy(); pink = (203, 192, 255)
    cv2.rectangle(ov, (0, 0), (W, int(SAFE["y0"] * H)), pink, -1)
    cv2.rectangle(ov, (0, int(SAFE["y1"] * H)), (W, H), pink, -1)
    cv2.rectangle(ov, (0, 0), (int(SAFE["x0"] * W), H), pink, -1)
    cv2.rectangle(ov, (int(SAFE["x1"] * W), 0), (W, H), pink, -1)
    cv2.rectangle(ov, (int(SAFE["nx"] * W), int(SAFE["ny"] * H)), (W, H), pink, -1)
    return cv2.addWeighted(ov, 0.45, frame, 0.55, 0)

# ---------------- timing ----------------
WORDS = []
def T(v):
    if isinstance(v, str) and v.startswith("#"):
        k = v[1:]; end = k.endswith("e"); i = int(k.rstrip("e"))
        return WORDS[i]["e" if end else "s"]
    return float(v)

# ---------------- items ----------------
class Ctx:  # per-frame
    def __init__(s, frame, t, W, H, s0, s1): s.f, s.t, s.W, s.H, s.s0, s.s1 = frame, t, W, H, s0, s1

def life(it, cx, t_in):
    """exit factor (1 = visible, ->0 while exiting)"""
    end = T(it["end"]) if "end" in it else cx.s1
    if cx.t > end: return 0.0
    return clamp((end - cx.t) / 0.14)

def word_anim(cx, sp, x, y, t0, anim, seed, ex, rot=0.0):
    t = cx.t - t0
    if t < 0: return
    if anim == "pop":
        p = clamp(t / 0.22); blit(cx.f, sp, x, y, scale=0.55 + 0.45 * e_back(p), alpha=clamp(p * 3) * ex, rot=rot, blur=(1 - ex) * 12)
    elif anim == "fade":
        p = clamp(t / 0.35); blit(cx.f, sp, x, y + 18 * (1 - e_out(p)), scale=1.12 - 0.12 * e_out(p), alpha=e_out(p) * ex, rot=rot, blur=(1 - p) * 14 + (1 - ex) * 12)
    elif anim == "rise":
        p = clamp(t / 0.25); blit(cx.f, sp, x, y + 40 * (1 - e_out(p)), alpha=e_out(p) * ex, rot=rot, blur=(1 - ex) * 10)
    else:  # slam (per letter, called by draw_word)
        p = clamp(t / 0.18); blit(cx.f, sp, x, y, scale=1.0 + 0.8 * (1 - e_out(p)), alpha=clamp(p * 2.5) * ex, rot=rot, blur=(1 - p) * 8 + (1 - ex) * 12)

def draw_word(cx, text, role, size, color, x, y, t0, anim, seed, ex, rot=0.0, shadow=0.55):
    """x = left edge, y = vertical center"""
    if anim in ("slam", "type"):
        ft = font(role, size); rnd = random.Random(seed)
        n = len(text)
        for i, ch in enumerate(text):
            if ch == " ": continue
            off = ft.getlength(text[:i])
            d = (i * min(0.045, 0.35 / max(n, 1))) if anim == "type" else rnd.uniform(0, 0.13)
            sp = text_sprite(ch, role, size, color, shadow)
            if anim == "type":
                if cx.t >= t0 + d: blit(cx.f, sp, x + off, y, alpha=ex, blur=(1 - ex) * 10)
            else:
                word_anim(cx, sp, x + off, y, t0 + d, "slam", seed, ex)
    else:
        word_anim(cx, text_sprite(text, role, size, color, shadow), x, y, t0, anim, seed, ex, rot)

RSCALE = {"script": 1.25, "callig": 1.45}  # handwritten fonts look smaller at the same px size

def it_title(cx, it, idx):
    """lines of words; word = [text, t] | [text, t, color] | [text, t, color, font_role]"""
    W, H = cx.W, cx.H; px, py = it.get("pos", [0.5, 0.2]); role0 = it.get("font", "heavy")
    lines = it["lines"]; gap = it.get("gap", 0.11)
    lay = []
    for ln in lines:
        size = ln.get("size", 78) * W / 1080; lrole = ln.get("font", role0)
        roles = [w[3] if len(w) > 3 and w[3] else lrole for w in ln["words"]]
        def measure(sz):
            ws = [font(r, sz * RSCALE.get(r, 1)).getlength(w[0]) for r, w in zip(roles, ln["words"])]
            sp = font(lrole, sz).getlength(" ")
            return ws, sp, sum(ws) + sp * (len(ws) - 1)
        widths, sp, tot = measure(size)
        if tot > W * MAXW:
            size *= W * MAXW / tot; widths, sp, tot = measure(size)
        lay.append((ln, size, widths, sp, tot, roles))
    cap = lambda s: s * 0.72
    total_h = sum(cap(l[1]) for l in lay) + sum(l[1] * gap * 2 for l in lay[:-1])
    maxw = max(l[4] for l in lay); align = it.get("align", "center")
    bx = px * W if align == "center" else px * W + maxw / 2
    bx, by = safe_center(bx, py * H, maxw / 2 + W * 0.01, total_h / 2 + H * 0.01, W, H)
    px = (bx if align == "center" else bx - maxw / 2) / W
    y = by - total_h / 2; ex = life(it, cx, 0)
    for li, (ln, size, widths, sp, tot, roles) in enumerate(lay):
        yc = y + cap(size) / 2 + ln.get("dy", 0) * size
        x = px * W - tot / 2 if align == "center" else px * W
        x += ln.get("dx", 0) * size
        for wi, (w, wd, r) in enumerate(zip(ln["words"], widths, roles)):
            col = w[2] if len(w) > 2 and w[2] else ln.get("color", "white")
            an = ln.get("anim", it.get("anim", "slam"))
            if r in ("script", "callig", "serif") and an == "slam": an = "fade"
            draw_word(cx, w[0], r, size * RSCALE.get(r, 1), col, x, yc, T(w[1]), an, idx * 97 + li * 13 + wi, ex)
            x += wd + sp
        y += cap(size) + size * gap * 2

def it_captions(cx, it, idx):
    """Arthur-style subtitles: one word at a time, caps, Druk Wide, bottom centre, exactly while it is spoken.
    from/to: word indexes; fix: {"3": "БАКУ"} replaces a word; skip: [indexes] hides words."""
    W, H = cx.W, cx.H; size = it.get("size", 40) * W / 1080; role = it.get("font", "heavy")
    i0, i1 = int(str(it.get("from", "#0")).lstrip("#")), int(str(it.get("to", "#%d" % (len(WORDS) - 1))).lstrip("#"))
    fix = it.get("fix", {}); skip = set(int(str(k).lstrip("#")) for k in it.get("skip", []))
    cur = None
    for i in range(i0, min(i1, len(WORDS) - 1) + 1):
        if WORDS[i]["s"] <= cx.t: cur = i
        else: break
    if cur is None or cur in skip: return
    nxt = WORDS[cur + 1]["s"] if cur + 1 < len(WORDS) else WORDS[cur]["e"] + 0.4
    if cx.t > max(nxt, WORDS[cur]["e"] + 0.05) + (0.35 if cur == i1 else 0): return
    txt = fix.get(str(cur), WORDS[cur]["w"].strip(",.!?:;—«»\""))
    txt = txt.lower() if it.get("case") == "lower" else txt.upper()
    if not txt: return
    ft = font(role, size); tw = ft.getlength(txt)
    if tw > W * MAXW: size *= W * MAXW / tw; ft = font(role, size); tw = ft.getlength(txt)
    xc, yc = safe_center(it.get("pos", [0.5, 0.8])[0] * W, it.get("pos", [0.5, 0.8])[1] * H, tw / 2, size * 0.6, W, H)
    p = clamp((cx.t - WORDS[cur]["s"]) / 0.08)
    blit(cx.f, text_sprite(txt, role, size, it.get("color", "white"), shadow=0.5), xc - tw / 2, yc, scale=0.92 + 0.08 * p)

def it_serif(cx, it, idx):
    it2 = dict(it); it2.setdefault("font", "serif"); it2.setdefault("anim", "fade")
    if "lines" not in it2:
        it2["lines"] = [{"size": it.get("size", 100), "color": it.get("color", "white"), "words": [[it["text"], it["t"]]]}]
    it_title(cx, it2, idx)

def it_tag(cx, it, idx):
    W = cx.W; size = it.get("size", 38) * W / 1080; t0 = T(it["t"]); t = cx.t - t0
    if t < 0: return
    ex = life(it, cx, t0); role = it.get("font", "heavy"); ft = font(role, size)
    tw = ft.getlength(it["text"])
    if tw + size * 1.2 > W * MAXW: size *= W * MAXW / (tw + size * 1.2); ft = font(role, size); tw = ft.getlength(it["text"])
    bw, bh = tw + size * 1.2, size * 1.9
    key = ("tag", idx, int(bw), int(bh))
    if key not in _tc: _tc[key] = box_sprite(bw, bh, it.get("bg", "accent"), radius=int(size * 0.25), torn=it.get("torn", True), seed=idx)
    x, y = safe_center(it["pos"][0] * W, it["pos"][1] * cx.H, bw / 2 + 6, bh / 2 + 6, W, cx.H); rot = it.get("rot", -2)
    p = clamp(t / 0.14)
    blit(cx.f, _tc[key], x, y, sx=e_out(p), scale=1.0, alpha=ex, rot=rot, blur=(1 - ex) * 10)
    if t > 0.08:
        draw_word(cx, it["text"], role, size, it.get("color", "dark"), x - tw / 2, y, t0 + 0.08, "type", idx, ex, shadow=0)

def it_sticker(cx, it, idx):
    W = cx.W; t0 = T(it["t"]); t = cx.t - t0
    if t < 0: return
    ex = life(it, cx, t0); s1 = it.get("size", 80) * W / 1080; s0 = s1 * 0.55
    big, small = it["big"], it.get("small", "")
    f1, f0 = font("heavy", s1), font("sansbold", s0)
    bw = max(f1.getlength(big), f0.getlength(small) if small else 0) + s1 * 0.7
    if bw > W * MAXW:
        s1 *= W * MAXW / bw; s0 = s1 * 0.55; f1, f0 = font("heavy", s1), font("sansbold", s0)
        bw = max(f1.getlength(big), f0.getlength(small) if small else 0) + s1 * 0.7
    bh = s1 * 1.25 + (s0 * 1.1 if small else 0)
    key = ("st", idx, int(bw), int(bh))
    if key not in _tc:
        base = box_sprite(bw, bh, it.get("bg", "red"), radius=6, torn=True, seed=idx + 5)
        im = Image.fromarray(base.a)
        def put(txt, role, sz, cy):
            s = text_sprite(txt, role, sz, it.get("color", "white"), shadow=0.25); tw_ = font(role, sz).getlength(txt)
            im.alpha_composite(Image.fromarray(s.a), (int(base.ax - tw_ / 2 - s.ax), int(base.ay - bh / 2 + cy - s.ay)))
        if small: put(small, "sansbold", s0, s0 * 0.85 + s1 * 0.1)
        put(big, "heavy", s1, bh - s1 * 0.7)
        _tc[key] = Sprite(np.array(im), base.ax, base.ay)
    p = clamp(t / 0.3); rot = it.get("rot", -8)
    sx_, sy_ = safe_center(it["pos"][0] * W, it["pos"][1] * cx.H, bw * 0.55, bh * 0.6 + bw * 0.08, W, cx.H)
    blit(cx.f, _tc[key], sx_, sy_, scale=0.3 + 0.7 * e_back(p), alpha=clamp(p * 3) * ex, rot=rot + 20 * (1 - e_out(p)), blur=(1 - ex) * 12)

def it_button(cx, it, idx):
    W = cx.W; t0 = T(it["t"]); t = cx.t - t0
    if t < 0: return
    ex = life(it, cx, t0); size = it.get("size", 86) * W / 1080; ft = font("heavy", size)
    tw = ft.getlength(it["text"])
    if tw + size * 1.3 > W * MAXW: size *= W * MAXW / (tw + size * 1.3); ft = font("heavy", size); tw = ft.getlength(it["text"])
    bw, bh = tw + size * 1.3, size * 1.75
    key = ("bt", idx, int(bw))
    if key not in _tc:
        base = box_sprite(bw, bh, it.get("bg", "accent"), radius=int(size * 0.35), outline=it.get("outline", "dark"), ow=max(4, int(size * 0.07)))
        im = Image.fromarray(base.a); s = text_sprite(it["text"], "heavy", size, it.get("color", "red"), shadow=0.0)
        im.alpha_composite(Image.fromarray(s.a), (int(base.ax - tw / 2 - s.ax), int(base.ay - s.ay)))
        _tc[key] = Sprite(np.array(im), base.ax, base.ay)
    p = clamp(t / 0.32)
    bx_, by_ = safe_center(it["pos"][0] * W, it["pos"][1] * cx.H, bw / 2 + 8, bh / 2 + 8, W, cx.H)
    blit(cx.f, _tc[key], bx_, by_, scale=0.2 + 0.8 * e_back(p, 2.6), alpha=clamp(p * 4) * ex, rot=it.get("rot", 0), blur=(1 - ex) * 12)

def fmt_num(v, sep, dec):
    s = f"{v:,.{dec}f}" if dec else f"{int(round(v)):,}"
    return s.replace(",", "\u00a0" if sep == " " else sep) if sep != "," else s

def it_counter(cx, it, idx):
    W = cx.W; t0 = T(it["t"]); t = cx.t - t0
    if t < 0: return
    ex = life(it, cx, t0); size = it.get("size", 115) * W / 1080; dur = it.get("dur", 0.8)
    pre, suf = it.get("prefix", ""), it.get("suffix", ""); final = it["to"]
    if it.get("style") == "type":  # digits typed one by one: 1 / 18 / 189 / 1892
        full = pre + (str(final) if isinstance(final, str) else fmt_num(final, it.get("sep", ","), it.get("dec", 0))) + suf
        n = max(1, int(len(full) * clamp(t / dur) + 0.999)); txt = full[:n]
    else:
        v = it.get("from", 0) + (final - it.get("from", 0)) * e_out(clamp(t / dur))
        txt = pre + fmt_num(v, it.get("sep", ","), it.get("dec", 0)) + suf
        full = pre + fmt_num(final, it.get("sep", ","), it.get("dec", 0)) + suf
    role = it.get("font", "heavy"); ft = font(role, size); fw = ft.getlength(full)
    if fw > W * MAXW: size *= W * MAXW / fw; ft = font(role, size); fw = ft.getlength(full)
    xc, y = safe_center(it["pos"][0] * W, it["pos"][1] * cx.H, fw / 2, size * 0.6, W, cx.H); x = xc - fw / 2
    p = clamp(t / 0.2)
    sp = text_sprite(txt, role, size, it.get("color", "accent"))
    blit(cx.f, sp, x, y, scale=0.85 + 0.15 * e_out(p), alpha=clamp(p * 3) * ex, blur=(1 - ex) * 12)
    if it.get("underline"):
        pu = e_out(clamp((t - dur * 0.6) / 0.25))
        if pu > 0:
            key = ("ul", int(fw)); _tc.setdefault(key, box_sprite(fw, size * 0.09, it.get("underline_color", "red"), shadow=0.3))
            blit(cx.f, _tc[key], x + fw / 2 * pu, y + size * 0.5, sx=pu, alpha=ex)

def it_labels(cx, it, idx):
    W = cx.W; size = it.get("size", 48) * W / 1080; ex = life(it, cx, 0)
    for i, (txt, tt, pos) in enumerate(it["items"]):
        role = it.get("font", "sans"); tw = font(role, size).getlength(txt)
        xc, yc = safe_center(pos[0] * W, pos[1] * cx.H, tw / 2, size * 0.6, W, cx.H)
        draw_word(cx, txt, role, size, it.get("color", "white"), xc - tw / 2, yc, T(tt), it.get("anim", "rise"), idx * 31 + i, ex)

def it_cloud(cx, it, idx):
    W, H = cx.W, cx.H; size = it.get("size", 52) * W / 1080; role = it.get("font", "sansbold")
    key = ("cloud", idx)
    if key not in _tc:
        rnd = random.Random(it.get("seed", idx)); boxes = []; pos = []
        bx = it.get("box", [0.1, 0.2, 0.8, 0.68])
        bx = [max(bx[0], SAFE["x0"] + 0.02), max(bx[1], SAFE["y0"] + 0.04), min(bx[2], SAFE["x1"] - 0.02), min(bx[3], SAFE["y1"] - 0.04)]
        for w in it["words"]:
            tw = font(role, size).getlength(w[0])
            for _ in range(400):
                x = rnd.uniform(bx[0] * W, bx[2] * W - tw); y = rnd.uniform(bx[1] * H, bx[3] * H)
                b = (x - 20, y - size, x + tw + 20, y + size)
                if all(b[2] < o[0] or b[0] > o[2] or b[3] < o[1] or b[1] > o[3] for o in boxes): break
            boxes.append(b); pos.append((x, y))
        _tc[key] = pos
    ex = life(it, cx, 0); drift = (cx.t - cx.s0) * 6
    for i, (w, (x, y)) in enumerate(zip(it["words"], _tc[key])):
        draw_word(cx, w[0], role, size, it.get("color", "white"), x, y - drift * (1 + i % 3 * 0.4), T(w[1]), "pop", i, ex)

def it_checklist(cx, it, idx):
    W, H = cx.W, cx.H; size = it.get("size", 62) * W / 1080; ft = font("heavy", size)
    items = it["items"]; t_first = T(items[0][1]) - 0.15; ex = life(it, cx, 0)
    lw = max(ft.getlength(x[0]) for x in items)
    if lw + size * 2.4 > W * MAXW: size *= W * MAXW / (lw + size * 2.4); ft = font("heavy", size); lw = max(ft.getlength(x[0]) for x in items)
    bw = lw + size * 2.4; bh = size * (1.55 * len(items) + 1.2)
    cx0, cy0 = safe_center(it.get("pos", [0.5, 0.45])[0] * W, it.get("pos", [0.5, 0.45])[1] * H, bw / 2 + 10, bh / 2 + 10, W, H)
    if it.get("card", True) and cx.t >= t_first:
        key = ("card", idx); _tc.setdefault(key, box_sprite(bw, bh, it.get("card_color", "#F7F4EC"), radius=10))
        p = clamp((cx.t - t_first) / 0.3)
        blit(cx.f, _tc[key], cx0, cy0 + 120 * (1 - e_out(p)), alpha=clamp(p * 3) * ex, rot=it.get("rot", 0) + 6 * (1 - e_out(p)), blur=(1 - ex) * 12)
    x = cx0 - bw / 2 + size * 0.6; y = cy0 - bh / 2 + size * 1.2
    mark = it.get("mark", "x")
    for i, (txt, tt) in enumerate(items):
        draw_word(cx, txt, "heavy", size, it.get("color", "dark"), x, y, T(tt), "slam", idx * 7 + i, ex)
        tm = T(tt) + 0.25
        if cx.t >= tm:
            key = ("mk", mark, int(size))
            if key not in _tc:
                s = int(size * 0.9); im = Image.new("RGBA", (s + 20, s + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
                col = rgb("red" if mark == "x" else "green")
                d.rounded_rectangle([10, 10, 10 + s, 10 + s], radius=s // 6, fill=col + (255,))
                m, lw2 = s * 0.28, max(3, s // 9)
                if mark == "x":
                    d.line([10 + m, 10 + m, 10 + s - m, 10 + s - m], fill="white", width=lw2); d.line([10 + s - m, 10 + m, 10 + m, 10 + s - m], fill="white", width=lw2)
                else:
                    d.line([10 + m, 10 + s * 0.52, 10 + s * 0.45, 10 + s - m, 10 + s - m, 10 + m], fill="white", width=lw2, joint="curve")
                _tc[key] = Sprite(np.array(im), im.width / 2, im.height / 2)
            p = clamp((cx.t - tm) / 0.2)
            blit(cx.f, _tc[key], cx0 + bw / 2 - size * 0.9, y, scale=0.3 + 0.7 * e_back(p, 3), alpha=clamp(p * 3) * ex)
        y += size * 1.55

def it_image(cx, it, idx):
    W = cx.W; t0 = T(it["t"]); t = cx.t - t0
    if t < 0: return
    key = ("img", idx)
    if key not in _tc: _tc[key] = img_sprite(os.path.join(BASE, it["src"]), it.get("w", 0.5) * W, border=int(it.get("border", 0) * W / 1080))
    ex = life(it, cx, t0); a = it.get("anim", "pop"); p = clamp(t / 0.3)
    sp_ = _tc[key]; x, y = safe_center(it["pos"][0] * W, it["pos"][1] * cx.H, sp_.a.shape[1] / 2 - 40, sp_.a.shape[0] / 2 - 40, W, cx.H); rot = it.get("rot", 0)
    float_y = math.sin((cx.t - t0) * 1.6) * 6
    if a == "drop": blit(cx.f, _tc[key], x, y - cx.H * 0.6 * (1 - e_back(p, 1.2)) + float_y, alpha=ex, rot=rot + 15 * (1 - p), blur=(1 - ex) * 12)
    elif a == "slide": blit(cx.f, _tc[key], x + W * (1 - e_out(p)), y + float_y, alpha=ex, rot=rot, blur=(1 - p) * 10 + (1 - ex) * 12)
    else: blit(cx.f, _tc[key], x, y + float_y, scale=0.3 + 0.7 * e_back(p), alpha=clamp(p * 3) * ex, rot=rot, blur=(1 - ex) * 12)

ITEMS = {"captions": it_captions, "title": it_title, "serif": it_serif, "tag": it_tag, "sticker": it_sticker, "button": it_button,
         "counter": it_counter, "labels": it_labels, "cloud": it_cloud, "checklist": it_checklist, "image": it_image}

# ---------------- backgrounds ----------------
_bgc = {}
def grid_bg(W, H, color, grid=True):
    c = np.array(rgb(color)[::-1], np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = 1.15 - 0.45 * np.sqrt(((xx - W * 0.35) / W) ** 2 + ((yy - H * 0.3) / H) ** 2)
    im = np.clip(c[None, None, :] * g[..., None], 0, 255)
    if grid:
        step = W // 18
        lines = ((xx % step) < 2) | ((yy % step) < 2)
        im[lines] = im[lines] * 0.86 + 255 * 0.06
    return im.astype(np.uint8)

class Background:
    def __init__(s, spec, W, H, dur, base_dir):
        s.spec, s.W, s.H, s.dur = spec, W, H, dur; s.cap = None; t = spec.get("type", "color")
        if t == "image":
            im = cv2.imread(os.path.join(base_dir, spec["src"]))
            sc = max(W / im.shape[1], H / im.shape[0]) * 1.25
            s.img = cv2.resize(im, (int(im.shape[1] * sc), int(im.shape[0] * sc)), interpolation=cv2.INTER_AREA)
        elif t == "video":
            s.cap = cv2.VideoCapture(os.path.join(base_dir, spec["src"])); s.vfps = s.cap.get(cv2.CAP_PROP_FPS) or 30
            s.cap.set(cv2.CAP_PROP_POS_MSEC, spec.get("from", 0) * 1000); s.vt = spec.get("from", 0); s.last = None
        else:
            k = (spec.get("color", "#1A1A1A"), spec.get("grid", True), W, H)
            if k not in _bgc: _bgc[k] = grid_bg(W, H, k[0], k[1])
            s.img = cv2.resize(_bgc[k], (int(W * 1.25), int(H * 1.25)))

    def frame(s, lt, punch=0.0):
        W, H, spec = s.W, s.H, s.spec
        if s.cap is not None:
            want = spec.get("from", 0) + lt * spec.get("speed", 1.0)
            while s.last is None or s.vt + 1 / s.vfps <= want:
                ok, fr = s.cap.read()
                if not ok: break
                s.last = fr; s.vt += 1 / s.vfps
            src = s.last if s.last is not None else np.zeros((H, W, 3), np.uint8)
            sc = max(W / src.shape[1], H / src.shape[0])
            img = cv2.resize(src, (int(src.shape[1] * sc) + 1, int(src.shape[0] * sc) + 1)); zoom0, zoom1 = 1.0, spec.get("zoom", 1.06)
        else:
            img = s.img; zoom0, zoom1 = 1 / 1.25, 1 / 1.25 * (1 + spec.get("amount", 0.12))
        p = e_inout(clamp(lt / max(s.dur, 0.01))) if spec.get("ease", True) else clamp(lt / max(s.dur, 0.01))
        mv = spec.get("move", "push"); amt = spec.get("amount", 0.12)
        z = {"push": zoom0 + (zoom1 - zoom0) * p, "pull": zoom1 - (zoom1 - zoom0) * p}.get(mv, zoom0 * (1 + max(amt, 0.15)))
        if s.cap is not None and mv not in ("push", "pull"): z = 1.05
        z *= 1 + punch
        ih, iw = img.shape[:2]; scale = z
        dx = dy = 0.0; span = (scale * iw - W) / 2; spanv = (scale * ih - H) / 2
        if mv == "left": dx = span * (1 - 2 * p)
        if mv == "right": dx = -span * (1 - 2 * p)
        if mv == "up": dy = spanv * (1 - 2 * p)
        if mv == "down": dy = -spanv * (1 - 2 * p)
        rot = spec.get("rot", 0) * (p - 0.5) * 2
        M = cv2.getRotationMatrix2D((iw / 2, ih / 2), rot, scale)
        M[0, 2] += W / 2 - iw / 2 + dx; M[1, 2] += H / 2 - ih / 2 + dy
        out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if spec.get("blur"): k = int(spec["blur"]) * 2 + 1; out = cv2.GaussianBlur(out, (k, k), 0)
        if spec.get("dim"): out = cv2.convertScaleAbs(out, alpha=1 - spec["dim"])
        return out

# ---------------- post ----------------
def make_post(W, H, grain, vignette):
    rnd = np.random.default_rng(1); noise = []
    for _ in range(6):
        n = rnd.normal(0, 1, (H // 2, W // 2)).astype(np.float32); n = cv2.resize(n, (W, H))
        n = (n * grain * 255)
        p_, m_ = np.clip(n, 0, 255).astype(np.uint8), np.clip(-n, 0, 255).astype(np.uint8)
        noise.append((cv2.merge([p_, p_, p_]), cv2.merge([m_, m_, m_])))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 1 - vignette * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1) ** 1.3
    return noise, cv2.merge([v, v, v])

def transition(kind, prev, cur, p, W):
    if prev is None or kind == "cut" or p >= 1: return cur
    if kind == "whip":
        e = e_inout(p); off = int(W * e)
        out = np.zeros_like(cur); out[:, :W - off] = prev[:, off:]; out[:, W - off:] = cur[:, :off]
        k = int(1 + 160 * math.sin(math.pi * p)); return cv2.blur(out, (k, 1)) if k > 2 else out
    if kind == "flash":
        a = (1 - p) ** 2; return cv2.addWeighted(cur, 1 - a * 0.9, np.full_like(cur, 255), a * 0.9, 0)
    if kind == "zoom":
        z = 1 + 0.3 * (1 - e_out(p)); M = cv2.getRotationMatrix2D((W / 2, cur.shape[0] / 2), 0, z)
        o = cv2.warpAffine(cur, M, (W, cur.shape[0]), borderMode=cv2.BORDER_REFLECT); k = int(30 * (1 - p)) * 2 + 1
        return cv2.GaussianBlur(o, (k, k), 0) if k > 2 else o
    if kind in ("blur", "fade"):
        k = int(40 * math.sin(math.pi * p * 0.5 + math.pi / 2)) * 2 + 1 if kind == "blur" else 1
        mix = cv2.addWeighted(prev, 1 - e_inout(p), cur, e_inout(p), 0); return cv2.GaussianBlur(mix, (k, k), 0) if k > 2 else mix
    return cur

# ---------------- audio ----------------
def _load(path, sr=48000, lufs=None):
    af = ["-af", "loudnorm=I=%s:TP=-1.5:LRA=11" % lufs] if lufs is not None else []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *af, "-f", "f32le", "-ac", "2", "-ar", str(sr), "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()

def mix_audio(plan, voice_path, base, dur, sr=48000):
    """voice + quiet music bed (looped) + synthesized sub-bass hits on given words -> wav"""
    v = _load(voice_path, sr, plan.get("voice_lufs", -14)); n = max(len(v), int(dur * sr)); out = np.zeros((n, 2), np.float32); out[:len(v)] += v
    if plan.get("music"):
        m = _load(os.path.join(base, plan["music"]), sr, plan.get("music_lufs", -14))
        if len(m):
            m = np.tile(m, (n // len(m) + 1, 1))[:n] * (10 ** (plan.get("music_db", -24) / 20))
            fade = int(sr * 1.0); m[-fade:] *= np.linspace(1, 0, fade)[:, None]
            out += m
    for h in plan.get("hits", []):
        t0 = int(T(h) * sr); L = int(0.9 * sr); tt = np.arange(L) / sr
        f = 38 + 70 * np.exp(-tt * 18)                                   # pitch drop 108 -> 38 Hz
        boom = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 4.5) * (10 ** (plan.get("hit_db", -6) / 20))
        boom[:200] *= np.linspace(0, 1, 200)
        e = min(n, t0 + L); out[t0:e] += boom[:e - t0, None]
    peak = np.abs(out).max()
    if peak > 0.98: out *= 0.98 / peak
    p = os.path.join(base, "_mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(sr), "-ac", "2", "-i", "-", p], input=out.tobytes())
    return p

# ---------------- main ----------------
BASE = "."
def main():
    global WORDS, BASE
    ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("-o", "--out")
    ap.add_argument("--alpha", action="store_true", help="overlays only, transparent ProRes 4444 .mov")
    ap.add_argument("--preview", action="store_true", help="half resolution, fast")
    ap.add_argument("--guides", action="store_true", help="tint Instagram blind zones pink (for checking only)")
    ap.add_argument("--from", dest="t_from", type=float, default=0); ap.add_argument("--to", dest="t_to", type=float)
    a = ap.parse_args()
    plan = json.load(open(a.plan)); base = BASE = os.path.dirname(os.path.abspath(a.plan))
    if plan.get("words"): WORDS = json.load(open(os.path.join(base, plan["words"])))
    W, H = plan.get("size", [1080, 1920]); fps = plan.get("fps", 30)
    if a.preview: W, H = W // 2, H // 2
    if plan.get("accent"): COLORS["accent"] = plan["accent"]
    audio = os.path.join(base, plan["audio"]) if plan.get("audio") else None
    dur = plan.get("duration")
    if not dur and audio:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio], capture_output=True, text=True).stdout)
    scenes = plan["scenes"]
    for i, s in enumerate(scenes):
        s["_s0"] = T(s["start"]); s["_s1"] = T(scenes[i + 1]["start"]) if i + 1 < len(scenes) else (T(s["end"]) if "end" in s else dur)
    dur = dur or scenes[-1]["_s1"]
    t_to = a.t_to or dur
    out = a.out or os.path.join(base, "overlay.mov" if a.alpha else "out.mp4")
    noise, vig = make_post(W, H, plan.get("grain", 0.035), plan.get("vignette", 0.35))
    if a.alpha:
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
               "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", out]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
        if audio: cmd += ["-ss", str(a.t_from), "-t", str(t_to - a.t_from), "-i", audio]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "14M", "-bufsize", "28M", "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
        if audio: cmd += ["-c:a", "aac", "-b:a", "192k", "-shortest"]
        cmd += [out]
    if audio and not a.alpha and (plan.get("music") or plan.get("hits")):
        audio = mix_audio(plan, audio, base, dur)
        ai = cmd.index("-i", cmd.index("-i") + 1) + 1; cmd[ai] = audio
    pipe = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    bgs = {}; prev_last = None; cur_scene = -1; last_frame = None
    n0, n1 = int(a.t_from * fps), int(t_to * fps)
    for fi in range(n0, n1):
        t = fi / fps
        si = max(i for i, s in enumerate(scenes) if s["_s0"] <= t + 1e-6) if t >= scenes[0]["_s0"] else 0
        sc = scenes[si]
        if si != cur_scene:
            prev_last = last_frame; cur_scene = si
            for k in list(bgs):
                if k < si - 1: bgs.pop(k)
        lt = t - sc["_s0"]
        if a.alpha:
            frame = np.zeros((H, W, 4), np.uint8)
        else:
            if si not in bgs: bgs[si] = Background(sc.get("bg", {"type": "color", "color": "#1A1A1A"}), W, H, sc["_s1"] - sc["_s0"], base)
            punch = sum(0.04 * max(0, 1 - (t - T(pt)) / 0.25) for pt in sc.get("punch", []) if t >= T(pt))
            frame = bgs[si].frame(lt, punch)
        cx = Ctx(frame, t, W, H, sc["_s0"], sc["_s1"])
        for ii, it in enumerate(sc.get("items", [])):
            ITEMS[it["kind"]](cx, it, si * 100 + ii)
        gx = Ctx(frame, t, W, H, 0.0, dur)
        for ii, it in enumerate(plan.get("global", [])):   # items over the whole video, e.g. captions
            ITEMS[it["kind"]](gx, it, 90000 + ii)
        if not a.alpha:
            tr = sc.get("transition", "whip" if si else "cut"); td = sc.get("tdur", 0.22)
            if lt < td and si > 0: frame = transition(tr, prev_last, frame, lt / td, W)
            last_frame = frame.copy()
            if plan.get("vignette", 0.35) > 0: frame = (frame.astype(np.float32) * vig).astype(np.uint8)
            if plan.get("grain", 0.035) > 0:
                npos, nneg = noise[fi % len(noise)]; frame = cv2.subtract(cv2.add(frame, npos), nneg)
        if a.guides and not a.alpha: frame = draw_guides(frame, W, H)
        pipe.stdin.write(frame.tobytes())
        if fi % (fps * 5) == 0: print(f"  {t:5.1f}s / {t_to:.1f}s", flush=True)
    pipe.stdin.close(); pipe.wait(); print("wrote", out)

if __name__ == "__main__":
    main()
```