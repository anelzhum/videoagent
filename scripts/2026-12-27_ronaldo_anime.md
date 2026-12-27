# Аниме-ролик «Мотылёк» (Роналду и отец), 9:16, ~17 с

Заголовок: «Папа не увидел ни одного его Золотого мяча». В описании: «фанатская история».
Стиль: 2D спортивное аниме. Настоящее - синяя ночь, дождь; папа - золотой закат на Мадейре.
Роналду - взрослый, жёлтая форма с синими шортами, номер 7, без гербов и спонсоров.
Отец - ~50 лет, тёмные волосы с сединой, бородка, клетчатая рубашка.
Образец стиля: https://vt.tiktok.com/ZStRv64Ys/

| кадр | что видно | кто | японский | по-русски |
|---|---|---|---|---|
| 1 | снизу: ноги останавливаются, капли зависают; лицо, тяжёлое дыхание | Роналду (мысленно) | もう…脚が動かない | Всё... ноги не идут |
| 2 | макро: мотылёк садится на нос, в зрачке закат, звук пропадает | папа (за кадром) | 止まるのか、クリス | Останавливаешься, Криш? |
| 3 | взрослый Роналду поднимает глаза, стадион растворяется в закат, папа улыбается | Роналду | 父さん…？ | Папа?.. |
| 4 | крупно: дрожащие губы, слеза | Роналду | 父さんは見られなかった…僕が成し遂げたことを、何ひとつ | Ты не увидел... ничего из того, чего я добился |
| 5 | рука отца на плече; в глазах отца кубки и голы | папа | 全部見ていたよ。行け！ | Я видел всё. Бей! |
| 6 | облёт, синяя и золотая аура, удар, счётчик 999 → 1000 | - | - | рёв трибун |
| 7 | сверху: палец в небо, мотылёк улетает | Роналду (шёпотом) | 父さんに | Это тебе, папа |

Музыка: тихое пианино, на ударе оркестр, в конце пианино.

## Портреты (фото -> аниме, mcp-tools/FLUX.1-Kontext-Dev)
Роналду, фото: https://thumb.wikimedia.org/wikipedia/commons/thumb/2/26/Cristiano_Ronaldo_Croatia_v_Portugal_2_July_2026-075_%28cropped%29.jpg/960px-Cristiano_Ronaldo_Croatia_v_Portugal_2_July_2026-075_%28cropped%29.jpg
Отец, фото (Record): https://cdn.record.pt/images/2007-12/img_1200x721uu2007-12-11-15-50-42-58491.jpg

Роналду: Redraw this man as a 2D sports anime character, cel shading, sharp clean lines, expressive eyes. Keep his face shape, eyebrows and hairstyle. Plain bright yellow football jersey with dark blue trim and a dark blue number 7, dark blue shorts, no logos, no badge, no sponsor, no text, no armband. Night stadium, rain, floodlights. Vertical 9:16.

Отец: Redraw this man as a 2D anime character, cel shading, sharp clean lines. Keep his face, short greying dark hair, grey goatee and plaid shirt. Remove the blue jersey, all logos and text. Waist-up, gentle warm smile, golden sunset over the ocean in Madeira. Vertical 9:16.

## Состояние (2026-12-27)
Сюжет одобрен. Картинок ещё нет: в Hugging Face был отключён запуск Spaces (gradio=none), на vidIQ 4 кредита.
Дальше: портреты -> одобрение -> кадры -> сборка (бесплатно: кадры с движением камеры) и японские голоса.

Повторная попытка (2026-12-27): портреты не сгенерированы.
- Коннектор Hugging Face: `invoke` отключён (`gradio=none`), `view_parameters` работает.
- Прямой вызов Space из контейнера без токена (mcp-tools и black-forest-labs): пустая ошибка даже на тестовой
  картинке. Вероятно, нужен вход (квота ZeroGPU) - не подтверждено.
- Оба исходных фото скачиваются. Фото отца - статья Record 2007 г. (он умер в 2005, значит снимок архивный);
  на вид это человек с майкой клуба Андоринья, подпись под самим фото не проверена.

Портрет Роналду готов (2026-12-27): `scripts/anime_ronaldo/ronaldo.jpg`. Делала владелица сама по фото в форме
Аль-Насра (герб и логотипы оставить - её решение, вместо «no logos» выше); герб и нашивка перенесены из фото.
Стиль портрета - образец для отца и кадров. Дальше: портрет отца.
Портрет отца готов: `scripts/anime_ronaldo/father.jpg`. Оба вместе (для кадров 3 и 5): `pair.jpg`.

