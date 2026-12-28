# Промпт анимации (Seedance, reference-to-video)

Одна сцена = один промпт, 10-15 с, 4-7 планов. Рабочие примеры целиком:
`scripts/anime_ronaldo/prompt_A_start.txt` (спокойная сцена) и `prompt_B_goal.txt` (экшен).
В `prompt_B_goal.txt` одно место ошибочное: `over the wall of dark silhouettes` дало толпу у ворот, при копировании заменить.
`prompt_video_draft1/2.txt` - ранние варианты, из второго вышла только сцена с отцом. Как образец не брать.

Картинки по порядку: персонажи, потом кадр-образец стиля (`assets/style_scene.jpg`), потом кадр-образец света
(`assets/style_night.jpg` или кадр из прошлой сцены). Голоса: `assets/voice_hero.mp3`, `assets/voice_father.mp3` -
голоса героев «Мотылька»; для других персонажей взять их первую удачную сцену.

## Шаблон

```
Create a {11}-second vertical 9:16 {opening / climax} scene of a hand-drawn Japanese 2D {sports} anime film.
@Image1 = {HERO, age, who}. Use it only for character design: same face, hair, {clothes}, logos. @Image2 = drawing style and mood of the same film: match its line art, flat two-tone cel shading and painted background. Do not copy its pose or {sunset}. @Image3 = the same {place}, light and colors as in this scene. Do not copy its composition.

ANIMATION. Real Japanese TV anime, LIMITED ANIMATION: about 8 drawings per second, animated on threes. A clear drawn pose is held still, then snaps to the next drawing. While he talks only the mouth, eyelids, hair tips and {rain} move, the body is a held drawing. The camera does the work: slow pans and push-ins over the painted artwork, parallax layers. Never the continuous smooth motion of a filmed actor, 3D model or motion capture. Hand-painted backgrounds with brush strokes.

LOOK. {Night stadium, rain, almost black deep navy-teal, strong floodlight from behind}, half of the face in deep flat shadow, thin clean light line on the edge of the figure. No glowing halo around the body, no light ribbons, no sparkles, no lens flares.

{ACTION RULE. No long running shots. The action is a fast montage of powerful drawn key poses, inserts and impact frames, like the best shonen anime: extreme angles, strong perspective, background replaced by black and white speed lines at the peak.}

STORY. {2-3 простых предложения: где мы, что чувствует герой, что меняется.}

Exactly {4} shots, hard cuts, {calm rhythm}:
1) 0-{4.5}s. {План и ракурс}, {что делает}, {лицо и дыхание}. He speaks at once, {tired and bitter}. {HERO}: 「{реплика}」
2) {4.5}-{6.5}s. {...}
...

VOICES: native Japanese anime actors, each line once, exactly as written. {HERO} has exactly the voice of @Audio1. {FATHER} has exactly the voice of @Audio2{, he is never visible}.
MUSIC: {по секундам: тихо - нарастание - тишина перед пиком - пик - пианино}.
SOUND: {rain, breathing, wet steps}.
AVOID: subtitles, text, watermarks, tournament logos, other people in close view, glitter, floating sparkles, energy aura, smooth live-action motion, rotoscope, motion blur, 3D, photorealism, changing face, extra limbs, {two balls}, thick outlines, hatching on skin, skin gradients, comic or video game look.
```

Блок ACTION RULE - только для экшена. Блок ANIMATION из шаблона - для тихих сцен. Владелица сочла его слишком неподвижным
в любовной истории («Дневник», сцена A): там брать блок «пружина» из `scripts/anime_dnevnik/prompt_A_diary.txt` и приёмы из `romance.md`
(платная проверка нового блока ещё впереди).

## Правила планов
- Время идёт без дыр и сходится с длиной ролика. Спокойный план 2-4,5 с, вставка 0,8-1,5 с.
- Одна реплика на план. Длина: около 7 слогов каны в секунду + пауза до и после. 「あと少しで、千ゴールなのに…脚が動かない」 - 4,5 с.
- В каждом плане: крупность, ракурс, одно действие, что с лицом, что делает камера. Не «грустит», а «lips tremble,
  he lowers his eyes, a single tear».
- Люди: точно сколько и где. Для штрафного: `four defenders in a line far away, small`, а не `wall of silhouettes`.
- Удар по мячу: тишина → мяч гнётся → вспышки по несколько кадров (белый рисунок на чёрном, тушь на белом, золотые лучи,
  белый) → сетка, свет трибун.
- Символ виден заранее: `far away, high in the dark sky appears, slowly flies down in a long curved path`.
- Камера: `every shot is a painted layout with a locked camera`, в AVOID `camera pulling back, zoom out, dolly, parallax depth` (подробно `shots.md`).
- Стык сцен: закончить белой вспышкой или жёстким переходом, чтобы склейка не была видна.

## Что ломало прошлые попытки
| было | стало |
|---|---|
| fluid sakuga, плавный наезд → «как снято» | limited animation, held drawings |
| gold aura, light trail, sparkles → дёшево, не аниме | запрет в LOOK и AVOID |
| герой лежит на траве, ползёт | идёт устало, стоит, дышит |
| мотылёк возник в кадре | летит издалека по дуге |
| 9 планов на 20 с → всё сжато | сцены по 11 с, 4-7 планов |
| толпа перед воротами | точное число людей; лишнее вырезать монтажом |
| две сцены с разным светом | кадр прошлой сцены как @Image3 |
