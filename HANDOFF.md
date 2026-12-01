# Передача работы в новый чат (обновлено 2026-11-30)

Прочитай `CLAUDE.md`, `style/arthur/KZ_MONTAGE.md`, `style/arthur/STANDARD.md` (особенно 5в «Уроки правок» и 1а «Выводы статистики»),
`style/arthur/STATS.md`, потом этот файл.

## Статус: всё сдано
- 8 казахских роликов с голосом владельца (Моуринью, Клопп, Анчелотти, Шомуродов, Ди Мария, Мане, Варди, Лукаку)
  + 9-й «Роналду-кіші» (`scripts/kz_2026-11-30_ronaldo_jr.md`, голос `work/kz/vo/a10.mp3`) - собраны, отправлены,
  опубликованы владельцем как пробные Reels 2026-11-30.
- Сборка: `python3 tools/kz_build.py <Имя> <сценарий.md> projects/kz/<hero> calm/<трек> projects/kz/<hero>/sources.json work/kz/vo/<aN>.mp3`
  Голоса: a1_v2 Моуринью, a2_v2 Клопп, a4_v2 Анчелотти, a5_v2 Шомуродов, a6_v2 Ди Мария, a7_v2 Мане, a8 Варди,
  a9 Лукаку, a10 Роналду-кіші. Треки: mourinho calm_01, klopp calm_12, ancelotti calm_04, shomurodov calm_06,
  dimaria calm_07, mane calm_08, vardy calm_14, lukaku calm_11, ronaldojr calm_15. НЕ переозвучивать.
- config.json героя: music_db (по умолчанию −17), slow, cut_on_phrase, tail_last, photo_max, hook_y.
  В sources: `p:имя@N` - фото закреплено за фразой N (mk_sources.py), для ronaldojr sources.json пишется вручную.

## Следующие шаги
1. Через 24 ч и 72 ч владелец пришлёт статистику - дописать в STATS.md, подтвердить/поправить выводы.
2. Новые сценарии по выводам (STANDARD 1а): рубрики «Детство звезды» (Модрич, Ямал, Салах, Винисиус, Кейн)
   и «Наши в Европе» (футболисты КЗ/КГ/УЗ). Факты сверять по источникам. Ждать ответа владельца, какие темы брать.
3. Профиль: закрепить Лукаку, Ди Марию, Мане; описание профиля одной строкой про рубрику.

## Как восстановить исходники в новом контейнере (projects/ не в git)
1. Скачать клипы по ссылкам: `work/kz/urls.txt`, `urls2.txt` (+ ссылки `src` в каждом `sources.json`)
   командой `yt-dlp -o "projects/kz/<hero>/raw/%(id)s.%(ext)s" <url>`.
2. Скопировать `work/kz/<hero>/pics` → `projects/kz/<hero>/pics`, `sources.json` → `projects/kz/<hero>/`,
   `segs.json` → `projects/kz/<hero>/segs/segs.json`.
3. Кропы (созданы вручную, пересоздать ffmpeg): vardy/raw/c8417.mp4 = crop=844:1500:118:420 из 7424106863198768417;
   ancelotti/raw/7202724519436422405.mp4 — crop=1080:1342:0:240; клипы messi/dimaria с чёрными полосами — cropdetect.
   Если клип пропал из TikTok — найти замену без надписей (правила в STANDARD.md).

## Дальше по плану
- Русские сценарии (одобрены, не озвучены): `scripts/2026-11-29_v3.md` (Его недооценивали), `_v4.md`, `_v5_coaches.md`, `_v2.md`.
- У владельца осталось ≈ 10 700 символов ElevenLabs.
