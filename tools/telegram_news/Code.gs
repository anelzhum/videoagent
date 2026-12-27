// Футбольные новости в Telegram: проверка сайтов каждые 5 минут (Google Apps Script).
// 1) впишите токен бота между кавычками, 2) сохраните, 3) запустите функцию start.
// Остановить бота: запустите функцию stop. С вписанным токеном код никому не показывайте.

const TOKEN = 'ВСТАВЬТЕ_ТОКЕН_СЮДА';
const CHAT_ID = '-1005833885081';

const MAX_PER_CHECK = 3;   // не больше стольких новостей за одну проверку
const MAX_AGE_HOURS = 3;   // более старые новости не отправлять

const FEEDS = [
  ['BBC', 'https://feeds.bbci.co.uk/sport/football/rss.xml'],
  ['Guardian', 'https://www.theguardian.com/football/rss'],
  ['Sky Sports', 'https://www.skysports.com/rss/12040'],
  ['ESPN', 'https://www.espn.com/espn/rss/soccer/news'],
  ['Спорт-Экспресс', 'https://www.sport-express.ru/services/materials/news/football/se/'],
  ['AS', 'https://feeds.as.com/mrss-s/pages/as/site/as.com/section/futbol/portada/'],
  ['Football Italia', 'https://football-italia.net/feed/'],
  ['Чемпионат', 'https://www.championat.com/rss/news/football/'],
  // Казахстан
  ['Sports.kz', 'https://www.sports.kz/rss'],
  ['NUR.KZ Спорт', 'https://t.me/s/sportnurkz'],
  ['NUR.KZ', 'https://www.nur.kz/rss/sport.rss'],
  ['NUR.KZ Звёзды', 'https://www.nur.kz/rss/showbiz.rss'],
  ['QAZSPORT', 'https://t.me/s/qazsporttv'],
  ['KFF Team', 'https://t.me/s/kff_team'],
  // открытые Telegram-каналы: https://t.me/s/ИМЯ_КАНАЛА
  ['Фабрицио Романо', 'https://t.me/s/fabrizioromanotg'],
  ['Спортс', 'https://t.me/s/sportsru'],
  ['МЯЧ Production', 'https://t.me/s/myachPRO'],
  ['Реал Мадрид (канал)', 'https://t.me/s/realmadridcdf'],
];

