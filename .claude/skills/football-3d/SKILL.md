---
name: "football-3d"
description: "3D-ролики про футбол 9:16 на движке Deep Dive (faceless-shorts): ночной стадион, мяч, ворота с сеткой, игроки в цветах клубов, «рентген» команд, очки и травмы. Для превью матчей и новостей."
---

# Футбольный 3D (надстройка над Deep Dive 3D)

Делает 3D-видеоряд для футбольных роликов (превью матча, новости тура, травмы, история встреч) на движке стиля **Deep Dive 3D** из скилла `faceless-shorts`. Сначала загрузи faceless-shorts и прочитай его `styles/deep-dive/STYLE.md`, потом примени всё, что ниже.

Проверено на ролике «Атлетико — Бавария» (13 строк, ~50 с, 13 сцен).

## Правила пользователя
- Пишет по-русски. Ведущий страницы — Артур. Аудитория в Казахстане: время матчей указывай «по Астане» (UTC+5).
- Все факты (очки, места, травмы, счета, даты, время начала) проверяй минимум по двум источникам; что нашёл только в одном — помечай и предлагай безопасную замену.
- Имена и фамилии футболистов — проверять написание по источникам.
- Реальных игроков НЕ изображать похожими: только безликие фигуры (`face:false`) в цветах клубов, без эмблем, логотипов, номеров и фамилий на форме.
- Текст на экране: Druk Wide, если есть файл; обычный дефис «-» вместо длинного тире там, где пользователь просил (слайды).
- Субтитры — только если попросят (в прошлый раз попросили НЕ ставить). Инфо-плашки (очки, счёт, имена) — да.
- Безопасные зоны Reels: ничего важного выше y=240 и ниже y=1680 (кадр 1080x1920), справа внизу кнопки.

## Голос и тайминг
- Встроенный голос faceless-shorts (Kokoro) только английский, клонирования голоса Артура нет. Русский ролик: либо запись Артура (`words`/тайминг по ней мультиязычным Whisper), либо расчётный тайминг без голоса.
- Расчётный тайминг: скопируй `SKILL/scripts/estimate.py` в `tools/estimate_ru.py`, замени регэксп `r'[^A-Za-z0-9]'` на `r'[^\w]'` (иначе кириллица считается неверно), запускай `python3 tools/estimate_ru.py . --wps 2.9` (темп Артура ≈ 2.7–2.9 слова/с).
- Когда придёт запись Артура: пересчитай words/lines по ней и перерендерь — сцены привязаны к словам через `Wd()`, всё сдвинется само.

## Подготовка проекта
```bash
bash SKILL/scripts/new_video.sh deep-dive <name>      # SKILL = папка faceless-shorts
cd ~/faceless-shorts/<name>
```
Обязательные правки в проекте (без них русский текст и форма не работают):

1. **Кириллица в `Wd()`** — `src/core/timing.js`, функция norm:
```js
const norm = (w) => String(w).toLowerCase().replace(/ё/g, 'е').replace(/[^\p{L}\p{N}']+/gu, '');
```
2. **Отключаемые субтитры** — `src/main.js`: заменить `drawCaption(t);` в конце функции кадра на
```js
if (OP.script?.captions !== false) drawCaption(t);
```
и в `script.json` поставить `"captions": false`, если субтитры не нужны.
3. **Полосатая форма** — `src/core/human.js`, в конструкторе после строки с `const S = rgb(c.skin), SH = ...`:
```js
const ST = c.stripes ? rgb(c.stripes) : null;
const shirtAt = (p) => (ST && (Math.floor((p[0] + 0.3) / 0.052) % 2) ? ST : SH);
```
и в torso colorFn заменить `mixc(SH, S, sstep(0.006, -0.006, collar))` на `mixc(shirtAt(p), S, sstep(0.006, -0.006, collar))`.
4. **Создай `src/core/football.js`** — код ниже, дословно.

