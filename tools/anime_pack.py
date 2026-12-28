#!/usr/bin/env python3
"""Собирает навык anime в один архив для передачи другому человеку: навык + инструменты + шрифты + примеры. Без ключей, музыки и фото людей.
Образец рисовки stil.jpg - чужой рисунок: архив передавать лично, в открытый доступ не выкладывать.

  python3 tools/anime_pack.py [work/anime_skill.zip]
"""
import os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = ".claude/skills/anime"
FILES = ["tools/muapi_video.py", "tools/muapi_image.py", "tools/anime_prompt_check.py", "tools/anime_assemble.sh", "tools/anime_upscale.py",
         "tools/anime_finish.py", "fonts/EBGaramond-Subs.ttf", "fonts/OFL-EBGaramond.txt", "fonts/ShipporiMincho-Medium.ttf", "fonts/OFL-ShipporiMincho.txt",
         *(f"scripts/anime_ronaldo/{x}" for x in ("prompt_A_start.txt", "prompt_B_goal.txt", "prompt_video_draft2.txt", "subs_kk.txt", "subs_en_kk.txt", "end_kk.txt",
                                                  "end_en_kk.txt", "final_audio.py", "final_audio_en.py", "end_voice_cut.py")),
         *(f"scripts/anime_dnevnik/{x}" for x in ("prompt_A_diary.txt", "prompt_A2_avtobus.txt", "prompt_B_save.txt", "prompt_C_genoa.txt", "image_dorabotka.txt", "image_sherkhan.txt",
                                                  "image_samira.txt", "image_samira_volosy.txt", "sherkhan_anime.jpg", "samira_anime.jpg"))]


def main():
    if not os.path.exists(f"{ROOT}/{SKILL}/assets/stil.jpg"):
        print("внимание: нет assets/stil.jpg (образец рисовки), положите его перед сборкой - в git он не хранится")
    out = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/work/anime_skill.zip"
    pairs = [(f"{SKILL}/{os.path.relpath(os.path.join(d, f), f'{ROOT}/{SKILL}')}", os.path.relpath(os.path.join(d, f), f"{ROOT}/{SKILL}"))
             for d, _, fs in os.walk(f"{ROOT}/{SKILL}") for f in fs if "__pycache__" not in d] + [(f, f) for f in FILES]
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for src, dst in pairs:
            data = open(f"{ROOT}/{src}", "rb").read()
            if not dst.endswith((".jpg", ".mp3", ".ttf")):
                t = data.decode("utf-8")
                if re.search(r"(sk-|AIza|ghp_)[A-Za-z0-9_-]{16,}|\b[0-9a-f]{64}\b", t):
                    sys.exit(f"похоже на ключ в {src}, архив не собран")
                data = t.replace(".claude/skills/anime/", "").encode()
            z.writestr(f"anime/{dst}", data)
    print(out, f"{os.path.getsize(out) / 1e6:.1f} МБ, файлов: {len(pairs)}")


if __name__ == "__main__":
    main()