## Промпты кадров (грузить портрет или pair.jpg)
1 (ronaldo): Same anime style and character. Low angle from the grass: his legs stop, raindrops frozen in the air, tired face above, heavy breathing. Keep jersey and logos unchanged. Night stadium. Vertical 9:16.
2 (ronaldo): Same anime style and character. Extreme close-up of his face, a small white moth landing on his nose, golden sunset reflected in his brown eye, rain stopped. Vertical 9:16.
3 (pair): Same anime style, same two characters. The man in yellow jersey in the foreground raises his eyes in surprise; the stadium dissolves into a golden Madeira sunset; the bearded man in plaid shirt stands behind, smiling gently. One single scene. Vertical 9:16.
4 (ronaldo): Same anime style and character. Close-up: trembling lips, one tear on his cheek, wet eyes, warm golden light. Vertical 9:16.
5 (pair): Same anime style, same two characters. The bearded man in plaid shirt puts his hand on the shoulder of the man in yellow jersey; close-up, small golden cups and footballs reflected in the bearded man's eyes. One single scene, golden sunset. Vertical 9:16.
6 (ronaldo): Same anime style and character. Dynamic shot from the side: powerful kick of a football, blue and gold energy aura, speed lines, night stadium, rain exploding. Keep jersey and logos unchanged. No text. Vertical 9:16.
7 (ronaldo): Same anime style and character. View from above: he stands on the grass, index finger pointing to the sky, looking up, a small white moth flying away upward. Rain stopping. Vertical 9:16.

Счётчик 999 -> 1000 добавить при сборке, не в картинке.

## Промпты видео (2 части; картинка 1 - ronaldo.jpg, картинка 2 - father.jpg)

Общее начало (в каждой части):
2D Japanese sports anime, cel shading, clean line art, vertical 9:16. Two characters only. SON = reference image 1: short dark hair, yellow jersey with blue trim, same logos, blue shorts. FATHER = reference image 2: curly grey-black hair, goatee, plaid shirt, gold chain. Keep both faces, clothes and art style identical in every shot. No subtitles, no on-screen text, no background music, only voices and sound effects. Present = blue rainy night stadium. Memory = golden sunset over the ocean in Madeira.

Часть 1 (9 с):
0-2s: low angle, SON's legs stop, raindrops freeze in the air, heavy breathing. SON thinks: 「もう…脚が動かない」
2-4s: extreme close-up, a small white moth lands on his nose, sunset reflects in his eye, all sound disappears. FATHER off-screen: 「止まるのか、クリス」
4-6s: SON raises his eyes, the stadium dissolves into golden sunset, FATHER stands there smiling. SON: 「父さん…？」
6-9s: close-up of SON, trembling lips, one tear. SON: 「父さんは見られなかった…僕が成し遂げたことを、何ひとつ」

Часть 2 (8 с):
0-3s: FATHER puts his hand on SON's shoulder; in FATHER's eyes small golden cups and goals reflect. FATHER: 「全部見ていたよ。行け！」
3-6s: back to the rainy stadium, camera orbits SON, blue and gold aura, powerful kick, the ball hits the net, crowd roars.
6-8s: view from above, SON points to the sky, the white moth flies away. SON whispers: 「父さんに」

## Полный промпт на 20 с (по референсу: там Seedance 2.5, короткие планы, макро глаз, аура, молнии)

```
Premium cinematic sports anime, theatrical film quality, 20 seconds, vertical 9:16 full frame. Image 1 = SON, image 2 = FATHER. Keep their faces, hair, clothes and line art identical in every shot.
STYLE: sharp detailed line art, rich cel shading with hard shadows, dramatic rim light, glowing eyes, speed lines, impact frames, deep depth of field, dynamic camera, fluid animation, slow motion on key moments, fast clean cuts.
SHOTS:
0-1.5s: high wide shot, rainy night stadium, floodlights flaring, SON alone, bent over, hands on knees.
1.5-3s: ground-level macro, his trembling legs stop, splash in slow motion. SON (inner voice): 「もう…脚が動かない」
3-4.5s: macro, a glowing white moth lands on his nose, raindrops freeze in mid-air, total silence.
4.5-6s: extreme close-up of his brown eye, a golden sunset spreads inside the iris. FATHER (off-screen): 「止まるのか、クリス」
6-8s: the stadium shatters into particles of light, Madeira cliffs and golden ocean, camera pushes toward FATHER, backlit, turning and smiling.
8-9s: SON's eyes widen, wind moves his hair. 「父さん…？」
9-13s: slow push-in, lips trembling, one tear falls. 「父さんは見られなかった…僕が成し遂げたことを、何ひとつ」
13-15s: FATHER grips SON's shoulder; macro of FATHER's eye reflecting golden cups and goals. 「全部見ていたよ」
15-16s: FATHER close-up, fierce warm smile: 「行け！」 Hard cut back to rain, SON's eyes ignite with blue light.
16-17s: 360 orbit around SON, blue and gold aura erupting.
17-18.5s: low-angle macro kick, lightning around boot and ball, impact frame, the ball tears into the net, crowd explodes.
18.5-20s: top-down shot rising, SON points to the sky, the moth flies up into golden light. SON (whisper): 「父さんに」
AVOID: subtitles, text, numbers, watermarks, tournament logos, extra main characters, distorted faces or hands, 3D look, photorealism, flat cheap animation. No music, only voices and sound effects.
```