## src/core/football.js
```js
// Football sets for Deep Dive 3D: a night stadium under floodlights, a ball, a goal with a net.
// Same soft clay look and light rig as the kitchen; pitch centre at the origin, halfway line along x, goals at z = ±52.
import * as THREE from 'three';
import { lightRig } from './engine.js';

const std = (color, rough = 0.7, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: rough, ...extra });
function canvasTex(w, h, draw, rep = [1, 1]) { const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); t.anisotropy = 8; return t; }
const rnd = (i) => { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };

/** pitch texture 68 x 105 m: mowing stripes + white lines */
function pitchTex() {
  return canvasTex(1088, 1680, (g, w, h) => {
    const s = w / 68;                                                   // px per metre
    for (let i = 0; i < 14; i++) { g.fillStyle = i % 2 ? '#2F7A35' : '#368A3C'; g.fillRect(0, i * h / 14, w, h / 14); }
    g.strokeStyle = 'rgba(255,255,255,0.92)'; g.lineWidth = 0.14 * s * 2.2;
    g.strokeRect(1, 1, w - 2, h - 2);
    g.beginPath(); g.moveTo(0, h / 2); g.lineTo(w, h / 2); g.stroke();
    g.beginPath(); g.arc(w / 2, h / 2, 9.15 * s, 0, 7); g.stroke();
    g.fillStyle = '#fff'; g.beginPath(); g.arc(w / 2, h / 2, 0.14 * s, 0, 7); g.fill();
    for (const y of [0, h]) {
      const d = y ? -1 : 1;
      g.strokeRect(w / 2 - 20.16 * s, y ? h - 16.5 * s : 0, 40.32 * s, 16.5 * s);
      g.strokeRect(w / 2 - 9.16 * s, y ? h - 5.5 * s : 0, 18.32 * s, 5.5 * s);
      g.beginPath(); g.arc(w / 2, y + d * 11 * s, 0.3 * s, 0, 7); g.fill();
    }
  });
}

export function stadium(E) {
  const scene = new THREE.Scene(); scene.environment = E.envMap; scene.environmentIntensity = 0.25;
  scene.background = canvasTex(64, 512, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#050A18'); gr.addColorStop(0.6, '#0C1830'); gr.addColorStop(1, '#1A2238'); g.fillStyle = gr; g.fillRect(0, 0, w, h); });
  scene.fog = new THREE.Fog('#0E1626', 60, 190);
  // pitch + run-off
  const run = new THREE.Mesh(new THREE.PlaneGeometry(120, 160), std('#2A6A30', 0.9)); run.rotation.x = -Math.PI / 2; run.position.y = -0.01; run.receiveShadow = true; scene.add(run);
  const pitch = new THREE.Mesh(new THREE.PlaneGeometry(68, 105), std('#ffffff', 0.85, { map: pitchTex() })); pitch.rotation.x = -Math.PI / 2; pitch.receiveShadow = true; scene.add(pitch);
  // stands: four tilted tiers covered in a crowd of coloured dots (red / white / blue / phone lights)
  const crowd = canvasTex(1024, 256, (g, w, h) => {
    g.fillStyle = '#1B1F2B'; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 5200; i++) { const r = rnd(i); g.fillStyle = r < 0.32 ? '#C8243A' : r < 0.55 ? '#E9E4DA' : r < 0.7 ? '#26407A' : r < 0.74 ? '#FFF6C8' : '#3A3F4F'; g.beginPath(); g.arc(rnd(i + 0.5) * w, rnd(i + 0.7) * h, 2.2 + rnd(i + 0.9) * 1.6, 0, 7); g.fill(); }
    g.fillStyle = 'rgba(0,0,0,0.25)'; for (let y = 0; y < h; y += 16) g.fillRect(0, y, w, 3);
  }, [6, 2]);
  const standM = std('#ffffff', 0.95, { map: crowd, emissive: '#ffffff', emissiveMap: crowd, emissiveIntensity: 0.22 });
  const roofM = std('#2A3142', 0.6, { metalness: 0.3 });
  // each tier: a group rotated around the centre; inside it the seats sit at local -z, facing the pitch, tilted back
  const tiers = [[0, 60, 84], [Math.PI, 60, 84], [Math.PI / 2, 42, 124], [-Math.PI / 2, 42, 124]];
  const glow = new THREE.MeshBasicMaterial({ color: new THREE.Color('#FFFFFF').multiplyScalar(1.1) });
  for (const [ry, dist, len] of tiers) {
    const g = new THREE.Group(); g.rotation.y = ry; scene.add(g);
    const st = new THREE.Mesh(new THREE.PlaneGeometry(len, 36), standM); st.rotation.x = -0.6; st.position.set(0, 10.5, -dist - 8); g.add(st);
    const wall = new THREE.Mesh(new THREE.BoxGeometry(len, 1.2, 0.3), std('#C8243A', 0.5)); wall.position.set(0, 0.6, -dist + 3); g.add(wall);
    const strip = new THREE.Mesh(new THREE.PlaneGeometry(len, 0.18), glow); strip.position.set(0, 1.1, -dist + 3.16); g.add(strip);
    const roof = new THREE.Mesh(new THREE.BoxGeometry(len + 10, 0.6, 18), roofM); roof.position.set(0, 27, -dist - 20); roof.rotation.x = -0.1; g.add(roof);
  }
  // floodlight towers in the four corners, each a lattice pole + a bright panel of lamps
  const panelM = new THREE.MeshBasicMaterial({ color: new THREE.Color('#FFFDF2').multiplyScalar(3.2) });
  const lamps = [];
  for (const [x, z] of [[-44, -62], [44, -62], [-44, 62], [44, 62]]) {
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.9, 46, 10), std('#59606E', 0.5, { metalness: 0.6 })); pole.position.set(x, 23, z); scene.add(pole);
    const panel = new THREE.Mesh(new THREE.BoxGeometry(9, 5, 0.6), panelM); panel.position.set(x * 0.96, 47, z * 0.96); panel.lookAt(0, 0, 0); scene.add(panel); lamps.push(panel);
  }
  // light: cold white key from the floodlights (one shadow-casting sun) + fill + dim sky
  const L = lightRig(scene, { key: '#F4F7FF', keyI: 3.4, keyPos: [18, 40, 26], target: [0, 0, 0], rimCol: '#BFD0FF', rimI: 1.6, sky: '#7C8CB0', ground: '#1C3A22', hemiI: 0.55, shadowBox: 8 });
  const fill = new THREE.DirectionalLight('#E8EEFF', 1.3); fill.position.set(-22, 36, -30); scene.add(fill);
  return { scene, lights: L, lamps, panelM, update() {} };
}

/** a football: white ball with dark patches (canvas texture), radius 0.11 m */
export function ball() {
  const tex = canvasTex(1024, 512, (g, w, h) => {
    g.fillStyle = '#F5F5F2'; g.fillRect(0, 0, w, h);
    const pent = (cx, cy, r) => { g.beginPath(); for (let i = 0; i < 5; i++) { const a = -Math.PI / 2 + i * Math.PI * 2 / 5; g.lineTo(cx + Math.cos(a) * r, cy + Math.sin(a) * r); } g.closePath(); g.fill(); };
    g.fillStyle = '#16181D';
    for (let row = 0; row < 4; row++) for (let i = 0; i < 6; i++) pent((i + (row % 2) * 0.5) * w / 6 + 40, 60 + row * 130, 44 * (row === 0 || row === 3 ? 0.8 : 1));
  });
  const m = new THREE.Mesh(new THREE.SphereGeometry(0.11, 48, 32), new THREE.MeshPhysicalMaterial({ map: tex, roughness: 0.35, clearcoat: 0.6 }));
  m.castShadow = true; return m;
}

/** a goal (7.32 x 2.44 m) at z, facing the pitch centre, with a net that can bulge (g.bulge(k)) */
export function goal(z = -52.5) {
  const g = new THREE.Group(); g.position.z = z; if (z > 0) g.rotation.y = Math.PI;
  const post = std('#F7F7F7', 0.3, { metalness: 0.2 });
  for (const x of [-3.66, 3.66]) { const p = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 2.44, 16), post); p.position.set(x, 1.22, 0); p.castShadow = true; g.add(p); }
  const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 7.44, 16), post); bar.rotation.z = Math.PI / 2; bar.position.set(0, 2.44, 0); g.add(bar);
  const netTex = canvasTex(64, 64, (c, w, h) => { c.clearRect(0, 0, w, h); c.strokeStyle = 'rgba(255,255,255,0.85)'; c.lineWidth = 3; c.strokeRect(0, 0, w, h); }, [60, 20]);
  const netM = new THREE.MeshStandardMaterial({ map: netTex, transparent: true, side: THREE.DoubleSide, alphaTest: 0.3, roughness: 0.8 });
  const back = new THREE.PlaneGeometry(7.32, 2.44, 30, 12); const base = back.attributes.position.array.slice();
  const net = new THREE.Mesh(back, netM); net.position.set(0, 1.22, -1.8); g.add(net);
  for (const x of [-3.66, 3.66]) { const s = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 2.44), netM); s.rotation.y = Math.PI / 2; s.position.set(x, 1.22, -0.9); g.add(s); }
  const top = new THREE.Mesh(new THREE.PlaneGeometry(7.32, 1.8), netM); top.rotation.x = Math.PI / 2; top.position.set(0, 2.44, -0.9); g.add(top);
  /** k 0..1: the net bulges back around (bx, by) */
  g.bulge = (k, bx = 0, by = 1.0) => { const a = back.attributes.position; for (let i = 0; i < a.count; i++) { const x = base[i * 3], y = base[i * 3 + 1]; const d = Math.hypot(x - bx, y - (by - 1.22)); a.setZ(i, -k * 0.9 * Math.exp(-d * d / 1.2)); } a.needsUpdate = true; };
  return g;
}

/** a glowing bar for the x-ray stage (points table) */
export function bar(color) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(0.42, 1, 0.42), new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.9, roughness: 0.3 }));
  m.geometry.translate(0, 0.5, 0); return m;
}
```

