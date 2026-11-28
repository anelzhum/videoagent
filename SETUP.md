# Переезд на новый аккаунт / новая сессия — пошагово

Всё, что не перечислено ниже, уже лежит в этом репозитории и переезжает само:
код, память (`CLAUDE.md`), стиль Артура (`style/`), шрифты (`fonts/`), музыка (`music/`),
голос Артура (`voices.json`), навыки (`.claude/skills/` — подхватываются автоматически).

## 1. Доступ к репозиторию (делает владелец)
- Приватный репозиторий `anelzhum/videoagent`, основная ветка — `claude/upbeat-pasteur-7tkpun`.
- В новом аккаунте Claude подключить GitHub, у которого есть доступ к репозиторию:
  тот же GitHub, или пригласить новый в Settings → Collaborators, или Settings → Transfer ownership.
- Репозиторий должен оставаться **приватным** (коммерческие шрифты, личные материалы).

## 2. Окружение облака (Claude предлагает, владелец подтверждает)
- **Сеть: полный доступ** (`update_environment`, network_access = unrestricted) — YouTube/TikTok/Instagram
  отдают видео с сотен меняющихся серверов, списком хостов не обойтись.
- **Ключ ElevenLabs**: `request_credential`, host `api.elevenlabs.io`, header `xi-api-key`.
  Ключ — в личном кабинете elevenlabs.io → Developers → API Keys (права: Text to Speech, Voices → Read).
  В коде: `ELEVENLABS_API_KEY=proxy-injected` — прокси подставит настоящий.

## 3. Установка в сессии (делает Claude)
```bash
cd videoagent && pip install -e ".[whisper]"
```
Ставит yt-dlp[default] (+ yt-dlp-ejs), deno, edge-tts, faster-whisper. ffmpeg в образе уже есть.

## 4. Cookies YouTube (по необходимости, владелец присылает файл)
- Файл `cookies.txt` отдельного (не основного) Google-аккаунта; в git НЕ хранить.
- Положить в `secrets/youtube_cookies.txt` (папка в .gitignore), `chmod 600`.
- Выгрузка, если устарели: компьютер → Chrome → окно инкогнито → войти в отдельный аккаунт на youtube.com →
  расширение «Get cookies.txt LOCALLY» → Export → закрыть окно, «Выйти» не нажимать.

## 5. Проверка (Claude)
```bash
videoagent --help
```
```bash
curl -s -o /dev/null -w "%{http_code}\n" https://api.elevenlabs.io/v1/models -H "xi-api-key: proxy-injected"
```
```bash
yt-dlp --no-warnings --print "%(id)s %(title).40s" "https://www.tiktok.com/@scout2015/video/6718335390845095173"
```
```bash
yt-dlp --no-warnings --print "%(id)s %(title).40s" "https://www.youtube.com/shorts/Ilj8NWou-rI"
```
Ожидаемо: ElevenLabs — 200 или 401 с `missing_permissions` (ключ есть, просто без права на список моделей;
плохо — только `invalid_api_key` или отсутствие ключа). TikTok и YouTube печатают id и название (YouTube — только с cookies).

## 6. Mac владельца (по желанию)
- Claude Desktop → Settings → Claude Code → Remote Control → добавить папку `~/video-projects`.
- Там свой `~/video-projects/CLAUDE.md` с инструментами (yt-dlp+Deno, whisper.cpp, HyperFrames, Remotion).

## 7. Навыки в аккаунте claude.ai (по желанию)
Навыки из `.claude/skills/` работают в сессиях с этим репозиторием и так. Чтобы они были и в обычном чате:
заархивировать папку навыка в .zip → claude.ai → Settings → Capabilities → Skills → загрузить.

## 8. Библиотека кадров (Google Drive)
- Файлы лежат в папке `videoagent-library` на Google Drive старого аккаунта; каталог — `library/catalog.json` в git.
- При переезде на новый Google-аккаунт: в старом Drive открыть доступ к папке новому аккаунту (или скачать папку и
  загрузить в новый Drive), в новом аккаунте подключить коннектор Google Drive и обновить `drive_id` в каталоге.
- Если Drive недоступен — всё восстанавливается по каталогу: `source` (ссылка) + рецепт кропа в `notes`.
- Крупные файлы (>3 МБ) на Drive не грузим (решение владельца 2026-11-28) — только по ссылке из каталога.