## Рабочий промпт (8 планов, 20 с, с музыкой и японской озвучкой) - использовать этот

```
Create one 20-second vertical 9:16 video in premium cinematic sports anime style, theatrical film quality. Image 1 = SON. Image 2 = FATHER. Only these two characters. Keep their faces, hair, clothes and line art identical in every shot.
STYLE: sharp detailed line art, rich cel shading, dramatic rim light, expressive glowing eyes, fluid animation, speed lines, fast clean cuts.
Exactly 8 shots, in this order:
1) 0-3s. Rainy night stadium. Low angle: SON stops running, bends over, hands on knees, breathing hard. SON's inner voice: 「もう…脚が動かない」
2) 3-5.5s. Extreme close-up: a glowing white moth lands on his nose, rain freezes in the air, a golden sunset appears in his brown eye. FATHER off-screen: 「止まるのか、クリス」
3) 5.5-8s. The stadium dissolves into light: golden sunset over the Madeira ocean. FATHER, backlit, turns and smiles. SON, surprised: 「父さん…？」
4) 8-13s. Slow push-in on SON's face: trembling lips, one tear. SON: 「父さんは見られなかった…僕が成し遂げたことを、何ひとつ」
5) 13-15.5s. FATHER puts his hand on SON's shoulder, looks into his eyes. FATHER: 「全部見ていたよ。行け！」
6) 15.5-17s. Back to the rainy stadium: SON's eyes ignite, blue and gold aura erupts.
7) 17-18.5s. Low-angle powerful kick, lightning around the ball, the ball tears into the net, crowd roars.
8) 18.5-20s. Top-down view: SON points to the sky, the white moth flies up. SON whispers: 「父さんに」
VOICES: native Japanese anime voice acting, natural and emotional. SON: mature male voice, tired, then breaking, then determined. FATHER: deep, warm, calm male voice. Say each line once, exactly as written, with lip sync.
MUSIC: original emotional anime soundtrack. 0-8s soft sparse piano; 8-15s piano with gentle strings; 15.5-18.5s epic orchestra and drums, peak on the kick; 18.5-20s quiet piano. Music stays under the voices. Sound effects: rain, breathing, heartbeat, kick impact, crowd.
AVOID: subtitles, on-screen text, numbers, watermarks, tournament logos, extra main characters, distorted faces or hands, 3D, photorealism.
```

## ИТОГОВЫЙ промпт (9 планов, 20 с) - использовать этот, прошлые устарели
Приёмы взяты из Reel DhQQfzbO6W0 (разбор через vidIQ: 49 планов за 53 с, средний план ~1,1 с): соперник давит в первом
кадре, фразы по 2-5 слов, ч/б манга-кадр на ударе, герой отвечает спокойно, тишина перед пиком, предмет-символ в финале
(там ключи, у нас мотылёк), уход в белое. Религиозный сюжет не берём, только приёмы.
Фразы: Тень «Всё кончено» - папа «Криш» - «Папа?..» - «Я ничего не успел тебе показать» - «Я всё видел. Давай» -
«Ещё нет» - «Ты видел, пап?»