## Три мира (переложение Deep Dive на футбол)
- **A. Ночной стадион** (`FB.stadium(E)`): трибуны с толпой, прожекторы, газон с разметкой, мяч, ворота. Для хука, формы команды, полёта мяча, обзора тура.
- **B. «Рентген» команд** (`SETS.xrayStage(E)` + Human с `SETS.xrayMaterial()` + `SETS.insides()`): игроки из голубого стекла. Очки — светящиеся столбики (`FB.bar`), порог «ТОП-8» — золотая линия, травмы — красное свечение на суставе (никакой крови), история встреч — радость/грусть поз.
- **C. Полёт мяча** в сетку: камера догоняет мяч, сетка прогибается (`GOAL.bulge`).

## Заготовка shots.js (начало)
```js
import * as THREE from 'three';
import { ctx, W, H, clamp, lerp, seg, eo, eio, eob } from './core/lib.js';
import { L, Wd, T } from './core/timing.js';
import { camera } from './core/engine.js';
import { Human } from './core/human.js';
import * as SETS from './core/sets.js';
import * as FB from './core/football.js';
import { label, pill, warning } from './core/look2d.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const lerpV = (a, b, k) => a.clone().lerp(b, k);
function screen(p, cam) { const v = p.clone().project(cam); return [(v.x + 1) / 2 * W, (1 - v.y) / 2 * H]; }
// цвета клубов — только форма, без эмблем; face:false = безликие фигуры
const ATL = { shirt: '#C8102E', stripes: '#F4F1EA', pants: '#1F3A93', shoes: '#F2F2F2', face: false };
const BAY = { shirt: '#D9122B', pants: '#D9122B', shoes: '#1A1A1A', face: false };
const SKINS = ['#E3A988', '#C98B67', '#8D5B3E', '#EBC0A0', '#B57A57'];

export function buildShots(E) {
  const S = [], CUES = [], add = (o) => (S.push(o), o), cue = (t, type, o = {}) => CUES.push({ t: +t.toFixed(3), type, ...o });
  const cut = (i) => (i === 0 ? 0 : L(i) - 0.08);
  const cam = camera(30);
  // ВАЖНО: без этих значений крупные планы мяча и газон засвечиваются
  const SLOOK = { aperture: 0.0006, maxblur: 0.01, bloom: 0.28, bloomThreshold: 0.93, vignette: 0.42, warm: 0.0, exposure: 0.88 };
  const XLOOK = { aperture: 0.0015, bloom: 0.6, bloomThreshold: 0.4, vignette: 0.45 };
  const ST = FB.stadium(E);
  // две шеренги по 5 у центра поля, лицом к +z; мяч на центральной точке; ворота на z=-52.5
  // ...Human({ ...ATL, skin }) / Human({ ...BAY, skin }), group.position.set(±(1.4 + i*0.95), 0, -4)
  const stadiumRender = (focus, extra = {}) => E.render(ST.scene, cam, { ...SLOOK, focus, ...extra });
  // ... сцены (рецепты ниже), return { shots: S, cues: CUES };
}
```

