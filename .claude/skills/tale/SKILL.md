---
name: "tale"
description: "Вертикальные ролики 9:16 в фетровом стиле (ткань, строчки, мягкие тени, персонажи из простых фигур) с текстом по словам озвучки, полностью в коде. Используй для /tale и для историй, квизов «угадай футболиста», психологии."
---

# Tale: фетровые ролики в коде

Стиль «фетровая аппликация»: каждая деталь как вырезанный кусок ткани с ворсом, пунктирной строчкой по краю и мягкой тенью. Ролик целиком рисуется в HTML/SVG + GSAP, записывается покадрово через Chrome и ffmpeg. Никаких картинок, стоков и ИИ-генерации.

## Порядок работы
1. Спросить тему, если не дана. Пользователь пишет по-русски, текст на экране по-русски.
2. Факты (особенно о реальных людях, футболистах) проверять поиском. Имена и фамилии сверять с источниками.
3. Написать сценарий разговорным языком, не копируя статьи. Отправить его сразу через SendUserMessage, чтобы пользователь мог записывать озвучку, пока строится видеоряд.
4. Не копировать чужой референс один в один: свои сцены, своя композиция, свой персонаж.
5. Одна сцена на каждую мысль или подсказку, смена каждые 2–4 с, ничего не стоит дольше 2 с без движения.
6. Перед рендером снять 12–16 стоп-кадров, собрать в контакт-лист (PIL), проверить обрезку, наложения, пустоты и исправить.
7. Рендер 30 fps, отправить MP4 через SendUserFile.
8. Когда пришла озвучка: подогнать времена сцен и подписей под слова. Whisper-модель в облаке не скачивается (Hugging Face закрыт). Варианты: Whisper на компьютере пользователя, если он подключён; файл модели от пользователя; ручная разметка по волне (ffmpeg silencedetect).

## Формат
- 1080x1920, 30 fps, примерно 30–45 с.
- Безопасные зоны Reels: таймер или значок сверху около y=270, подписи с y=400, главная графика y=640–1560, ниже 1560 только фон (там интерфейс Instagram).
- Без логотипов клубов, брендов и портретного сходства реальных людей: игроки рисуются условно, лучше со спины, с номером на футболке.

## Шрифты (ставить через npm, Google Fonts закрыт)
`npm i gsap puppeteer-core @fontsource/lora @fontsource/nunito`
- Подписи: Lora 600, курсив Lora 600 italic для акцентов (как в референсе: мягкая книжная антиква).
- Цифры и таймер: Nunito 800.
- Обязательно подключать и cyrillic, и latin файлы (`lora-latin-600-normal.woff2` с `unicode-range:U+0000-00FF`), иначе цифры падают на запасной шрифт.
- Для футбольных Reels с Артуром в монтаже у пользователя Druk Wide, но в стиле tale по умолчанию Lora.