```
Create one 20-second vertical 9:16 video: high-budget 2D sports anime, fluid sakuga animation. Image 1 = SON. Image 2 = FATHER. Keep their faces, hair, clothes, logos and line art identical in every shot. SHADOW = a huge silhouette made of black ink and rain, no face, only two white eyes.
THREE ART STYLES, switch exactly where stated:
A = modern 2D anime, cold blue rainy night stadium, hard shadows, rim light, volumetric floodlights.
B = warm hand-painted watercolor anime, golden sunset over the Madeira ocean, floating light particles.
C = black-and-white manga ink frame, rough hatching, radial speed lines, one gold accent.
Exactly 9 shots, hard cuts:
1) 0-2s, style A. Extreme low angle, wide lens, slow push-in. SON on one knee in the rain, exhausted. SHADOW towers behind him. SHADOW, slow and mocking: 「もう終わりだ」
2) 2-5s, style A. Macro. Raindrops freeze in mid-air, a glowing white moth lands on his nose, push into his brown eye, a golden sunset opens inside the iris. FATHER off-screen, softly: 「クリス」
3) 5-7.5s, style B. Wide shot. The stadium melts into watercolor sunset. FATHER stands backlit by the ocean, turns and smiles. SON: 「父さん…？」
4) 7.5-10.5s, style B. Close-up, very slow push-in. SON's lips tremble, one tear falls. SON, voice breaking: 「何ひとつ、見せられなかった」
5) 10.5-13s, style B. Two-shot, FATHER's hand on SON's shoulder, then his eyes with tiny golden cups and goals reflected. FATHER, warm: 「全部、見てたよ。行け」
6) 13-14.5s, style A. Smash cut, tilted low angle, fast orbit. SON stands up, eyes ignite blue, gold aura erupts, SHADOW recoils. SON, calm: 「まだだ」
7) 14.5-16.5s, style A into C. Ground-level side view, slow-motion swing of the leg, half a second of total silence, then the boot hits the ball: manga impact frame, SHADOW shatters into ink.
8) 16.5-18s, style A. Camera flies behind the ball with a golden trail, it tears into the net, crowd explodes, screen shake.
9) 18-20s, style A turning golden. High top-down crane up. Rain stops, light breaks through the clouds. SON points to the sky, the moth flies up from his finger. SON whispers: 「見てたか、父さん」 Fade to white.
VOICES: native Japanese anime actors, lip sync, each line said once, exactly as written. SON: mature male. FATHER: deep, gentle. SHADOW: low, distorted.
MUSIC: original anime score. 0-2s dark low drone; 2-5s near silence, one piano note; 5-13s tender piano and strings; 13-16s taiko drums and brass rising; silence just before the kick; 16-18s full orchestra and choir; 18-20s solo piano. Voices always louder than music.
SOUND: rain, heartbeat, moth wings, waves, deep kick boom, net, crowd roar.
AVOID: subtitles, text, numbers, watermarks, tournament logos, changing faces, extra limbs, 3D look, photorealism, static frames.
```

Новый кадр Роналду: `scripts/anime_ronaldo/ronaldo_scene.jpg` (на колене, контровой свет) - эталон рисовки и первый
кадр видео. Урок: просьба «оставь позу и форму» ничего не меняет; для другого стиля просить НОВЫЙ кадр, портрет - только
для лица. Дальше: отец в такой же рисовке.

## ПРОМПТ ВИДЕО v3 - использовать этот (под новые кадры)
Картинки: 1 `ronaldo_scene.jpg`, 2 `father_scene.jpg` (свет поднят), 3 `ronaldo.jpg` (лицо).

```
Create one 20-second vertical 9:16 video: high-budget dramatic 2D anime film for adults, fluid sakuga animation.
Image 1 = SON on one knee in the rain: opening frame, kit and art style. Image 2 = FATHER: his look and the sunset scene. Image 3 = SON's face close-up: use it for his exact likeness. Keep faces, hair, clothes, logos and line art identical in every shot.
SHADOW = a huge silhouette of black ink and rain, no face, only two white eyes.
LOOK: dark scenes, muted colors, strong contrast, faces partly in shadow, bright rim light on silhouettes, exactly like images 1 and 2. NIGHT = cold blue rainy stadium from image 1. MEMORY = dark golden sunset over the Madeira ocean from image 2, floating embers. INK = black-and-white manga frame, rough hatching, radial speed lines, one gold accent.
Exactly 9 shots, hard cuts:
1) 0-2s NIGHT. Start on image 1, low angle, slow push-in. SHADOW rises behind SON and towers over him. SHADOW, slow and mocking: 「もう終わりだ」
2) 2-5s NIGHT. Macro. Raindrops freeze in mid-air, a glowing white moth lands on his nose, push into his brown eye, a golden sunset opens inside the iris. FATHER off-screen, softly: 「クリス」
3) 5-7.5s MEMORY. The rain turns into golden embers. FATHER stands against the low sun, reaches his hand to the camera, his stern face softens into a warm smile. SON: 「父さん…？」
4) 7.5-10.5s MEMORY. Close-up of SON in golden light, very slow push-in, lips tremble, one tear falls. SON, voice breaking: 「何ひとつ、見せられなかった」
5) 10.5-13s MEMORY. FATHER's hand lands on SON's shoulder, then FATHER's eyes, tiny golden cups and goals reflected. FATHER, warm: 「全部、見てたよ。行け」
6) 13-14.5s NIGHT. Smash cut, tilted low angle, fast orbit. SON stands up, eyes ignite blue, gold aura erupts, SHADOW recoils. SON, calm: 「まだだ」
7) 14.5-16.5s NIGHT into INK. Ground-level side view, slow-motion swing of the leg, half a second of total silence, the boot hits the ball: INK impact frame, SHADOW shatters.
8) 16.5-18s NIGHT. Camera flies behind the ball with a golden trail, it tears into the net, crowd explodes, screen shake.
9) 18-20s NIGHT turning gold. High top-down crane up. Rain stops, light breaks through the clouds. SON points to the sky, the moth flies up from his finger. SON whispers: 「見てたか、父さん」 Fade to white.
VOICES: native Japanese anime actors, lip sync, each line said once, exactly as written. SON: mature male. FATHER: deep, gentle. SHADOW: low, distorted.
MUSIC: original anime score. 0-2s dark drone; 2-5s near silence, one piano note; 5-13s tender piano and strings; 13-16s taiko and brass rising; silence just before the kick; 16-18s full orchestra and choir; 18-20s solo piano. Voices always louder than music.
SOUND: rain, heartbeat, moth wings, waves, deep kick boom, net, crowd roar.
AVOID: subtitles, text, numbers, watermarks, tournament logos, changing faces, extra limbs, cute cartoon look, flat even light, bright green grass, 3D, photorealism, static frames.
```

