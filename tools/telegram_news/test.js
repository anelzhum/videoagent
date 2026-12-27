// Проверка Code.gs без Google и Telegram: node tools/telegram_news/test.js
// (ленты настоящие, отправка подменена)
const fs = require('fs'), vm = require('vm'), {execFileSync} = require('child_process'), assert = require('assert');
const store = {}, sent = [];
let calls = [], updates = [], triggers = 0, tgOk = true, breakFeed = false;
const cache = {};
const get = u => cache[u] ??= execFileSync('curl', ['-sSL', '-m', '25', '-A', 'Mozilla/5.0', u], {maxBuffer: 1e8}).toString();
const resp = (c, t) => ({getResponseCode: () => c, getContentText: () => t});
const ctx = {console: {log() {}}, UrlFetchApp: {
  fetch(u, o) {
    if (u.includes('getMe')) return resp(200, '{"ok":true}');
    if (u.includes('getUpdates')) { const l = updates; updates = []; return resp(200, JSON.stringify({ok: true, result: l})); }
    if (/answerCallback|editMessage/.test(u)) { calls.push(JSON.parse(o.payload)); return resp(200, '{"ok":true}'); }
    if (u.includes('sendMessage')) { if (!tgOk) return resp(429, '{}'); sent.push(JSON.parse(o.payload).text); return resp(200, JSON.stringify({ok: true, result: {message_id: 100 + sent.length}})); }
    if (breakFeed && u.includes('bbci')) throw Error('dns');
    return resp(200, get(u));
  },
  fetchAll(r) { return r.map(x => this.fetch(x.url, x)); }},
  LanguageApp: {translate: s => s}, HtmlService: {createHtmlOutput: x => x}, Utilities: {DigestAlgorithm: {SHA_256: 1},
    computeDigest: (_, t) => [...require('crypto').createHash('sha256').update(t).digest()].map(b => b > 127 ? b - 256 : b)},
  LockService: {getUserLock: () => ({waitLock() {}, releaseLock() {}}), getScriptLock: () => ({tryLock: () => true, releaseLock() {}})},
  PropertiesService: {getScriptProperties: () => ({getProperty: k => store[k] ?? null, getKeys: () => Object.keys(store), deleteProperty(k) { delete store[k]; },
    setProperty(k, v) { assert(Buffer.byteLength(v) < 9000, k + ' больше 9 КБ'); store[k] = v; }})},
  ScriptApp: {getProjectTriggers: () => [], deleteTrigger() {}, newTrigger: () => ({timeBased: () => ({everyMinutes: () => ({create() { triggers++; }})})})}};
vm.createContext(ctx);
vm.runInContext(fs.readFileSync(__dirname + '/Code.gs', 'utf8'), ctx);

const all = ctx.load_(), day = all.filter(i => Date.now() - i.time < 864e5);
const good = day.filter(i => ctx.score_(i) >= 3).sort((a, b) => b.time - a.time);
console.log(`За сутки ${day.length}, прошли отбор ${good.length}:`);
const show = process.argv.includes('-v');
good.forEach(i => console.log(ctx.score_(i), i.source, '|', i.title));