## Палитра
cream #F4E6CC, paper #FFFBF2, mustard #E8B04B, terra #D9825B, sage #8FC4A0, lilac #B9A6E0, coral #EF8A78, skin #F0C29C, hair #2E2018, wood #9A6542, woodD #6B432C, pink #F2A3A0, ink #2A2440, navy #22295A.
Фоны сцен: глубокие и приглушённые (#2B3263, #2F5D62, #1F2850, #40213A, зелёное поле #3E8A57 с полосами #367C4E). Закат: градиент #232A5C → #5B4B7E → #D9876E → #F2B27A.
Акценты в подписях: тёплый #FFB08F (класс k), мятный #A8E6BC (m), сиреневый курсив #D2C2FF (i).

## Ядро: фильтры ткани
```html
<filter id="felt" x="-15%" y="-15%" width="130%" height="140%" color-interpolation-filters="sRGB">
 <feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="4" result="n"/>
 <feColorMatrix in="n" type="saturate" values="0" result="g"/>
 <feComponentTransfer in="g" result="g2"><feFuncR type="linear" slope=".32" intercept=".78"/><feFuncG type="linear" slope=".32" intercept=".78"/><feFuncB type="linear" slope=".32" intercept=".78"/></feComponentTransfer>
 <feBlend in="SourceGraphic" in2="g2" mode="multiply" result="t"/>
 <feComposite in="t" in2="SourceAlpha" operator="in" result="t2"/>
 <feGaussianBlur in="SourceAlpha" stdDeviation="6" result="b"/><feOffset in="b" dy="7" result="o"/>
 <feComponentTransfer in="o" result="sh"><feFuncA type="linear" slope=".42"/></feComponentTransfer>
 <feFlood flood-color="#0A0E22"/><feComposite in2="sh" operator="in" result="shc"/>
 <feMerge><feMergeNode in="shc"/><feMergeNode in="t2"/></feMerge>
</filter>
<filter id="feltBg" color-interpolation-filters="sRGB">
 <feTurbulence type="fractalNoise" baseFrequency="1.3" numOctaves="3" seed="9" result="n"/>
 <feColorMatrix in="n" type="saturate" values="0" result="g"/>
 <feComponentTransfer in="g" result="g2"><feFuncR type="linear" slope=".45" intercept=".72"/><feFuncG type="linear" slope=".45" intercept=".72"/><feFuncB type="linear" slope=".45" intercept=".72"/></feComponentTransfer>
 <feBlend in="SourceGraphic" in2="g2" mode="multiply"/>
</filter>
```
Фон сцены: `<rect width="1080" height="1920" fill="..." filter="url(#feltBg)"/>`. Поверх всего HTML-виньетка: `radial-gradient(ellipse at 50% 52%, transparent 52%, rgba(5,8,20,.6) 100%)`.

## Помощники для деталей
```js
const ST='stroke="#FFF6E6" stroke-opacity=".75" stroke-width="3" stroke-dasharray="11 8" fill="none" stroke-linecap="round"'; // строчка
const F='filter="url(#felt)"';
const R=(x,y,w,h,rx,f,s=1,i=9)=>`<g ${F}><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${rx}" fill="${f}"/>${s?`<rect x="${x+i}" y="${y+i}" width="${w-2*i}" height="${h-2*i}" rx="${Math.max(0,rx-i)}" ${ST}/>`:''}</g>`;
const C=(cx,cy,r,f,s=1,i=8)=>`<g ${F}><circle cx="${cx}" cy="${cy}" r="${r}" fill="${f}"/>${s&&r>i+8?`<circle cx="${cx}" cy="${cy}" r="${r-i}" ${ST}/>`:''}</g>`;
const PA=(d,f)=>`<path d="${d}" fill="${f}" ${F}/>`;
const SHIRT='M-22 -55 Q0 -40 22 -55 L50 -45 L68 -15 L48 -5 L42 -15 L42 55 L-42 55 L-42 -15 L-48 -5 L-68 -15 L-50 -45 Z';
const HEART='M0 120 C-60 80 -170 10 -170 -60 C-170 -120 -120 -160 -70 -160 C-35 -160 -10 -140 0 -115 C10 -140 35 -160 70 -160 C120 -160 170 -120 170 -60 C170 10 60 80 0 120Z';
```
Полосатые футболки делать через `<pattern>` (горизонтальные или вертикальные полосы), номер на футболке шрифтом Nunito 800.

## Персонажи (ноги в точке 0,0, рост около 330 px при scale 1)
- Мальчик: ноги два скруглённых прямоугольника цвета кожи, ботинки тёмные эллипсы, шорты #2D3557, футболка SHIRT со scale .8 на y=-172, шея, голова круг r50 на y=-266, уши, волосы из 5 тёмных кругов сверху. Лицо: глаза-эллипсы ink, румянец pink. Эмоции: happy (улыбка дугой), sad (брови домиком, рот вниз, слёзы #9FD3FF стекают циклом), back (волосы закрывают голову целиком).
- Взрослый со спины: длинные ноги, гетры, шорты, большая футболка (scale 1.6) с номером, голова круг r60 и круг волос поверх, лица не видно.
- Взрослый спереди: брюки, футболка, усы, рука вытянута, чтобы что-то передать.
- Предметы: мяч (круг paper + пятиугольник ink), пчела (полосатый эллипс через clipPath, мигающие крылья), кубки, сердце со строчкой и пластырем, чемодан с биркой, самолёт, дома с треугольными крышами и горящими окнами, волны (синусоидальные path, три слоя), звёзды.

## Анимация (детерминированная)
- Один GSAP-таймлайн `gsap.timeline({paused:true})`. Ничего не зависит от реального времени.
- Элементы с id без transform в разметке. Состояние в объектах `{x,y,s,r,o}`, GSAP твинит объекты, функция `render()` пишет `transform=translate(x y) rotate(r) scale(s)` и opacity. Локальная точка 0,0 детали служит её опорой.
- Сцены: появление 0.45 с (opacity 0→1, scale 1.08→1), медленный наезд до .985, уход 0.35 с. Сцена с opacity 0 получает display:none.
- Входы деталей: `back.out(1.6–3)`, всплывающие пузыри по очереди с шагом 0.2 с.
- Постоянное движение считать в `ambient(t)` по формулам: волны (sin), мерцание звёзд, полёт пчелы, бег с подпрыгиванием, слёзы, кардиограмма (сдвиг path с clipPath), пульсация сердца, мигающие пустые ячейки.
- Счётчики: твин числа + `Math.round` в тексте.
- `window.__seek=t=>{tl.seek(t,false);ambient(t);render();renderScenes()}`, `window.__duration`, `window.__ready` после `document.fonts.ready`.

## Подписи
- HTML поверх SVG: по центру, top 400px, Lora 600 72px, line-height 1.16, цвет #F6EBD9, тень `0 4px 0 rgba(10,14,30,.4), 0 10px 30px rgba(10,14,30,.55)`.
- Массив `[время, [строки]]`, разметка `<k>`, `<m>`, `<i>` для акцентов. Каждое слово в span, появляется с opacity 0→1, y 26→0, scale .92→1, `back.out(2)`, шаг 0.1 с. Предыдущая подпись гаснет за 0.2 с до следующей.
- После получения озвучки слово на экране должно появляться ровно когда его произносят.

## Таймер для квизов
Круг r62 #1B1F33 с фильтром felt, кольцо r50 stroke 10 mustard (#F2C14E), dasharray 314.16, число Nunito 800. Отсчёт 30 → 0 растягивается на весь ролик до кадра с ответом или вопросом. Последние 6 секунд кольцо #FF6B6B, на нуле небольшой «пинок» масштабом.

## Рендер
```js
// render.js
const p=require('puppeteer-core');const {spawn}=require('child_process');
(async()=>{const b=await p.launch({executablePath:'/usr/bin/google-chrome',args:['--no-sandbox','--allow-file-access-from-files']});
const pg=await b.newPage();await pg.setViewport({width:1080,height:1920});await pg.goto('file://'+__dirname+'/index.html');await pg.waitForFunction('window.__ready');
const D=await pg.evaluate('window.__duration'),fps=30,N=Math.ceil(D*fps);
const ff=spawn('ffmpeg',['-y','-f','image2pipe','-framerate',''+fps,'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','draft.mp4'],{stdio:['pipe','ignore','inherit']});
for(let i=0;i<N;i++){await pg.evaluate(t=>window.__seek(t),i/fps);const buf=await pg.screenshot({type:'jpeg',quality:92});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();})();
```
40 секунд рендерятся примерно за 5 минут. Для стоп-кадров та же схема, но только нужные моменты, затем контакт-лист через PIL.

Со звуком: `ffmpeg -i draft.mp4 -i voice.mp3 [-i music.mp3] ...`, музыка приглушается под голос (sidechain или громкость около 0.15), видео не перекодировать лишний раз (`-c:v copy`).

## Пример готового ролика
«Угадай футболиста за 30 секунд» (Роналду): майка с вопросом → колыбель под флагом (назван в честь президента) → остров с домиками → папа выдаёт форму → бег и пчела (прозвище «пчёлка») → плачет у табло 0:1 → самолёт и чемодан «12» → класс и пузыри «ха-ха» → сердце, быстрая кардиограмма, пластырь, спокойная кардиограмма → два кубка и 25 мячей → счётчик 985 и 15 пустых ячеек → закат, мальчик и взрослый №7 со спины, «Кто это? Пиши в комментариях», таймер на нуле.