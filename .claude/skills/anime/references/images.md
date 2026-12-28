# Промпты картинок-референсов

Нужен сервис, где можно загрузить 2-3 картинки. Порядок загрузки писать прямо над промптом.

**Образец рисовки - `stil`** (рыжий бородач: два лица и кулак, три кусочка в одной картинке). Владелица проверила: по нему
портреты выходят лучше всего, по готовому Роналду хуже. Это чужой рисунок из Reel DhQQfzbO6W0, а репозиторий открытый, поэтому
в git его НЕ класть. Просить у владелицы (она хранит его у себя, IMG_9843) или вырезать заново из Reel (`yt-dlp`).
**Новому человеку** давать наш образец `assets/stil_nash.jpg` (два лица и кулак из портретов, сделанных по `stil`): его можно передавать.
С ним ещё не генерировали; в промпте вместо `red hair, beard` писать `Do not copy its people, faces or hair`. У кого есть `stil`, берёт его.
**Последний и самый анимешный результат** (владелица довольна) - промпт `scripts/anime_dnevnik/image_dorabotka.txt`: сначала портрет по шаблону ниже,
потом второй проход этим промптом. Готовый вид: `scripts/anime_dnevnik/sherkhan_anime.jpg`, `samira_anime.jpg`.
Готовых героев (`assets/ronaldo_anime.jpg`, `father_anime.jpg`) грузить третьей картинкой - чтобы второй персонаж был из того же мультфильма.

## Как устроена рисовка (это и описывать словами)
- линии тонкие, тёмно-коричневые, не чёрные; без штриховки;
- кожа: светлая основа + **одна** тень с резким краем, больше ничего;
- глаза узкие, полуприкрытые, жирная линия верхнего века, янтарно-карие; не круглые «мультяшные»;
- нос: одна тонкая линия и резкая тень сбоку; рот одной линией; брови плоской плашкой;
- волосы несколькими крупными острыми прядями; борода одной массой с зубчатым краем;
- одежда с малым числом складок; мягкое свечение вокруг силуэта; фон тёмный, живописный, размытый.

## Шаблон (проверенный): образец рисовки + фото человека
Загрузить: 1) `stil`, 2) чёткое фото человека, лучше в три четверти, в нужной одежде, без рекламы букмекеров.
Для второго персонажа 3) уже готовый первый. Заполнить всё в {скобках}. Правила рисовки не трогать.

```
Image 1 = drawing style reference only: three small samples of the same anime. Take from it only the thin brown line art, flat two-tone skin and the construction of eyes, nose and shadows. Do not copy its person, red hair, beard, age or face shape. Image 2 = the person to draw. Do not trace the photo, redraw {him/her} from scratch by the drawing rules of image 1. {Image 3 = another character from the same anime: match its line weight, colors and level of detail exactly, do not copy his face or clothes.} Draw one single picture, no panels.
2D TV anime portrait from the chest up, three-quarter view, {calm determined look / warm gentle look, slight smile}, mouth closed.
{Him/Her}: {who, age, face shape}, {eyebrows} as flat shapes, narrow {color} eyes with heavy upper lid line, {nose} made of one thin line and one hard side shadow, mouth as one simple line, {hair} as a few big sharp clumps with light streaks, {clean-shaven / beard as one flat mass with a jagged edge}. {Clothes: colors, crest}, drawn with few folds.
Skin: {light tan} base plus one reddish-brown shadow with a hard edge, nothing else. Soft {golden} glow around the silhouette.
Background: {dark navy / dark amber sunset}, painted texture, blurred.
No thick black outlines, no hatching, no skin gradients, no sweat, no comic or video game look, {no beard,} no text. Vertical 9:16.
```

- Мужчине без бороды и женщине обязательно писать `no beard`, женщине ещё `no masculine features`, `small short nose`:
  иначе образец может передать своё лицо.
- Тёмные глаза: `dark brown eyes, lighter brown lower half of the iris and one small highlight`, чтобы взгляд был живой.
- Примеры: `scripts/anime_dnevnik/image_sherkhan.txt`, `image_samira.txt`; Роналду и отец - по той же формуле.

## Если рисовка хорошая, а человек не похож
Общие слова («almond eyes, full lips») дают среднее лицо. Второй заход: 1) готовая аниме-картинка (стиль, поза, одежда - оставить),
2) крупное фото лица, и по пунктам FACE / EYES / EYEBROWS / NOSE / LIPS / HAIR / DETAILS: что именно у ЭТОГО человека и чего быть не должно
(«no long sharp European nose»). Назвать самую узнаваемую черту (`his most important feature`), добавить родинки, форму ушей, укладку.
Пример - `scripts/anime_dnevnik/image_sherkhan.txt` (сработало с первого раза: Шерхан стал
узнаваем). Если после этого осталась мелочь (длина лица, высота бровей) - поправить бесплатно плавным сдвигом пикселей, не генерируя снова.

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

**Когда второй проход не помогает** (Самира, 2026-12): если картинкой 1 стоит рисунок с неверными пропорциями, генератор держится
за них и меняет только мелочи (цвет волос, нос). Тогда начинать заново: картинка 1 = фото (основа, пропорции лица),
картинка 2 = рыжий образец стиля. Готового героя третьей картинкой не ставить (решение владелицы). Перед описанием лица измерить пропорции по фото
(расстояние и размер глаз к ширине лица, высота лба), а не писать на глаз. Лучшее фото - лицо открыто, волосы убраны, ровный свет.

**Если просят «меньше реализма, больше аниме»:** не загружать ни фото, ни прошлый портрет - генератор их только подправляет, даже когда
они стоят второй картинкой (Самира, пробы 1-2). Загрузить один образец стиля, героя описать словами: 3-4 отличительные черты
(брови, губы, причёска, предмет), остальное упростить. **Проверено: сработало с первого раза**
(промпт `scripts/anime_dnevnik/image_samira_volosy.txt`). Сходство потом довести бесплатно сдвигом пикселей: цвет глаз, линия волос, губы.

**«Лицо другой формы» - бесплатно:** совместить фото с рисунком по зрачкам, сравнить контур, сдвинуть точки контура (thin plate spline) примерно
на половину разницы. На всю разницу нельзя: рисунок становится тяжёлым и старше. Шею двигать вместе с челюстью, иначе линия ломается.

**«Недостаточно анимешно»:** готовый портрет второй картинкой, рыжий образец первой, промпт `scripts/anime_dnevnik/image_dorabotka.txt`
(нарисовать заново новым кадром, что оставить / что взять из образца, живая поза с рукой). Сработало с первого раза на обоих героях.
