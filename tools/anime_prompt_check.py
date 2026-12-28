#!/usr/bin/env python3
"""Проверка промпта аниме-анимации до оплаты: время планов, реплики, обязательные блоки, слова, которые портят стиль.

  python3 tools/anime_prompt_check.py scripts/anime_ronaldo/prompt_A_start.txt

Правила - .claude/skills/anime/references/video.md. Код выхода 1, если есть ошибки.
"""
import re, sys

BAD = {"fluid": "плавное движение выглядит «снятым»", "sakuga": "то же", "aura": "ауры смотрятся дёшево",
       "gold trail": "шлейфы не как в аниме", "golden trail": "шлейфы не как в аниме", "particles": "частицы не как в аниме",
       "photorealistic": "нужна рисовка", "on all fours": "герой не должен лежать или ползти", "hands and knees": "герой не должен лежать или ползти",
       "wall of": "даст толпу: написать точное число людей", "crowd of players": "написать точное число людей"}
NEED = {"ANIMATION.": "нет блока ANIMATION (спокойная сцена - limited animation, живая - on twos, smear frames)", "AVOID:": "нет блока AVOID", "@Image1": "не сказано, кто на @Image1",
        "exactly as written": "не сказано говорить реплики дословно", "9:16": "не указан формат 9:16"}


def morae(line):
    s = re.sub(r"[ぁぃぅぇぉゃゅょァィゥェォャュョ]", "", re.sub(r"[、。…！？・\s]", "", line))
    kanji = len(re.findall(r"[一-鿿]", s))
    return len(s) - kanji + kanji * 1.8


def main():
    text = open(sys.argv[1], encoding="utf-8").read()
    err, warn = [], []
    err += [v for k, v in NEED.items() if k.lower() not in text.lower()]
    if m := re.search(r"\{[^}\n]*\}", text):
        err.append(f"не заполнено: {m[0]}")
    total = re.search(r"(\d+(?:\.\d+)?)-second", text)
    total = float(total[1]) if total else 0
    if not total:
        err.append("не указана длина («11-second»)")
    elif total > 15:
        warn.append(f"{total:.0f} с в одном промпте: модель сожмёт и запутается, лучше сцены по 10-15 с")
    shots = re.findall(r"^(\d+)\)\s*([\d.]+)-([\d.]+)s\b(.*)$", text, re.M)
    said = re.search(r"Exactly (\d+) shots", text)
    if not shots:
        err.append("нет планов вида «1) 0-4.5s. ...»")
    if said and int(said[1]) != len(shots):
        err.append(f"сказано {said[1]} планов, а расписано {len(shots)}")
    end = 0.0
    for n, a, b, body in shots:
        a, b = float(a), float(b)
        if abs(a - end) > .01:
            err.append(f"план {n}: начинается в {a:g}, а прошлый кончился в {end:g}")
        end = b
        lines = re.findall(r"「([^」]*)」", body)
        need = sum(morae(x) / 7 + .4 + .4 * x.count("…") for x in lines)
        if need > b - a:
            warn.append(f"план {n}: реплике нужно ~{need:.1f} с, а план {b - a:g} с")
        if len(lines) > 1:
            warn.append(f"план {n}: {len(lines)} реплики, лучше одна")
        if not lines and b - a > 5:
            warn.append(f"план {n}: {b - a:g} с без реплики, может стать скучно")
    if shots and total and abs(end - total) > .01:
        err.append(f"планы кончаются в {end:g} с, а ролик {total:g} с")
    if shots and (end / len(shots)) < 1.4:
        warn.append("планы в среднем короче 1,4 с: история может стать непонятной")
    if "「" in text and "@Audio" not in text:
        warn.append("нет образца голоса @Audio1: голос может отличаться от других сцен")
    good = re.sub(r"(?im)^AVOID:.*$|\b(?:no|never|not|without)\b[^.\n]*", "", text).lower()
    warn += [f"«{k}»: {v}" for k, v in BAD.items() if k in good]
    for x in err:
        print("ОШИБКА  ", x)
    for x in warn:
        print("обратить внимание:", x)
    print(f"{len(shots)} планов, {end:g} с, реплик {text.count('「')}." + ("" if err or warn else " Всё в порядке."))
    sys.exit(bool(err))


if __name__ == "__main__":
    main()