// Слова ищутся по началу слова. Знак _ в конце - слово целиком.
// Громкие имена: 2 балла
const STARS = `messi месси ronaldo роналду mbappe мбаппе haaland холанд yamal ямал vinicius винисиус
bellingham беллингем salah_ салах neymar неймар kane_ кейн_ кейна_ кейну_ кейном_ lewandowski левандовск modric модрич
de+bruyne де+брюйне pedri_ педри musiala мусиал wirtz вирц saka_ сака_ rodri_ родри_ griezmann гризманн
dybala дибал courtois куртуа endrick эндрик foden фоден alexander+arnold александер+арнольд guardiola гвардиол
mourinho моуринью ancelotti анчелотти klopp клопп pochettino почеттино zidane зидан xabi+alonso хаби+алонсо
dembele дембеле raphinha рафинь rashford рэшфорд рашфорд benzema бензем beckham бекхэм ibrahimovic ибрагимович
donnarumma доннарумм kvaratskhelia кварацхели shomurodov шомуродов khusanov хусанов lukaku лукаку olise_ олисе nico+paz нико+пас bruno+fernandes бруну+фернандеш lautaro лаутаро вини_ криштиану cristiano`;
// Большие клубы: 1 балл
const CLUBS = `real+madrid реал_ реала_ реалу_ реалом_ реале_ barcelona барселон barca барса manchester манчестер man+utd man+united man+city
мю_ liverpool ливерпул chelsea челси arsenal арсенал bayern бавари psg_ псж_ juventus ювентус milan_ милан
inter_ интер_ интера_ napoli наполи atletico атлетико tottenham тоттенхэм spurs_ dortmund боруссия`;
// Громкие события: 2 балла
const BIG = `sacked sacks fired_ dismiss увол отставк destitu cesado here+we+go record_ records_ рекорд
injury injured травм lesion red+card удален expuls retire завершил+карьер завершит+карьер scandal скандал
conflict конфликт dies_ died_ dead_ death умер_ умерл скончал fallece muere banned_ дисквалиф hat+trick хет+трик
own+goal автогол propia+puerta gol+en+propia ballon+d+or золотой+мяч balon+de+oro signs_ signed_ подписал
перешел_ официально oficial_ completes thrash разгром first+time впервые rock+bottom bottom+placed colista crisis кризис последнем+месте por+primera+vez stripped`;
// Казахстанский футбол: берём всё, где эти слова в заголовке
const KZ = `satpaev сатпаев сәтбаев nurgali нургали нұрғали kairat кайрат_ кайрата_ кайрату_ кайратом_ кайрате_ қайрат кпл_ қпл_
актобе ақтөбе ордабасы тобол_ тобола_ тобыл_ елимай елімай кызылжар қызылжар женис_ жеңіс_ жетысу жетісу улытау ұлытау
окжетпес оқжетпес премьер+лига+казахстан премьер+лиги+казахстан казахстанский+футболист казахстанского+футболист
калмурз калмырз қалмырз смаков_ смакова_ смаковой_ смакову_ смаковым_ смақов зайнутдинов самородов`;
// А эти - только если рядом есть слово про футбол
const KZ_WIDE = `казахстан қазақстан kazakhstan астана_ астаны_ астане_ каспий атырау иртыш`;
const FOOTBALL = `футбол football кпл_ апл_ рпл_ чемпионшип лиги+чемпионов лига+чемпионов лиги+конференций лиги+европы еуро+2028 евро+2028
лига+наций лиги+наций fc_`;
// Личная жизнь футболистов: свадьбы, помолвки, дети. Берём, если в заголовке есть звезда
const LIFE = `помолв обручил свадьб женился_ женится_ женитьб замуж невест предложение+руки предложение+девушке предложение+возлюбленн
развелся_ разводится_ развод_ разводе_ стал+отцом станет+отцом стал+папой станет+папой родился+сын родилась+дочь родила_ беремен
возлюбленн девушка_ девушке_ девушку_ девушкой_ девушки_ жена_ жены_ жене_ жену_ женой_ қыз+айттыр үйленді
engaged_ engagement fiance wedding marries_ married_ wife_ girlfriend pregnant newborn divorce boda_ novia_ esposa_ embarazada`;
// Обычные события: 1 балл
const NEWS = `transfer трансфер fichaj ficha_ move_ join переход перейти перейд target интерес interest contract
контракт contrato deal_ bid_ leave leaving уйти покин salida debut дебют return верн vuelve win_ wins_
beat_ beats_ побед обыгр gana_ goal_ goals_ гол_ голов_ goles gol_ высказал ответил прокомментир заявил says_ warns blasts
подписан заменить цел уход слух аренд забил leaves выбыл предлож переговор talks new+deal`;
// Такие заголовки не отправляем
const SKIP = `live_ en+directo в+прямом+эфире трансляц how+to+follow how+to+watch where+to+watch quiz who+am+i
gossip papers_ transfer+rumors transfer+rumours mercado+de+fichajes podcast ranking ranked rating+ favorite favourite+
fotorrelato photos in+pictures predict прогноз sweater scorecard символическ итоги+года fantasy youtube розыгрыш конкурс приз провал топ+10 расписание funniest wildest best+of six+of five+ boxing_ бокс_ out+of+contract who+could
женск women femenin wsl_ uswnt nwsl
декольте голой_ обнажен бикини купальник белья_ секс эротич измена_ изменял_ naked bikini sexy lingerie`;
// Эти темы не отправляем, даже если слово только в описании
const BAN = `bet_ bets_ betting roobet fonbet фонбет winline винлайн betboom бетбум 1xbet melbet мелбет фрибет freebet договорн gambl bookmak букмекер ставки_ ставку_ apuesta casino казино alcohol алкогол beer_ пиво
trump трамп putin путин war_ войн санкци sanctions election выборы рфс_ уефа+росси
шахмат чм+2026_ ufc_ mma_ бокс боев_ дзюдо баскетбол волейбол футзал гандбол биатлон киберспорт cs2_ molodoy рыбакин соболенко
чемпионате+казахстана cricket nba_ nfl_ boxeo boxed_ darts tennis теннис хокке`;