СТОП, v3 пока не запускать: владелица заметила, что кадры похожи на GTA, а не на аниме (толстый контур, штриховка,
градиенты на коже, пропорции и морщины с фото). Нужен новый дизайн лиц: тонкая линия, 2 плоских тона, нос одной линией,
волосы прядями. Делать «лист персонажа» (settei) со скриншотом Reel как образцом рисовки, потом обновить картинки для v3.

Рисовка референса (по скриншотам владелицы): вытянутое лицо, длинный прямой нос из одной тонкой линии и резкой тени сбоку,
полуприкрытые глаза с янтарной радужкой и жирной верхней линией, брови плоской плашкой, борода одной массой с зубчатым
краем, кожа - 2 ровных тона, линии тонкие коричневые, мягкое свечение. Образец для генератора: `work/style_ref.jpg` (не в git).

Роналду в верной рисовке: `scripts/anime_ronaldo/ronaldo_anime.jpg` (образец + фото, промпт «redraw from scratch»).
Теперь это эталон стиля. Дальше: отец в той же рисовке, потом промпт видео с этими двумя картинками.

## ПРОМПТ ВИДЕО v4 (финальный) - использовать этот
Картинки: 1 `ronaldo_anime.jpg`, 2 `father_anime.jpg` (седина добавлена). v3 и старые кадры не использовать.

```
Create one 20-second vertical 9:16 video: high-budget Japanese 2D TV anime, fluid hand-drawn sakuga animation.
Image 1 = SON, 41, footballer. Image 2 = FATHER, about fifty, grey beard. Use the images only for character design and drawing style: keep faces, hair, clothes, logos, thin brown line art and flat two-tone cel shading identical in every shot. Ignore their plain backgrounds and even light: light every shot dramatically, as described.
SHADOW = a huge silhouette of black ink and rain, no face, only two white eyes.
NIGHT = dark rainy stadium, cold navy and teal, one floodlight behind, characters in shadow with a glowing rim light. MEMORY = golden sunset over the Madeira ocean, painted amber sky, soft bloom, floating embers. INK = black-and-white manga frame, rough brush strokes, radial speed lines, one gold accent. Backgrounds are hand-painted.
Exactly 9 shots, hard cuts:
1) 0-2s NIGHT. Low angle, slow push-in: SON on one knee on wet grass, fist on the ground, head down, breathing hard. SHADOW rises behind him and towers over him. SHADOW, slow and mocking: 「もう終わりだ」
2) 2-5s NIGHT. Macro. Raindrops freeze in mid-air, a glowing white moth lands on his nose, push into his brown eye, a golden sunset opens inside the iris. FATHER off-screen, softly: 「クリス」
3) 5-7.5s MEMORY. Rain turns into golden embers. FATHER stands against the low sun, turns to the camera, smiles warmly and reaches out his hand. SON: 「父さん…？」
4) 7.5-10.5s MEMORY. Close-up of SON in golden light, very slow push-in, lips tremble, one tear falls. SON, voice breaking: 「何ひとつ、見せられなかった」
5) 10.5-13s MEMORY. FATHER's hand lands on SON's shoulder, then close-up of FATHER's eyes, tiny golden cups and goals reflected. FATHER, warm: 「全部、見てたよ。行け」
6) 13-14.5s NIGHT. Smash cut, tilted low angle, fast orbit. SON stands up, eyes ignite, gold aura erupts, SHADOW recoils. SON, calm: 「まだだ」
7) 14.5-16.5s NIGHT into INK. Ground-level side view, slow-motion swing of the leg, half a second of total silence, the boot hits the ball: INK impact frame, SHADOW shatters.
8) 16.5-18s NIGHT. Camera flies behind the ball with a golden trail, it tears into the net, crowd explodes, screen shake.
9) 18-20s NIGHT turning gold. High top-down crane up. Rain stops, light breaks through the clouds. SON points to the sky, the moth flies up from his finger. SON whispers: 「見てたか、父さん」 Fade to white.
VOICES: native Japanese anime actors, lip sync, each line said once, exactly as written. SON: mature male. FATHER: deep, gentle. SHADOW: low, distorted.
MUSIC: original anime score. 0-2s dark drone; 2-5s near silence, one piano note; 5-13s tender piano and strings; 13-16s taiko and brass rising; silence just before the kick; 16-18s full orchestra and choir; 18-20s solo piano. Voices always louder than music.
SOUND: rain, heartbeat, moth wings, waves, deep kick boom, net, crowd roar.
AVOID: subtitles, text, numbers, watermarks, tournament logos, changing faces, extra limbs, thick black outlines, hatching on skin, skin gradients, comic or video game look, 3D, photorealism, static frames.
```