if (show) day.filter(i => !good.includes(i)).forEach(i => console.log('-', i.source, '|', i.title));
ctx.start(); assert(triggers === 1 && sent.length === 1);
ctx.check(); assert(sent.length === 1, 'старое не присылаем');
store.seen = '[]'; tgOk = false; ctx.check(); assert(store.seen === '[]', 'при сбое не помечаем');
tgOk = true; ctx.check(); const n = sent.length; assert(n > 1 && n <= 4);
for (let k = 0; k < 30; k++) ctx.check();
assert(new Set(sent).size === sent.length, 'без повторов');
breakFeed = true; assert(ctx.load_().length > 50, 'одна упавшая лента не мешает');
const same = (a, b) => ctx.same_(ctx.stems_(a), ctx.stems_(b));
assert(same('«Барселона» опередила «Реал» в борьбе за Холанда', '«Барселона» опередила мадридский «Реал» в борьбе за подписание Холанда'));
assert(same('Моуринью готов отпустить пять футболистов «Реала» летом 2027 года', 'Моуринью готов отпустить до пяти игроков из «Реала» в 2027 году — Defensa Central'));
assert(same('AS: Эндрик не теряет надежды перейти из «Реала» в «Милан» зимой, несмотря на возражения Моуринью', 'Эндрик намерен перейти в «Милан», несмотря на возражения Моуринью — UOL'));
assert(!same('Моуринью готов отпустить игроков «Реала»', 'Винисиус может покинуть «Реал» зимой'));
const ads = /roobet|fonbet|фрибет|ставк|@\w|https?:/i;
all.filter(i => /t\.me/.test(i.link)).forEach(i => { if (ctx.score_(i) >= 3) assert(!ads.test(i.title + i.text), i.title + i.text); });
assert(['fabrizio', 'sportsru', 'myachPRO', 'realmadridcdf'].every(c => all.some(i => i.link.toLowerCase().includes(c.toLowerCase()))), 'каналы читаются');
const kz = (title, text = '') => ctx.score_({title, text, link: 'https://t.me/x/1'}) >= 3;
assert(kz('Самат Смақов «Ұлытау» футбол клубының бас бапкері болып тағайындалды'));
assert(kz('ЕУРО-2028 іріктеу кезеңіндегі Қазақстан құрамасының қарсыластары белгілі болды'));
assert(kz('"Кайрат" проиграл "Твенте" и завершил выступление в Лиге конференций'));
assert(!kz('Сборная Казахстана по хоккею проиграла в финале молодежного чемпионата мира'));
assert(!kz('«Аят» разгромил «Каспий» в чемпионате Казахстана', 'чемпионат Казахстана по футзалу'));
assert(!kz('Рыбакина приняла решение после поражения от Соболенко'));
// личная жизнь футболистов
const life = (title, link = 'https://www.nur.kz/sport/about-sports/1/') => ctx.score_({title, text: '', link}) >= 3;
assert(life('Предложение? Шерхан Калмурза удивил романтическим поступком дочь Самата Смакова'));
assert(life('Самира Смакова и Шерхан Калмурза объявили о помолвке'));
assert(life('Мбаппе сделал предложение девушке')); assert(life('Erling Haaland and girlfriend welcome newborn'));
assert(!life('Жена Месси в платье с голой спиной и опасным декольте появилась на свадьбе друзей'));
assert(!life('Канье Уэст рассказал о свадьбе с Бьянкой Цензори')); assert(!life('СМИ: Хабиб Нурмагомедов развелся с женой'));
assert(!life('Боец из Казахстана Смаков победил', 'https://www.nur.kz/sport/mma/1/'));
assert(ctx.tags_({source: 'Т', title: 'Мбаппе сделал предложение девушке', text: '', link: ''}).includes('тема личная жизнь'));
assert(all.some(i => i.source === 'NUR.KZ') && all.some(i => i.source === 'NUR.KZ Звёзды'), 'NUR.KZ читается');
// обучение
const n1 = {source: 'Тест', id: 'b', title: 'Винисиус может перейти в «Арсенал»', text: '', link: 'https://t.me/x/1'};
const n2 = {source: 'Тест', id: 'b', title: 'Месси на тренировке', text: '', link: 'https://t.me/x/2'};
let qid = 0;
const press = (id, user, v) => ({id: 'q' + ++qid, from: {id: user}, data: String(v), message: {message_id: id, chat: {id: -1005833885081}}});
const post = (q, k = ctx.key_()) => ctx.doPost({parameter: {k}, postData: {contents: JSON.stringify({update_id: 1, callback_query: q})}});
const w = () => ctx.weights_();
delete store.weights;
assert(ctx.taste_(n1, {}) >= 3 && ctx.taste_(n2, {}) < 3, 'без оценок отбор прежний');
store.m_901 = JSON.stringify({tags: ctx.tags_(n1), votes: {}});
store.m_902 = JSON.stringify({tags: ctx.tags_({...n2, source: 'Другой'}), votes: {}});
post(press(901, 1, -1), 'чужой ключ'); assert(!store.weights, 'чужие не голосуют');
post(press(901, 1, -1)); assert(ctx.taste_(n1, w()) >= 3, 'один дизлайк ничего не решает');
assert(calls[0].text.startsWith('👎') && calls[1].reply_markup.inline_keyboard[0][1].text === '👎 Не интересно 1', 'счётчик на кнопке');
for (let u = 2; u < 7; u++) { post(press(901, u, -1)); post(press(902, u, 1)); }
post(press(555, 1, -1)); // чужое сообщение
assert(ctx.taste_(n1, w()) < 3, 'нелюбимое уходит'); assert(ctx.taste_({...n2, source: 'Другой'}, w()) >= 3, 'любимое поднимается');
for (let u = 1; u < 7; u++) post(press(901, u, 1));
assert(w()['Винисиус'].join() === '6,0', 'передумали');
const twice = press(901, 1, 1); post(twice); post(twice);
assert(w()['Винисиус'].join() === '5,0', 'второе нажатие снимает оценку, повторная доставка не считается');
updates = [{update_id: 77, callback_query: press(901, 1, 1)}]; ctx.learn_();
assert(w()['Винисиус'].join() === '6,0' && store.offset === '78', 'работает и без веб-приложения');
assert(!/undefined|NaN|null/.test(store.weights));

console.log('\nСчитаем повторами:');
good.forEach((a, n) => good.slice(n + 1).forEach(b => { if (same(a.title, b.title)) console.log(' ', a.title, '=', b.title); }));
console.log('\nПример:\n' + sent[1] + '\n\nВсе проверки пройдены');