// Чему бот учится на оценках команды. Первое слово - название, дальше слова, по которым тема узнаётся
const LEARN = `Месси messi месси | Роналду ronaldo роналду криштиану cristiano | Мбаппе mbappe мбаппе | Холанд haaland холанд
| Ямаль yamal ямал | Винисиус vinicius винисиус вини_ | Беллингем bellingham беллингем | Салах salah_ салах | Неймар neymar неймар
| Кейн kane_ кейн_ кейна_ кейну_ кейном_ | Левандовски lewandowski левандовск | Модрич modric модрич | Гвардиола guardiola гвардиол
| Моуринью mourinho моуринью | Анчелотти ancelotti анчелотти | Почеттино pochettino почеттино | Эндрик endrick эндрик
| Фоден foden фоден | Александер-Арнольд alexander+arnold александер+арнольд | Дембеле dembele дембеле | Рафинья raphinha рафинь
| Лукаку lukaku лукаку | Олисе olise_ олисе | Лаутаро lautaro лаутаро | Сатпаев satpaev сатпаев сәтбаев | Хусанов khusanov хусанов
| Реал real+madrid реал_ реала_ реалу_ реалом_ реале_ | Барселона barcelona барселон barca барса
| Манчестер_Юнайтед man+utd man+united manchester+united манчестер+юнайтед мю_ | Манчестер_Сити man+city manchester+city манчестер+сити
| Ливерпуль liverpool ливерпул | Челси chelsea челси | Арсенал arsenal арсенал | Бавария bayern бавари | ПСЖ psg_ псж_
| Ювентус juventus ювентус | Милан milan_ милан | Интер inter_ интер_ интера_ | Кайрат kairat кайрат қайрат
| тема_трансферы transfer трансфер fichaj move_ переход перейти аренд bid_ interest интерес target подписать предлож
| тема_увольнения sacked sacks увол отставк destitu cesado | тема_травмы injur травм lesion выбыл
| тема_рекорды record_ records_ рекорд впервые first+time | тема_скандалы scandal скандал conflict конфликт
| тема_курьёзы own+goal автогол gol+en+propia курьез | тема_голы забил goals_ goles голов_ hat+trick хет+трик ассист
| тема_личная_жизнь помолв обручил свадьб женился_ женится_ замуж невест предложение+руки стал+отцом родился+сын родилась+дочь родила_ беремен возлюбленн девушка_ девушке_ девушку_ девушкой_ жена_ жены_ жене_ жену_ женой_ engaged_ fiance wedding wife_ girlfriend novia_ esposa_
| тема_контракты contract контракт contrato new+deal | тема_цитаты высказал ответил прокомментир заявил says_ told_ рассказал_`;

function start() {
  const me = JSON.parse(UrlFetchApp.fetch(api_('getMe'), {muteHttpExceptions: true}).getContentText());
  if (!me.ok) throw new Error('Telegram не принял токен. Проверьте, что он вставлен целиком, между кавычками.');
  removeTriggers_();
  const items = load_();
  if (!items.length) throw new Error('Ни одна лента не открылась. Попробуйте запустить ещё раз через пару минут.');
  // всё, что уже вышло, считаем виденным, чтобы не прислать старое
  const state = {seen: items.filter(i => score_(i) >= 3).map(i => i.id), recent: []};
  save_(state);
  removeOld_();
  if (!send_('⚽ Бот включён. Буду присылать громкие футбольные новости сразу, как они выйдут.\n\n'
      + 'Под каждой новостью будут кнопки: 👍 интересно, 👎 не интересно. Нажимайте, и я буду присылать больше того, что вам нравится.')) {
    throw new Error('Токен верный, но сообщение в чат не ушло. Проверьте, что бот добавлен в чат.');
  }
  ScriptApp.newTrigger('check').timeBased().everyMinutes(5).create();
  console.log('Готово: бот проверяет новости каждые 5 минут.');
}