## ПРОМПТ ВИДЕО v5 - использовать этот (v4 устарел)
Reel DhQQfzbO6W0 просмотрен целиком (скачался через yt-dlp). Что там делает картинку дорогой:
- мир почти чёрный сине-зелёный, у каждой силы один цвет (герой - золотой контур, враг - красный, смерть - зелёный);
- удар: тишина, деформация, затем за ~0,6 с вспышки: золотой контур на чёрном, чёрная тушь на белом, золотое кольцо, белый;
- взрыв с задержкой: сначала тонкая белая линия через весь зал, пауза, потом раскол и свет;
- масштаб: крошечный герой против гиганта, резко макро - общий; разговоры почти неподвижны, драка рваная;
- громче всего 40-45 с, финал тихий, уход в белое.
Субтитры при монтаже как там: мелко японский, ниже крупнее перевод (русский).
Картинки: 1 `ronaldo_anime.jpg`, 2 `father_anime.jpg`.

```
Create one 20-second vertical 9:16 video: high-budget Japanese 2D TV anime, fluid hand-drawn sakuga animation.
Image 1 = SON, 41, footballer. Image 2 = FATHER, about fifty, grey beard. Use images only for character design and drawing style: same faces, hair, clothes, logos, thin brown line art, flat two-tone cel shading in every shot. Ignore their plain backgrounds and even light.
COLOR RULE: the world is almost black, deep navy-teal, hand-painted. SON always has a thin glowing GOLD rim light. SHADOW is a giant of black ink with VIOLET burning edges and two white eyes. FATHER brings warm white-gold light. No other bright colors.
Exactly 9 shots, hard cuts:
1) 0-2.5s. Extreme wide shot: colossal dark stadium in rain, SON tiny in the center, on one knee, fist on the grass. SHADOW, tall as the stands, leans over him. Slow push-in. SHADOW, mocking: 「もう終わりだ」
2) 2.5-5s. Macro of SON's face. Raindrops freeze in mid-air, all sound dies, a glowing white moth lands on his nose, fast push into his brown eye, a glint, a golden sunset opens in the iris. FATHER off-screen, softly: 「クリス」
3) 5-7.5s. The darkness opens like a huge door: a golden beam with visible rays crosses the pitch, FATHER is a small silhouette inside it, behind him sunset over the Madeira ocean. Cut closer: he smiles and reaches out his hand. SON: 「父さん…？」
4) 7.5-10.5s. Close-up of SON, camera almost still, only wind in his hair, trembling lips, one falling tear, golden light on half of his face. SON, voice breaking: 「何ひとつ、見せられなかった」
5) 10.5-13s. Macro: FATHER's hand lands on SON's shoulder, a soft golden ring of light spreads from the touch. Close-up of FATHER, backlit by white-gold light, kind eyes. FATHER: 「全部、見てたよ。行け」
6) 13-14.5s. Back in the dark stadium, low angle. SON stands up slowly, gold rim blazing. Behind him SHADOW lunges with a giant hand; he does not look back. SON, calm: 「まだだ」
7) 14.5-16.5s. The kick, side view at ground level: leg swings with smear frames, boot touches the ball, total silence, the ball bends. Then impact flashes, a few frames each: gold line drawing on black; black ink drawing on white; gold ring with sparks; full white.
8) 16.5-18s. Extreme wide, still and silent: one thin white line of light crosses the whole stadium through SHADOW. Half a second of nothing. Then SHADOW splits in two and bursts into ink, the net explodes, golden light floods the stands, crowd roars.
9) 18-20s. Quiet. High wide shot: rain stops, light falls through the clouds on SON, small on the pitch, pointing to the sky, the white moth rises from his finger. SON whispers: 「見てたか、父さん」 Slow fade to white.
RHYTHM: talking shots calm and nearly still, action shots violent and short.
VOICES: native Japanese anime actors, lip sync, each line once, exactly as written. SON: mature male. FATHER: deep, gentle. SHADOW: low, distorted.
MUSIC: original score. 0-2.5s dark drone; 2.5-5s silence, one piano note; 5-13s tender piano and strings; 13-15s taiko and brass; silence on the ball touch; 17-18s loudest: orchestra and choir; 18-20s solo piano. Voices above music.
SOUND: rain, heartbeat, moth wings, waves, deep kick boom, crowd.
AVOID: subtitles, text, numbers, watermarks, tournament logos, changing faces, extra limbs, thick outlines, hatching on skin, skin gradients, comic or video game look, 3D, photorealism.
```

