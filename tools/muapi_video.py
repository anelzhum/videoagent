#!/usr/bin/env python3
"""Видео через MuAPI (Seedance) по промпту и картинкам-образцам.

Ключ хранится в секретах окружения (api.muapi.ai, заголовок x-api-key), прокси подставляет его сам.

  python3 tools/muapi_video.py balance
  python3 tools/muapi_video.py price prompt.txt --image a.jpg --image b.jpg --seconds 20
  python3 tools/muapi_video.py run   prompt.txt --image a.jpg --image b.jpg --seconds 20 --max-usd 3 --out out.mp4
  python3 tools/muapi_video.py get   <request_id> --out out.mp4     # забрать уже оплаченное видео

run платный: сначала узнаёт цену и не запускает, если она выше --max-usd.
"""
import argparse, json, os, subprocess, sys, time

API = "https://api.muapi.ai/api/v1"
KEY = os.environ.get("MUAPI_API_KEY", "proxy-injected")


def curl(*args):
    r = subprocess.run(["curl", "-sS", "-m", "180", "-H", f"x-api-key: {KEY}", *args],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr.strip())
    try:
        data = json.loads(r.stdout)
    except ValueError:
        raise RuntimeError(f"ответ не JSON: {r.stdout[:300]}")
    if isinstance(data, dict) and data.get("detail"):
        raise RuntimeError(f"MuAPI: {data['detail']}")
    return data


def post(path, body):
    return curl("-X", "POST", "-H", "Content-Type: application/json", "-d", json.dumps(body), f"{API}/{path}")


def upload(path):
    data = curl("-F", f"file=@{path}", f"{API}/upload_file")
    url = data.get("url") or data.get("file_url") or (data.get("data") or {}).get("url")
    if not url:
        raise RuntimeError(f"нет ссылки после загрузки {path}: {data}")
    return url


def fetch(request_id, out):
    fails = 0
    while True:
        try:
            res = curl(f"{API}/predictions/{request_id}/result")
            fails = 0
        except RuntimeError as e:
            fails += 1
            if fails > 5:
                sys.exit(f"{e}\nВидео оплачено, забрать позже: get {request_id}")
            time.sleep(10)
            continue
        status = res.get("status")
        if status == "completed":
            url = res["outputs"][0]
            subprocess.run(["curl", "-sSfL", "-m", "300", "-o", out, url], check=True)
            print(f"готово: {out}\n{url}")
            return
        if status in ("failed", "cancelled"):
            sys.exit(f"{status}: {res.get('error')}")
        print(status, flush=True)
        time.sleep(10)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["balance", "price", "run", "get"])
    p.add_argument("target", nargs="?", help="файл промпта или request_id")
    p.add_argument("--image", action="append", default=[])
    p.add_argument("--audio", action="append", default=[], help="образец голоса, в промпте @Audio1")
    p.add_argument("--model", default="seedance-2.6-flash-reference-to-video")
    p.add_argument("--resolution", default="720p")
    p.add_argument("--seconds", type=int, default=20)
    p.add_argument("--max-usd", type=float)
    p.add_argument("--out", default="work/muapi.mp4")
    a = p.parse_args()

    if a.cmd == "balance":
        print(json.dumps(curl(f"{API}/account/balance"), ensure_ascii=False))
        return
    if not a.target:
        p.error("нужен файл промпта или request_id")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    if a.cmd == "get":
        fetch(a.target, a.out)
        return

    body = {"prompt": open(a.target, encoding="utf-8").read().strip(), "duration": a.seconds,
            "resolution": a.resolution, "aspect_ratio": "9:16", "images_list": a.image, "audios_list": a.audio}
    cost = post(f"models/{a.model}/estimate-cost", body)["cost"]
    print(f"{a.model} {a.resolution} {a.seconds} с: ${cost}")
    if a.cmd == "price":
        return
    if a.max_usd is None or cost > a.max_usd:
        sys.exit(f"не запускаю: цена ${cost}, разрешено --max-usd {a.max_usd}")
    body["images_list"] = [upload(i) for i in a.image]
    body["audios_list"] = [upload(i) for i in a.audio]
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