## Рецепты сцен (проверены)
- **Хук — «дрон с прожекторов»:** камера `lerpV(V3(26,34,44), V3(1.2,1.9,6.5), k)`, смотрит на `V3(0,1.2,-4)`. На имени второго клуба вспышка: `exposure: 0.88 + 0.8*flash, bloom: 0.28 + 0.6*flash`, `flash = exp(-(lt-fl)*6)`. Плашка с парой клубов вверху (y≈330).
- **Мяч на центральной точке:** камера низко `V3(0.9,0.35,2.4) → V3(0.35,0.22,0.9)`, смотрит на `(0,0.2,-0.5)`, `aperture 0.004, exposure 0.8`; `warning(540, 560, k*0.62)` на слове «нельзя».
- **Очки (рентген):** две стеклянные фигуры x=±0.75, столбики перед ними `z=0.75`, высота = очки × 0.25. Камера ДАЛЕКО: z ≈ 7–9 (при FOV 30 в вертикальном кадре видно мало — на 4 м помещается только ~1.3 м ширины). Линия ТОП-8 — `BoxGeometry(3.2,0.03,0.03)` золотая, `scale.x` растёт на слове.
- **Форма команды:** облёт игрока на радиусе 2.6 м, высота 1.55; плашки сверху (y≈360) и снизу (y≈1250).
- **Травмы:** четыре стеклянные фигуры в ряд z=-1.2; красная сфера r=0.075 (MeshBasic, цвет ×2.4 для свечения) прикреплена к `leg.R.kn` (колено), `leg.L.hip` с y=-0.2 (бедро), `leg.R.kn` с y=-0.36 (голеностоп); пульсирует и появляется на фамилии; `label('ФАМИЛИЯ', lx, 1200, px, py, k)` указывает на свечение. Вратарь — тёмная форма, плашка «?».
- **Гол / полёт мяча:** P0 = точка пенальти `(0,0.11,-41.5)`, P1 = `(1.6,1.7,-53.6)`, дуга `+sin(k·π)·0.9`, камера сзади мяча; `GOAL.bulge(exp(-(t-удар)*3), 1.6, 1.7)` после попадания; счётчик голов в плашке.
- **История встреч:** стеклянная пара лицом друг к другу (`rotation.y ±0.6`), камера z≈7–8; радость `pose({shL:[10,0,8+150k], shR:[10,0,8+150k], elL:10, elR:10, head:[-12k,0,0]})`, грусть `pose({head:[22k,0,0], spine:[8k,0,0]})`. Плашки «2016 · ПОЛУФИНАЛ», «0:4», «1:1».
- **Остальные матчи тура:** облёт стадиона r=58–80, высота 26–42, плашки пар столбиком (y 560 + j·170), каждая появляется на своём клубе.
- **Финал:** наезд на мяч, плашки «01:00 ПО АСТАНЕ» и «ТВОЙ СЧЁТ?» (красная подложка) — петля к началу.
- Звук: `whoosh` на каждой склейке, `pop` на плашках, `slam` на ударных словах, `alarm` (тихо) на «лазарет», `thud` удар по мячу, музыка `tension`.