function stop() {
  removeTriggers_();
  console.log('Бот остановлен.');
}

// Показывает в журнале, чему бот научился
function stats() {
  const w = weights_(), names = Object.keys(w).sort((a, b) => pref_(w[b]) - pref_(w[a]));
  console.log(names.length ? names.map(k => k + ': 👍 ' + w[k][0] + ', 👎 ' + w[k][1]).join('\n') : 'Оценок пока нет.');
}

function check() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(1000)) return; // прошлая проверка ещё идёт
  try {
    try { learn_(); } catch (e) { console.log('Оценки прочитать не удалось'); } // новости важнее
    const state = read_(), now = Date.now(), w = weights_();
    const fresh = load_()
      .filter(i => i.time <= now + 6e5 && now - i.time < MAX_AGE_HOURS * 36e5)
      .filter(i => state.seen.indexOf(i.id) < 0)
      .map(i => Object.assign(i, {score: taste_(i, w)}))
      .filter(i => i.score >= 3)
      .sort((a, b) => b.score - a.score || b.time - a.time);
    let sent = 0;
    for (const i of fresh) {
      if (sent >= MAX_PER_CHECK) break; // остальное уйдёт в следующую проверку
      const title = ru_(i.title), key = stems_(title);
      if (!state.recent.some(r => same_(r, key))) {
        const text = (isKz_(i) ? '🇰🇿 ' : '⚡ ') + title + (i.text ? '\n\n' + ru_(i.text) : '') + '\n\n' + i.source + ': ' + i.link;
        const messageId = send_(text, true);
        if (!messageId) break; // не помечаем: попробуем через 5 минут
        PropertiesService.getScriptProperties().setProperty('m_' + messageId, JSON.stringify({tags: tags_(i), votes: {}}));
        sent++;
      }
      state.recent.push(key);
      state.seen.push(i.id);
      save_(state);
    }
    console.log('Подходящих новостей: ' + fresh.length + ', отправлено: ' + sent);
  } finally {
    lock.releaseLock();
  }
}

// ---------- внутренние функции ----------

function api_(method) { return 'https://api.telegram.org/bot' + TOKEN.trim() + '/' + method; }

// Нажатия на кнопки приходят сюда сразу, если проект опубликован как веб-приложение
function doPost(e) {
  try {
    if (e.parameter.k === key_()) vote_(JSON.parse(e.postData.contents).callback_query);
  } catch (err) {
    console.log('Не удалось учесть оценку');
  }
  return HtmlService.createHtmlOutput('ok');
}

function key_() { // чтобы чужие не могли слать сюда оценки
  return Utilities.computeDigest(Utilities.DigestAlgorithm.SHA_256, TOKEN.trim() + ':votes')
    .map(b => ((b + 256) % 256).toString(16).padStart(2, '0')).join('').slice(0, 32);
}

function buttons_(up, down) {
  return {inline_keyboard: [[
    {text: '👍 Интересно' + (up ? ' ' + up : ''), callback_data: '1'},
    {text: '👎 Не интересно' + (down ? ' ' + down : ''), callback_data: '-1'},
  ]]};
}

function call_(method, data) {
  try {
    return JSON.parse(UrlFetchApp.fetch(api_(method), {
      method: 'post', contentType: 'application/json', muteHttpExceptions: true, payload: JSON.stringify(data),
    }).getContentText());
  } catch (e) {
    return {ok: false};
  }
}