## ВИДЕО В ДВУХ ЧАСТЯХ по 15 с - рекомендовано (v5 на 20 с слишком плотный)
Часть 1 - картинки `ronaldo_anime.jpg` + `father_anime.jpg`:

```
Create one 15-second vertical 9:16 video: high-budget Japanese 2D TV anime, fluid hand-drawn animation.
Image 1 = SON, 41, footballer. Image 2 = FATHER, about fifty, grey beard. Use images only for character design and drawing style: same faces, hair, clothes, logos, thin brown line art, flat two-tone cel shading in every shot. Ignore their plain backgrounds and even light.
COLOR RULE: the world is almost black, deep navy-teal, hand-painted. SON always has a thin glowing GOLD rim light. SHADOW is a giant of black ink with VIOLET burning edges and two white eyes. FATHER brings warm white-gold light. No other bright colors.
Exactly 5 shots, hard cuts, calm rhythm:
1) 0-3s. Extreme wide shot: colossal dark stadium in rain, SON tiny in the center, on one knee, fist on the grass. SHADOW, tall as the stands, leans over him. Slow push-in. SHADOW, mocking: 「もう終わりだ」
2) 3-6s. Macro of SON's face. Raindrops freeze in mid-air, all sound dies, a glowing white moth lands on his nose, fast push into his brown eye, a golden sunset opens in the iris. FATHER off-screen, softly: 「クリス」
3) 6-9s. The darkness opens like a huge door: a golden beam with visible rays crosses the pitch, FATHER is a silhouette inside it, behind him sunset over the ocean. He steps closer, smiles and reaches out his hand. SON off-screen: 「父さん…？」
4) 9-12s. Close-up of SON, camera almost still, wind in his hair, trembling lips, one falling tear, golden light on half of his face. SON, voice breaking: 「何ひとつ、見せられなかった」
5) 12-15s. FATHER's hand lands on SON's shoulder, a soft golden ring of light spreads from the touch. Camera rises to FATHER's face, backlit, kind eyes. FATHER: 「全部、見てたよ。行け」
VOICES: native Japanese anime actors, lip sync, each line once, exactly as written. SON: mature male. FATHER: deep, gentle. SHADOW: low, distorted.
MUSIC: original score. 0-3s dark drone; 3-6s silence, one piano note; 6-15s tender piano and strings, quiet, under the voices.
SOUND: rain, heartbeat, moth wings, ocean waves.
AVOID: subtitles, text, numbers, watermarks, tournament logos, changing faces, extra limbs, thick outlines, hatching on skin, skin gradients, comic or video game look, 3D, photorealism.
```

Часть 2 - только `ronaldo_anime.jpg`:

```
Create one 15-second vertical 9:16 video: high-budget Japanese 2D TV anime, fluid hand-drawn sakuga action animation.
Image 1 = SON, 41, footballer. Use the image only for character design and drawing style: same face, hair, clothes, logos, thin brown line art, flat two-tone cel shading in every shot. Ignore its plain background and even light. He wears blue shorts, yellow socks, football boots.
COLOR RULE: the world is almost black, deep navy-teal, hand-painted. SON always has a thin glowing GOLD rim light. SHADOW is a giant of black ink with VIOLET burning edges and two white eyes. No other bright colors.
Exactly 6 shots, hard cuts:
1) 0-3s. Dark stadium in rain, low angle. SON rises from one knee, head up, gold rim blazing. Behind him SHADOW, tall as the stands, lunges with a giant hand; he does not look back. SON, calm: 「まだだ」
2) 3-5.5s. Side view at ground level: he runs up to the ball, wet grass flying, leg swings in slow motion with smear frames.
3) 5.5-7s. Macro: the boot touches the ball, total silence, the ball bends. Then impact flashes, a few frames each: gold line drawing on black; black ink drawing on white; gold ring with sparks; full white.
4) 7-9s. Extreme wide, still and silent: one thin white line of light crosses the whole stadium through SHADOW. Nothing moves.
5) 9-11.5s. SHADOW splits in two and bursts into black ink, the ball tears into the net, golden light floods the stands, the crowd roars, screen shake.
6) 11.5-15s. Quiet. High wide shot slowly rising: rain stops, light falls through the clouds on SON, he points to the sky, a glowing white moth rises from his finger. SON whispers: 「見てたか、父さん」 Slow fade to white.
VOICE: native Japanese anime actor, mature male, lip sync, each line once, exactly as written.
MUSIC: original score. 0-5.5s taiko drums and brass rising; 5.5-9s silence; 9-11.5s loudest: full orchestra and choir; 11.5-15s solo piano.
SOUND: rain, heartbeat, deep kick boom, ink burst, net, crowd.
AVOID: subtitles, text, numbers, watermarks, tournament logos, changing faces, extra limbs, two balls, thick outlines, hatching on skin, skin gradients, comic or video game look, 3D, photorealism.
```

