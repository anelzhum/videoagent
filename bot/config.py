"""Настройки бота: всё берётся из переменных окружения (на сервере — файл bot/.env)."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
env = os.environ.get


def ids(name, default=""):
    return {int(x) for x in env(name, default).replace(",", " ").split()}


TOKEN = env("TELEGRAM_BOT_TOKEN", "")
API = env("TELEGRAM_API", "https://api.telegram.org")
# Бот работает ТОЛЬКО в этих чатах. Пусто = никому не доступен, отвечает лишь на /id.
ALLOWED = ids("ALLOWED_CHAT_IDS")
# Рабочий чат команды: пока идёт тест, бот туда не пишет, даже если его id случайно вписали выше (решение владельца).
FORBIDDEN = ids("FORBIDDEN_CHAT_IDS", "-1002002576337")

DATA = Path(env("DATA_DIR", str(ROOT / "work/bot")))          # база бота
JOBS = Path(env("JOBS_DIR", str(ROOT / "projects/kz")))       # папки роликов
AGENT_USER = env("AGENT_USER", "")                             # на сервере Claude работает под отдельным пользователем

DAILY_LIMIT = int(env("DAILY_LIMIT", "6"))                     # роликов за 24 часа на всех
MAX_CHARS = int(env("MAX_CHARS", "600"))                       # символов озвучки на ролик
SCRIPT_USD = env("SCRIPT_BUDGET_USD", "3")                     # потолок трат Claude на сценарий
BUILD_USD = env("BUILD_BUDGET_USD", "10")                      # ... и на кадры с монтажом
MODEL = env("CLAUDE_MODEL", "")
TTS = env("TTS", "eleven")                                     # eleven — голос Артура; edge — бесплатный голос для проверки
APPROVE = env("APPROVE_SCRIPT", "1") == "1"                    # показывать сценарий до озвучки

LANGS = {"ru": "🇷🇺 Русский", "kk": "🇰🇿 Казахский"}
RUBRICS = {
    "auto": ("🎲 Выбери сам", "любая рубрика, которая по статистике (STATS.md) работает лучше всего"),
    "kid": ("👶 Детство звезды", "трогательная история детства футболиста: трудности и путь к славе"),
    "mom": ("❤️ Мама звезды", "история о маме или семье футболиста и её роли в его пути"),
    "home": ("🌍 Наши в Европе", "футболисты из Казахстана, Кыргызстана, Узбекистана в европейских клубах"),
    "doubt": ("💪 Его недооценивали", "в футболиста не верили, а он доказал обратное"),
    "coach": ("📋 Тренеры", "неожиданная человеческая история известного тренера"),
}
