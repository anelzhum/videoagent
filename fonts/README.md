# Шрифты владельца

⚠️ Коммерческие и пробные шрифты. Хранятся только потому, что репозиторий **приватный**.
Не делать репозиторий публичным и не раздавать файлы.

| файл | семейство (для ASS/fontconfig) | правило владельца (2026-11-28) |
|---|---|---|
| DrukWideCyr-Bold.otf | Druk Wide Cyr, Bold | **заголовки — ВСЕ ЗАГЛАВНЫЕ**; в субтитрах — мельче и **строчными** |
| DrukCyr-Super.ttf | Druk Cyr, Super | заголовки, ЗАГЛАВНЫМИ (как и Druk Wide) |
| Extenda-40-Hecto-trial.ttf | Extenda 40 Hecto | **заголовки**; ⚠️ trial — цифры заменены значками, числа набирать другим шрифтом |
| Extenda-80-Peta-trial.ttf | Extenda 70 Peta | **заголовки**; ⚠️ trial — цифры заменены значками |
| Ouvality-Regular.ttf | Ouvality | акценты строчными, **имена/фамилии с заглавной** («Месси»); **никогда не набирать капсом** |
| Montserrat-Black.ttf | Montserrat Black | **субтитры** (OFL — свободная лицензия) |
| SoyuzGrotesk-Bold.otf | Soyuz Grotesk | **субтитры** |

Рендер (`videoagent/render.py`) берёт отсюда шрифты автоматически (`fontsdir`), субтитры по умолчанию — Druk Wide Cyr строчными (`--sub-font montserrat|soyuz` — другие).
