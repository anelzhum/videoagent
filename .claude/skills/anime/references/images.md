# Промпты картинок-референсов

Нужен сервис, где можно загрузить 2-3 картинки. Порядок загрузки писать прямо над промптом.
Наш образец стиля - `assets/ronaldo_anime.jpg` (мужчина, ночь) и `assets/father_anime.jpg` (старше, борода, закат).

## Как устроена рисовка (это и описывать словами)
- линии тонкие, тёмно-коричневые, не чёрные; без штриховки;
- кожа: светлая основа + **одна** тень с резким краем, больше ничего;
- глаза узкие, полуприкрытые, жирная линия верхнего века, янтарно-карие; не круглые «мультяшные»;
- нос: одна тонкая линия и резкая тень сбоку; рот одной линией; брови плоской плашкой;
- волосы несколькими крупными острыми прядями; борода одной массой с зубчатым краем;
- одежда с малым числом складок; мягкое свечение вокруг силуэта; фон тёмный, живописный, размытый.

## Шаблон (основной): наш герой + фото человека
Загрузить: 1) `assets/ronaldo_anime.jpg`, 2) чёткое фото человека, лицо видно, нужная форма или одежда.
Собран из промптов, по которым вышли Роналду и отец; в точно таком виде ещё не запускался,
поэтому первую картинку проверить особенно внимательно и, если нужно, поправить шаблон здесь.
Заполнить всё в {скобках}. Для женщины или ребёнка поменять описание, правила рисовки не трогать.

```
Image 1 = a character from an anime series: match its drawing style exactly (thin brown line art, flat two-tone skin, eye, nose and shadow construction, colors, level of detail). Do not copy his face, hair or clothes. Image 2 = the person to draw. Do not trace the photo, redraw {him/her} from scratch as a new character of the same series.
2D TV anime portrait from the chest up, three-quarter view, {calm determined look / warm gentle look, slight smile, mouth closed}.
{Him/Her}: {age}, {face shape}, {eyebrows} as flat shapes, narrow {brown-amber} eyes with heavy upper lid line, {nose} made of one thin line and one hard side shadow, mouth as one simple line, {hair: length, color} as a few big sharp clumps, {beard as one flat mass with a jagged edge / clean-shaven}. {Clothes exactly: colors, stripes, crest, lettering}, drawn with few folds.
Skin: {light tan} base plus one reddish-brown shadow with a hard edge, nothing else. Soft {golden} glow around the silhouette.
Background: {dark navy / dark amber sunset}, painted, blurred.
No thick black outlines, no hatching, no skin gradients, no deep wrinkles, no sweat, no comic or video game look, no text. Vertical 9:16.
```

## Пример, по которому получился Роналду
Образец 1 - вырезка лица из чужого аниме-ролика (`style reference only`), образец 2 - фото в форме.
Теперь чужая вырезка не нужна: её заменяет наш герой в шаблоне выше.

```
Image 1 = drawing style reference only: thin brown line art, flat two-tone skin, nose, eye and shadow construction. Do not copy its person, red hair or beard. Image 2 = the man to draw. Do not trace the photo, redraw him from scratch by the drawing rules of image 1.
2D TV anime portrait from the chest up, three-quarter view, calm determined look.
Him: clean-shaven, strong square jaw, slightly long face, thick straight black eyebrows as flat shapes, narrow brown-amber eyes with heavy upper lid line, long straight nose made of one thin line and one hard side shadow, mouth as one simple line, short black hair as a few big sharp clumps with light streaks, faded sides. Yellow Al-Nassr jersey with blue stripes, crest, KAFD, drawn with few folds.
Skin: light tan base plus one reddish-brown shadow with a hard edge, nothing else. Soft glow around the silhouette.
Background: dark navy painted texture, blurred.
No black thick outlines, no hatching, no skin gradients, no sweat, no comic or video game look, no text. Vertical 9:16.
```

## Слова, которые портят стиль
| не писать | что выходит | писать вместо |
|---|---|---|
| realistic proportions, exact likeness, deep wrinkles, seinen, bold black outlines | обводка фото, «GTA» | do not trace, redraw from scratch, thin brown lines |
| simplified, cute, glossy expressive eyes | мультяшно, круглые глаза | narrow eyes, heavy upper lid line |
| «измени стиль, позу оставь» по готовой картинке | почти ничего не меняется | новый кадр по фото и образцу |
| Redraw this photo (одна картинка, без образца) | стиль каждый раз другой | две картинки, первая - образец |

## Проверка картинки
1. Кожа в два тона, край тени резкий? Линии тонкие и коричневые?
2. Глаза узкие, человек узнаётся с первого взгляда, возраст верный?
3. Рядом с другим персонажем - один мультфильм? Склеить бок о бок и посмотреть.
4. Седина и борода переходят плавно, форма и цвета верные, лишнего текста нет?
Мелкая опечатка на гербе не страшна, в движении не видно. «Простоватый» ровный портрет - это нормально.
