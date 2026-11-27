"""Поисковые запросы для видеоряда.

Приоритет: подсказка из сценария [поиск: ...] -> Claude (если есть ключ API
и пакет anthropic) -> простые ключевые слова из текста сцены."""
from __future__ import annotations

import json
import os
import re

from .project import Scene

_STOP = set("""
и в во не что он на я с со как а то все она так его но да ты к у же вы за бы по только
ее мне было вот от меня еще нет о из ему теперь когда даже ну вдруг ли если уже или ни быть был
него до вас нибудь опять уж вам ведь там потом себя ничего ей может они тут где есть надо ней
для мы тебя их чем была сам чтоб без будто чего раз тоже себе под будет ж тогда кто этот того
потому этого какой совсем ним здесь этом один почти мой тем чтобы нее сейчас были куда зачем
всех никогда можно при наконец два об другой хоть после над больше тот через эти нас про всего
них какая много разве три эту моя впрочем хорошо свою этой перед иногда лучше чуть том нельзя
такой им более всегда конечно всю между это эта эти свой свои своих который которые которая
the a an of to in on and or is are was were be been it this that with for as at by from your you
""".split())


def keyword_query(text: str, n: int = 3) -> str:
    words = re.findall(r"[\wёЁ-]+", text.lower())
    words = [w for w in words if w not in _STOP and len(w) > 2 and not w.isdigit()]
    seen: list[str] = []
    for w in sorted(words, key=len, reverse=True):
        if w not in seen:
            seen.append(w)
        if len(seen) == n:
            break
    # сохраняем порядок слов как в тексте
    return " ".join(dict.fromkeys(w for w in words if w in seen))


_SCHEMA = {
    "type": "object",
    "properties": {
        "scenes": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "index": {"type": "integer"},
                    "query": {"type": "string"},
                    "alt": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["index", "query", "alt"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["scenes"],
    "additionalProperties": False,
}

_PROMPT = """Ты — монтажёр. Для каждой сцены сценария придумай поисковый запрос для стокового
видео/YouTube, который даст подходящий видеоряд (b-roll). Запрос на английском, 2–5 слов,
описывает то, что ВИДНО в кадре (объекты, действие, место, атмосфера), а не абстракции.
Дай также 2 альтернативных запроса в alt. Общая тема ролика: {title}

Сцены:
{scenes}"""


def claude_queries(title: str, scenes: list[Scene]) -> dict[int, list[str]]:
    """Возвращает {index: [query, alt1, alt2]} или {} если Claude недоступен."""
    try:
        import anthropic
    except ImportError:
        return {}
    if not (os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN")):
        return {}
    client = anthropic.Anthropic()
    listing = "\n".join(f"{s.index}: {s.text}" for s in scenes)
    try:
        # fallbacks="default": если модель откажет по safety-классификатору,
        # API сам повторит запрос на запасной модели.
        resp = client.beta.messages.create(
            model="claude-opus-5-5",
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": _SCHEMA}},
            messages=[{"role": "user", "content": _PROMPT.format(title=title, scenes=listing)}],
        )
    except anthropic.APIError as e:
        print(f"  ! Claude недоступен ({e.__class__.__name__}), беру ключевые слова")
        return {}
    if resp.stop_reason == "refusal":
        return {}
    text = next((b.text for b in resp.content if b.type == "text"), "")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {}
    return {int(s["index"]): [s["query"], *s.get("alt", [])] for s in data.get("scenes", [])}


def assign_queries(title: str, scenes: list[Scene], use_claude: bool = True) -> dict[int, list[str]]:
    """Заполняет scene.query там, где он не задан. Возвращает альтернативы."""
    need = [s for s in scenes if not s.query and not s.url]
    alts: dict[int, list[str]] = {}
    if need and use_claude:
        alts = claude_queries(title, need)
    for s in need:
        if s.index in alts:
            s.query = alts[s.index][0]
        else:
            s.query = keyword_query(s.text) or title
    return alts