## Рендер
Облачная среда без видеокарты: ~1.3–1.9 с на кадр → ролик 50 с при 24 fps ≈ 35–40 минут. Говори пользователю честный срок заранее и запускай в фоне:
```bash
export CHROME=/usr/bin/google-chrome SOFTWARE_GL=1 QS='&res=0.6&aa=0&shadow=1024' FPS=24
node tools/capture.mjs check
node tools/capture.mjs sheet review/all.jpg 1.25 8      # проверка: смотри ВСЕ кадры
node tools/capture.mjs cues && python3 tools/mix.py .
node tools/capture.mjs video renders/<name>.mp4         # в фоне
ffmpeg -i renders/<name>.mp4 -c:v libx264 -crf 27 -preset medium -c:a aac -b:a 128k -movflags +faststart renders/<name>_light.mp4   # лёгкая копия ~10 МБ для телефона
```
Быстрее: рендер на компьютере пользователя (подключённая папка; встроенной графики Mac/Intel хватает, 2–5 мин) или на арендном GPU / Colab — готовишь архив и скрипт, запускает пользователь. Для черновиков — `res=0.45`, 15 fps.

## Частые ошибки (уже пойманы)
- Трибуны развернуты спиной к полю (серые клинья) — используй код трибун из football.js как есть.
- Засвет газона и мяча — `bloomThreshold 0.93`, `exposure 0.8–0.88`.
- Центральная точка огромным белым пятном — радиус 0.14 м в pitchTex.
- Рентген-сцены сняты слишком близко — плашки обрезаны; держи камеру на 7–9 м.
- Плашки не заходить в слепые зоны (y<240, y>1680).