## ПРОМПТ ВИДЕО v6 - использовать этот: 20 с одним роликом, 7 планов (решение владелицы)
Картинки: 1 `ronaldo_anime.jpg`, 2 `father_anime.jpg`. Перевод: Тень «Всё кончено» - «Криш» - «Папа... я ничего не успел
тебе показать» - «Я всё видел» - «Ты видел, пап?»

```
Create one 20-second vertical 9:16 video: high-budget Japanese 2D TV anime, fluid hand-drawn sakuga animation.
Image 1 = SON, 41, footballer. Image 2 = FATHER, about fifty, grey beard. Use images only for character design and drawing style: same faces, hair, clothes, logos, thin brown line art, flat two-tone cel shading in every shot. Ignore their plain backgrounds and even light.
COLOR RULE: the world is almost black, deep navy-teal, hand-painted. SON always has a thin glowing GOLD rim light. SHADOW is a giant of black ink with VIOLET burning edges and two white eyes. FATHER brings warm white-gold light. No other bright colors.
Exactly 7 shots, hard cuts:
1) 0-2.5s. Extreme wide shot: colossal dark stadium in rain, SON tiny in the center, on one knee. SHADOW, tall as the stands, leans over him. Slow push-in. SHADOW, mocking: 「終わりだ」
2) 2.5-7s. One continuous move. Macro of SON's face: raindrops freeze in mid-air, a glowing white moth lands on his nose, FATHER's voice, softly: 「クリス」. Camera flies into his brown eye and through the iris into a golden sunset over the ocean, where FATHER stands, turns, smiles and reaches out his hand.
3) 7-10s. Close-up of SON, camera almost still, wind in his hair, trembling lips, one falling tear, golden light on half of his face. SON, voice breaking: 「父さん…何も、見せられなかった」
4) 10-12.5s. FATHER's hand lands on SON's shoulder, a soft golden ring of light spreads from the touch, camera rises to FATHER's kind eyes. FATHER: 「全部、見てたよ」
5) 12.5-16s. Dark stadium, side view at ground level. SON, blazing gold, swings his leg in slow motion, boot touches the ball, total silence. Then impact flashes, a few frames each: gold line drawing on black; black ink drawing on white; full white.
6) 16-17.5s. Extreme wide: a white line of light cuts SHADOW in two, it bursts into black ink, the ball tears into the net, golden light floods the stands, crowd roars.
7) 17.5-20s. Quiet. High wide shot: rain stops, light falls through the clouds on SON, he points to the sky, the white moth rises from his finger. SON whispers: 「見てたか、父さん」 Fade to white.
VOICES: native Japanese anime actors, lip sync, each line once, exactly as written. SON: mature male. FATHER: deep, gentle. SHADOW: low, distorted.
MUSIC: original score. 0-2.5s dark drone; 2.5-12.5s tender piano, then strings; 12.5-15s taiko drums rising; silence on the ball touch; 16-17.5s loudest: orchestra and choir; 17.5-20s solo piano. Voices above music.
SOUND: rain, heartbeat, moth wings, waves, deep kick boom, crowd.
AVOID: subtitles, text, numbers, watermarks, tournament logos, changing faces, extra limbs, two balls, thick outlines, hatching on skin, skin gradients, comic or video game look, 3D, photorealism.
```

## Версия 2 после черновика 1 (правки владелицы)
Тень убрана (непонятна), папа не «плывёт», больше действия, Роналду говорит с первой секунды про 1000-й гол. 30 с, 9 планов, больше чувств, объятие; папа называет полное имя «Криштиану».
Промпт: `scripts/anime_ronaldo/prompt_video.txt`. Факт: на 23.12.2026 у Роналду 992 гола, поэтому «совсем чуть-чуть до тысячи».
Счётчик 999 -> 1000 не ставить. Субтитры:
1. あと少しで、千ゴールなのに…脚が動かない - До тысячи голов совсем чуть-чуть... а ноги не идут
2. もう諦めるのか、クリスティアーノ - Уже сдаёшься, Криштиану?
3. 父さん…？ - Папа?..
4. 会いたかった…何も、見せられなかった - Я так скучал... Я ничего не успел тебе показать
5. 全部、見てたよ - Я всё видел
6. さあ、走れ！ - А теперь беги!
7. 見てたか、父さん - Ты видел, пап?

## Казахские субтитры (правки владелицы внесены, ждём «да»)
1. Мың голға аз-ақ қалды... бірақ аяғым жүрмей тұр
2. Осымен берілесің бе, Криштиану?
3. Әке?..
4. Сізді қатты сағындым... Сізге ештеңе көрсетіп үлгермедім
5. Мен бәрін көрдім
6. Ал енді жүгір, балам!
7. Көрдіңіз бе, әкешім?
Заголовок: Әкесі оның бірде-бір «Алтын добын» көрмей кетті