function send_(text, withButtons) {
  try {
    const r = UrlFetchApp.fetch(api_('sendMessage'), {
      method: 'post', contentType: 'application/json', muteHttpExceptions: true,
      payload: JSON.stringify({chat_id: CHAT_ID, text: text.slice(0, 4000),
        link_preview_options: {is_disabled: /t\.me\//.test(text)},
        reply_markup: withButtons ? buttons_(0, 0) : undefined}),
    });
    if (r.getResponseCode() === 200) return JSON.parse(r.getContentText()).result.message_id;
    console.log('Telegram отказал: ' + r.getContentText());
  } catch (e) {
    console.log('Нет связи с Telegram'); // текст ошибки не пишем: в нём может быть токен
  }
  return 0;
}

function load_() {
  const out = [], links = {};
  const req = FEEDS.map(f => ({url: f[1], muteHttpExceptions: true, headers: {'User-Agent': 'Mozilla/5.0'}}));
  let res;
  try {
    res = UrlFetchApp.fetchAll(req);
  } catch (e) { // если упала одна, читаем по одной
    res = req.map(r => { try { return UrlFetchApp.fetch(r.url, r); } catch (e2) { return null; } });
  }
  res.forEach((r, n) => {
    const name = FEEDS[n][0];
    if (!r || r.getResponseCode() !== 200) { console.log('Лента не открылась: ' + name); return; }
    (/t\.me/.test(FEEDS[n][1]) ? parseChannel_ : parse_)(name, r.getContentText()).forEach(i => {
      if (!links[i.link]) { links[i.link] = 1; out.push(i); }
    });
  });
  return out;
}

function parse_(source, xml) {
  return (xml.match(/<item[\s>][\s\S]*?<\/item>/g) || []).map(x => {
    const get = t => {
      const m = x.match(new RegExp('<' + t + '(?:\\s[^>]*)?>([\\s\\S]*?)</' + t + '>'));
      return m ? clean_(m[1]) : '';
    };
    const link = get('link').split('?')[0];
    return {source: source, title: get('title'), text: short_(get('description')), link: link,
      id: hash_(link), time: Date.parse(get('pubDate'))};
  }).filter(i => i.title && i.link && i.time);
}

// Посты открытого Telegram-канала
function parseChannel_(source, page) {
  return page.split('tgme_widget_message_wrap').slice(1).map(x => {
    const post = x.match(/data-post="([^"]+)"/), when = x.match(/<time datetime="([^"]+)"/);
    const body = x.match(/<div class="tgme_widget_message_text[^>]*>([\s\S]*?)<\/div>/);
    if (!post || !when || !body) return null;
    const lines = body[1].replace(/<br\s*\/?>|<\/?blockquote[^>]*>/g, '\n').split('\n').map(tidy_).filter(l => l);
    if (!lines.length) return null;
    const link = 'https://t.me/' + post[1];
    let title = lines[0], rest = lines.slice(1);
    if (/:$/.test(title) && rest.length) title += ' ' + rest.shift(); // «Азар о Роналду:» + цитата
    return {source: source, title: title.length > 350 ? short_(title) : title, text: short_(rest.join('\n')),
      link: link, id: hash_(link), time: Date.parse(when[1])};
  }).filter(i => i);
}

// Убирает из строки поста рекламу, подписи и смайлики
function tidy_(line) {
  line = clean_(line);
  if (/roobet|fonbet|фонбет|winline|винлайн|бетбум|betboom|1xbet|мелбет|melbet|лига ставок|фрибет|новым клиентам|реклама|erid/i.test(line)) return '';
  return line.replace(/https?:\/\/\S+/g, '').replace(/—? *Fabrizio Romano \( ?@.*$/, '').replace(/[A-Z][a-z]{2} \d+, 20\d\d$/, '')
    .replace(/(Больше новостей|Все рекорды|Все статистика|Вся статистика|Смотрите прямые|Попробуйте новое|Подписывайтесь).*$/, '')
    .replace(/@\w+(\s*\|.*)?$/, '').replace(/[\p{Extended_Pictographic}\u{1F1E6}-\u{1F1FF}\u{1F3FB}-\u{1F3FF}\u{E0020}-\u{E007F}\uFE0F\u200D\u20E3]/gu, ' ')
    .replace(/\s+/g, ' ').trim();
}

function clean_(s) {
  s = s.replace(/<!\[CDATA\[|\]\]>/g, '');
  const ent = {lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ', laquo: '«', raquo: '»', mdash: '-', ndash: '-',
    rsquo: '’', lsquo: '‘', ldquo: '“', rdquo: '”', hellip: '...', amp: '&'};
  for (let n = 0; n < 2; n++) {
    s = s.replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCodePoint(parseInt(h, 16)))
      .replace(/&#(\d+);/g, (_, d) => String.fromCodePoint(+d))
      .replace(/&([a-z]+);/gi, (m, e) => ent[e] || m);
  }
  return s.replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
}

function short_(s) {
  if (s.length <= 300) return s;
  const cut = s.slice(0, 300), dot = cut.lastIndexOf('. ');
  return dot > 100 ? cut.slice(0, dot + 1) : cut.slice(0, cut.lastIndexOf(' ')) + '...';
}

function norm_(s) {
  return ' ' + s.toLowerCase().replace(/ё/g, 'е').replace(/й/g, '\u0001').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/\u0001/g, 'й').replace(/[^a-zа-яәғқңөұүһі0-9]+/g, ' ').trim() + ' ';
}

function has_(text, words) {
  return words.trim().split(/\s+/).some(w => text.indexOf(' ' + w.replace(/[+_]/g, ' ')) >= 0);
}

function score_(i) {
  const title = norm_(i.title), all = title + norm_(i.text);
  if (has_(title.replace(' boxing day ', ' '), SKIP) || has_(all, BAN)) return 0;
  if (/\/(live|watch|fotorrelato|tikitakas)\//.test(i.link)) return 0;
  if (/skysports|championat/.test(i.link) && !/\/football\//.test(i.link)) return 0;
  // в заголовке должно быть громкое имя или большой клуб, остальное может быть в описании
  const club = has_(title, CLUBS) ? 1 : 0;
  const who = club + (has_(title, STARS) ? 2 : club && has_(all, STARS) ? 1 : 0);
  if (/nur\.kz\/sport\//.test(i.link) && !/\/sport\/(football|about-sports)\//.test(i.link)) return 0;
  if (isKz_(i)) return 4;
  if (has_(title, LIFE) && has_(title, STARS)) return 3;
  if (/ (own goal|автогол|gol en propia) /.test(title)) return 3; // курьёзы берём с любыми командами
  if (!who) return has_(title, BIG) && has_(all, STARS) ? 3 : 0;
  const what = has_(title, BIG) ? 2 : has_(all, BIG + ' ' + NEWS) ? 1 : 0;
  return what ? who + what : Math.min(who, 2); // 2 - обычно мало, но может поднять любимая тема
}

// ---------- обучение на оценках ----------

// Запасной путь, пока веб-приложение не подключено: забираем нажатия раз в 5 минут
function learn_() {
  const p = PropertiesService.getScriptProperties();
  const r = call_('getUpdates', {offset: Number(p.getProperty('offset') || 0), limit: 100, allowed_updates: ['callback_query']});
  if (r.ok && r.result.length) {
    r.result.forEach(u => vote_(u.callback_query));
    p.setProperty('offset', String(r.result[r.result.length - 1].update_id + 1));
  }
  removeOld_();
}

function vote_(q) {
  if (!q || !q.message || String(q.message.chat.id) !== CHAT_ID || !/^-?1$/.test(q.data)) return;
  const p = PropertiesService.getScriptProperties(), name = 'm_' + q.message.message_id;
  const lock = LockService.getUserLock();
  lock.waitLock(20000);
  let saved, now;
  try {
    saved = JSON.parse(p.getProperty(name) || 'null');
    if (!saved || saved.last === q.id) return; // старое сообщение или Telegram прислал нажатие повторно
    const was = saved.votes[q.from.id] || 0;
    now = Number(q.data) === was ? 0 : Number(q.data); // второе нажатие снимает оценку
    if (now) saved.votes[q.from.id] = now; else delete saved.votes[q.from.id];
    saved.last = q.id;
    p.setProperty(name, JSON.stringify(saved));
    const w = weights_();
    saved.tags.forEach(t => {
      const v = w[t] || (w[t] = [0, 0]);
      if (was) v[was > 0 ? 0 : 1] = Math.max(0, v[was > 0 ? 0 : 1] - 1);
      if (now) v[now > 0 ? 0 : 1]++;
      if (v[0] + v[1] > 60) { v[0] = Math.round(v[0] / 2); v[1] = Math.round(v[1] / 2); } // вкусы меняются
    });
    p.setProperty('weights', JSON.stringify(w));
  } finally {
    lock.releaseLock();
  }
  call_('answerCallbackQuery', {callback_query_id: q.id,
    text: now > 0 ? '👍 Учту, пришлю больше такого' : now < 0 ? '👎 Учту, такого будет меньше' : 'Оценка снята'});
  const all = Object.keys(saved.votes).map(u => saved.votes[u]);
  call_('editMessageReplyMarkup', {chat_id: CHAT_ID, message_id: q.message.message_id,
    reply_markup: buttons_(all.filter(v => v > 0).length, all.filter(v => v < 0).length)});
}

function weights_() {
  return JSON.parse(PropertiesService.getScriptProperties().getProperty('weights') || '{}');
}

function pref_(v) { // от -1 (не нравится) до 1; пока голосов меньше трёх, выводов не делаем
  return v && v[0] + v[1] >= 3 ? (v[0] - v[1]) / (v[0] + v[1] + 3) : 0;
}

function tags_(i) {
  const text = norm_(i.title + ' ' + i.text), out = ['источник ' + i.source];
  if (isKz_(i)) out.push('Казахстан');
  LEARN.split('|').forEach(g => {
    const words = g.trim().split(/\s+/);
    if (has_(text, words.slice(1).join(' '))) out.push(words[0].replace(/_/g, ' '));
  });
  return out;
}

function taste_(i, w) { // оценка новости с учётом вкусов команды
  const base = score_(i);
  if (base < 2) return 0;
  let add = 0;
  tags_(i).forEach(t => { add += pref_(w[t]) * (/^источник/.test(t) ? 1 : 2); });
  const total = base + Math.max(-2, Math.min(2, add));
  // каждую десятую нелюбимую всё же показываем: вдруг вкусы изменились
  if (base >= 3 && total < 3 && parseInt(i.id, 36) % 10 === 0) return 3;
  return total;
}

function removeOld_() { // помним последние 300 сообщений
  const p = PropertiesService.getScriptProperties();
  p.getKeys().filter(k => /^m_/.test(k)).sort((a, b) => b.slice(2) - a.slice(2)).slice(300).forEach(k => p.deleteProperty(k));
}

function isKz_(i) {
  const title = norm_(i.title);
  return has_(title, KZ) || (has_(title, KZ_WIDE) && has_(title + norm_(i.text), FOOTBALL));
}

function ru_(s) {
  if (!s || /[а-я]/i.test(s)) return s;
  try { return LanguageApp.translate(s, '', 'ru'); } catch (e) { return s; }
}

function stems_(title) {
  return norm_(title).trim().split(' ').filter(w => w.length > 3).map(w => w.slice(0, 5));
}

function same_(a, b) { // одна новость с разных сайтов
  const common = a.filter(w => b.indexOf(w) >= 0).length;
  const share = common / Math.min(a.length, b.length);
  return (common >= 3 && share >= 0.6) || (common >= 4 && share >= 0.5);
}

function hash_(s) {
  let h = 5381, g = 52711;
  for (let n = 0; n < s.length; n++) {
    h = (h * 33 ^ s.charCodeAt(n)) >>> 0;
    g = (g * 31 + s.charCodeAt(n)) >>> 0;
  }
  return h.toString(36) + g.toString(36).slice(0, 3);
}

function read_() {
  const p = PropertiesService.getScriptProperties();
  return {seen: JSON.parse(p.getProperty('seen') || '[]'), recent: JSON.parse(p.getProperty('recent') || '[]')};
}

function save_(s) { // предел Google - 9 КБ на запись
  const p = PropertiesService.getScriptProperties();
  p.setProperty('seen', JSON.stringify(s.seen.slice(-600)));
  p.setProperty('recent', JSON.stringify(s.recent.slice(-40)));
}

function removeTriggers_() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
}
