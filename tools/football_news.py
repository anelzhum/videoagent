#!/usr/bin/env python3
"""Футбольные новости из RSS с точным временем выхода и отправка в Telegram.

  python3 tools/football_news.py fetch --minutes 70     # свежие новости, JSON
  python3 tools/football_news.py send --file post.txt   # отправить текст в чат

Для send нужны переменные окружения TELEGRAM_BOT_TOKEN и TELEGRAM_CHAT_ID.
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

FEEDS = {
    "BBC": "https://feeds.bbci.co.uk/sport/football/rss.xml",
    "Guardian": "https://www.theguardian.com/football/rss",
    "Sky Sports": "https://www.skysports.com/rss/12040",
    "ESPN": "https://www.espn.com/espn/rss/soccer/news",
    "Mundo Deportivo": "https://www.mundodeportivo.com/rss/futbol.xml",
    "Спорт-Экспресс": "https://www.sport-express.ru/services/materials/news/football/se/",
    "AS": "https://feeds.as.com/mrss-s/pages/as/site/as.com/section/futbol/portada/",
    "Football Italia": "https://football-italia.net/feed/",
    "Чемпионат": "https://www.championat.com/rss/news/football/",
}
LIMIT = 4096  # предел длины сообщения Telegram


def clean(text):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(text or ""))).strip()


def read_feed(source, url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        root = ET.fromstring(r.read())
    out = []
    for it in root.iter("item"):
        try:
            when = parsedate_to_datetime(it.findtext("pubDate"))
        except (TypeError, ValueError):
            continue  # без времени выхода свежесть не проверить
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        out.append({
            "source": source,
            "published_utc": when.astimezone(timezone.utc).isoformat(timespec="minutes"),
            "title": clean(it.findtext("title")),
            "summary": clean(it.findtext("description"))[:400],
            "link": (it.findtext("link") or "").strip(),
        })
    return out


def fetch(minutes):
    def one(kv):
        try:
            return kv[0], read_feed(*kv), None
        except Exception as e:  # одна упавшая лента не должна ломать остальные
            return kv[0], [], f"{type(e).__name__}: {e}"

    now = datetime.now(timezone.utc)
    since = now - timedelta(minutes=minutes)
    fresh = {}
    with ThreadPoolExecutor(8) as ex:
        for name, items, err in ex.map(one, FEEDS.items()):
            print(f"{name}: {err or str(len(items)) + ' записей'}", file=sys.stderr)
            for i in items:
                if since <= datetime.fromisoformat(i["published_utc"]) <= now:
                    fresh.setdefault(i["link"], i)
    return sorted(fresh.values(), key=lambda i: i["published_utc"], reverse=True)


def split(text):
    parts, cur = [], ""
    for line in text.strip().splitlines(keepends=True):
        while len(line) > LIMIT:
            if cur:
                parts.append(cur)
                cur = ""
            parts.append(line[:LIMIT])
            line = line[LIMIT:]
        if len(cur) + len(line) > LIMIT:
            parts.append(cur)
            cur = ""
        cur += line
    return parts + ([cur] if cur.strip() else [])


def send(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        sys.exit("Нет TELEGRAM_BOT_TOKEN или TELEGRAM_CHAT_ID в переменных окружения")
    for part in split(text):
        body = json.dumps({"chat_id": chat, "text": part,
                           "link_preview_options": {"is_disabled": True}}).encode()
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", body,
                                     {"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=30).read()
        except urllib.error.HTTPError as e:
            sys.exit(f"Telegram отказал ({e.code}): {e.read().decode()}")
    print("Отправлено")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("fetch").add_argument("--minutes", type=int, default=70)
    s.add_parser("send").add_argument("--file", required=True)
    a = p.parse_args()
    if a.cmd == "fetch":
        print(json.dumps(fetch(a.minutes), ensure_ascii=False, indent=1))
    else:
        send(open(a.file, encoding="utf-8").read())
