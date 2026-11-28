"""Модель проекта: сцены, кадры (shots), тайминги. Хранится в project.json,
который можно править руками между шагами plan -> fetch -> render."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Shot:
    """Один кусок видеоряда внутри сцены."""
    start: float = 0.0          # время на таймлайне ролика, сек
    end: float = 0.0
    query: str = ""             # поисковый запрос
    url: str = ""               # конкретная ссылка (TikTok/Instagram/YouTube/любой сайт)
    source_start: float | None = None  # с какой секунды брать фрагмент в исходнике
    file: str = ""              # скачанный файл (заполняет fetch)
    file_start: float = 0.0     # с какой секунды брать кадр внутри скачанного файла
    origin: str = ""            # откуда взят: страница-источник
    candidates: list[dict] = field(default_factory=list)  # что ещё нашлось
    blur: list[list[float]] = field(default_factory=list)  # области размытия [x, y, w, h] в долях кадра (логотипы букмекеров)

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass
class Scene:
    index: int
    text: str
    query: str = ""
    sources: list[str] = field(default_factory=list)  # youtube, pexels, pixabay, ...
    url: str = ""
    source_start: float | None = None
    fixed_duration: float | None = None
    voice: str = ""             # свой голос для сцены, напр. sv-SE-MattiasNeural
    start: float = 0.0
    end: float = 0.0
    shots: list[Shot] = field(default_factory=list)

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


@dataclass
class Settings:
    width: int = 1080
    height: int = 1920
    fps: int = 30
    voice: str = "ru-RU-DmitryNeural"
    rate: str = "+0%"
    tts: str = "edge"           # edge (бесплатно) или elevenlabs
    eleven_voice: str = ""      # voice_id или имя голоса ElevenLabs
    eleven_model: str = "eleven_v3"   # самая выразительная модель
    audio: str = ""             # своя озвучка вместо TTS
    music: str = ""
    music_volume: float = 0.12  # устарело, оставлено для старых project.json
    music_db: float = -7.0      # музыка после выравнивания до −14 LUFS: на 7 дБ тише голоса (владелец: громче, 2026-11-28)
    tail: float = 1.5           # секунд после последнего слова: ролик не обрывается (правило владельца)
    max_shot: float = 4.0       # длинные сцены режем на несколько кадров
    sources: list[str] = field(default_factory=lambda: ["pexels", "youtube"])
    subtitles: bool = True
    fit: str = "crop"           # crop — заполнить кадр; blur — вписать на размытом фоне
    font: str = "auto"          # auto = Druk Wide Cyr из fonts/, иначе DejaVu Sans
    font_size: int = 0          # 0 = авто
    subs_hide: list[list[float]] = field(default_factory=list)  # [начало, конец] сек: без субтитров (на экране крупный заголовок)
    words_per_second: float = 2.6  # если нет озвучки
    max_source_minutes: float = 30.0


@dataclass
class Project:
    title: str
    settings: Settings
    scenes: list[Scene]
    voice_file: str = ""
    words: list[Word] = field(default_factory=list)
    total: float = 0.0

    # ---- сериализация ----
    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")

    @staticmethod
    def load(path: Path) -> "Project":
        d = json.loads(path.read_text(encoding="utf-8"))
        scenes = []
        for s in d["scenes"]:
            shots = [Shot(**sh) for sh in s.pop("shots", [])]
            scenes.append(Scene(**s, shots=shots))
        return Project(
            title=d["title"],
            settings=Settings(**d["settings"]),
            scenes=scenes,
            voice_file=d.get("voice_file", ""),
            words=[Word(**w) for w in d.get("words", [])],
            total=d.get("total", 0.0),
        )
