#!/usr/bin/env python3
"""Картинки через MuAPI (GPT Image - модель картинок ChatGPT, Nano Banana, Seedream) по промпту и образцам. Ключ и баланс те же, что у muapi_video.py.

  python3 tools/muapi_image.py price prompt.txt --image stil.jpg --image geroi.jpg
  python3 tools/muapi_image.py run   prompt.txt --image stil.jpg --image geroi.jpg --max-usd 0.3 --out work/geroi.png
  python3 tools/muapi_image.py get   <request_id> --out work/geroi.png

run платный: только после «да» владелицы на цену, выше --max-usd не запускается. Порядок --image = Image 1, Image 2...
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_video import API, curl, fetch, post, upload


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["price", "run", "get"])
    p.add_argument("target", help="файл промпта или request_id")
    p.add_argument("--image", action="append", default=[])
    p.add_argument("--model", default="gpt-image-2.6-sunburst-image-to-image")
    p.add_argument("--resolution", default="1K")
    p.add_argument("--quality", default="high", help="только для gpt-image")
    p.add_argument("--max-usd", type=float)
    p.add_argument("--out", default="work/muapi.png")
    a = p.parse_args()
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    if a.cmd == "get":
        return fetch(a.target, a.out)
    body = {"prompt": open(a.target, encoding="utf-8").read().strip(), "resolution": a.resolution, "images_list": []}
    body["size" if a.model.startswith("nano") else "aspect_ratio"] = "9:16"
    if a.model.startswith("gpt"):
        body["quality"] = a.quality
    # цену узнаём без самих картинок: на сервер уходят только условные ссылки
    ask = {**body, "prompt": "price", "images_list": [f"https://example.com/{i}.jpg" for i in range(len(a.image))]}
    cost = post(f"models/{a.model}/estimate-cost", ask)["cost"]
    print(f"{a.model} {a.resolution} {body.get('quality', '')}: ${cost}")
    if a.cmd == "price":
        return
    if a.max_usd is None or cost > a.max_usd:
        sys.exit(f"не запускаю: цена ${cost}, разрешено --max-usd {a.max_usd}")
    body["images_list"] = [upload(i) for i in a.image]
    res = post(a.model, body)
    rid = res.get("request_id") or res.get("id")
    if not rid:
        sys.exit(f"нет request_id: {res}")
    with open(a.out + ".request_id", "w") as f:
        f.write(rid)
    print("request_id:", rid, flush=True)
    fetch(rid, a.out)


if __name__ == "__main__":
    main()
