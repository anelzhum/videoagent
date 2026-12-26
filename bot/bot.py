"""Telegram-бот команды: кнопки → готовый ролик. Запуск: python3 bot/bot.py (настройка — bot/README.md)."""
import json
import sqlite3
import sys
import threading
import time
import traceback
from pathlib import Path

import requests

import config as C
import pipeline

STATUS = {"new": "⏳ в очереди", "writing": "✍️ пишу сценарий", "approve": "👀 ждёт вашего «Делаем»", "ready": "⏳ в очереди на монтаж",
          "building": "🎬 озвучка, кадры, монтаж", "done": "✅ готов", "failed": "⚠️ не получился", "cancelled": "🚫 отменён"}


class Store:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        if C.AGENT_USER:
            path.parent.chmod(0o700)
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.q("""CREATE TABLE IF NOT EXISTS jobs(id INTEGER PRIMARY KEY AUTOINCREMENT, chat INTEGER, msg INTEGER, lang TEXT,
                  rubric TEXT, idea TEXT, status TEXT, hero TEXT, description TEXT, fix TEXT DEFAULT '', cost REAL DEFAULT 0, created REAL,
                  video TEXT, note TEXT)""")
        self.q("CREATE TABLE IF NOT EXISTS asks(chat INTEGER, msg INTEGER, kind TEXT, arg TEXT, PRIMARY KEY(chat, msg))")

    def q(self, sql, *a):
        with self.lock:
            return self.db.execute(sql, a).fetchall()

    def job(self, jid):
        r = self.q("SELECT * FROM jobs WHERE id=?", jid)
        return r[0] if r else None

    def move(self, jid, old, new):
        """Меняет статус, только если он ещё прежний: двойное нажатие не запустит работу дважды."""
        with self.lock:
            return self.db.execute(f"UPDATE jobs SET status=? WHERE id=? AND status IN ({','.join('?' * len(old))})",
                                   (new, jid, *old)).rowcount == 1

    def add(self, chat, lang, rubric, idea, count):
        """Создаёт заказ целиком или ничего, если дневной лимит кончился."""
        with self.lock:
            n = self.q("SELECT COUNT(*) n FROM jobs WHERE created>?", time.time() - 86400)[0]["n"]
            if n + count > C.DAILY_LIMIT:
                return None, max(0, C.DAILY_LIMIT - n)
            return [self.db.execute("INSERT INTO jobs(chat,lang,rubric,idea,status,created) VALUES(?,?,?,?,'new',?)",
                                    (chat, lang, rubric, idea, time.time())).lastrowid for _ in range(count)], 0


def _post(url, **kw):
    try:
        return requests.post(url, **kw)
    except requests.RequestException as e:
        # в тексте ошибки requests есть адрес с токеном: наружу отдаём только её вид
        name = type(e).__name__
    raise RuntimeError(f"нет связи с Telegram ({name})")


def tg(method, files=None, **kw):
    for attempt in range(4):
        r = _post(f"{C.API}/bot{C.TOKEN}/{method}", timeout=(15, 600),
                          **({"data": {k: json.dumps(v) if isinstance(v, dict) else v for k, v in kw.items()}, "files": files}
                             if files else {"json": kw}))
        d = r.json()
        if d.get("ok"):
            return d["result"]
        if r.status_code == 429 and attempt < 3:
            time.sleep(d.get("parameters", {}).get("retry_after", 3) + 1)
            if files:
                for f in files.values():
                    f.seek(0)
            continue
        raise RuntimeError(f"Telegram {method}: {d.get('description')}")


def kb(*rows):
    return {"inline_keyboard": [[{"text": t, "callback_data": c} for t, c in row] for row in rows]}


def say(chat, text, **kw):
    return tg("sendMessage", chat_id=chat, text=text[:4000], link_preview_options={"is_disabled": True}, **kw)


def menu(lang="ru", n="1", rub="auto"):
    mark = lambda on, t: ("✅ " if on else "") + t
    st = lambda **k: "m:{lang}:{n}:{rub}".format(**{"lang": lang, "n": n, "rub": rub, **k})
    rb = [(mark(k == rub, v[0]), st(rub=k)) for k, v in C.RUBRICS.items()]
    return kb([(mark(k == lang, t), st(lang=k)) for k, t in C.LANGS.items()],
              [(mark(k == n, f"{k} видео"), st(n=k)) for k in "123"],
              *[rb[i:i + 2] for i in range(0, len(rb), 2)],
              [("💡 У меня есть идея", f"i:{lang}:{n}:{rub}")],
              [("🎬 СДЕЛАТЬ", f"go:{lang}:{n}:{rub}")])


class Bot:
    def __init__(self):
        self.s = Store(C.DATA / "bot.db")

    # ---------------------------------------------------------- сообщения и кнопки
    def allowed(self, chat):
        return chat in C.ALLOWED and chat not in C.FORBIDDEN

    def ask(self, chat, text, kind, arg):
        m = say(chat, text, reply_markup={"force_reply": True})
        self.s.q("INSERT OR REPLACE INTO asks VALUES(?,?,?,?)", chat, m["message_id"], kind, arg)

    def order(self, chat, state, idea=""):
        lang, n, rub = state.split(":")
        if lang not in C.LANGS or n not in ("1", "2", "3") or rub not in C.RUBRICS:
            return
        jobs, left = self.s.add(chat, lang, rub, idea, int(n))
        if not jobs:
            return say(chat, f"На сегодня лимит: осталось {left} из {C.DAILY_LIMIT} видео за сутки.")
        for j in jobs:
            self.show(j)

    def show(self, jid, extra="", markup=None):
        """Одно сообщение-карточка на ролик, статус меняется в нём же."""
        j = self.s.job(jid)
        text = f"Видео №{jid}{' · ' + j['hero'] if j['hero'] else ''}\n{STATUS[j['status']]}{chr(10) + extra if extra else ''}"
        if j["msg"]:
            try:
                return tg("editMessageText", chat_id=j["chat"], message_id=j["msg"], text=text[:4000], **({"reply_markup": markup} if markup else {}))
            except RuntimeError as e:
                if "not modified" in str(e):
                    return
        m = say(j["chat"], text, **({"reply_markup": markup} if markup else {}))
        self.s.q("UPDATE jobs SET msg=? WHERE id=?", m["message_id"], jid)

    def on_message(self, m):
        chat, text = m["chat"]["id"], (m.get("text") or "").strip()
        cmd = text.split("@")[0].split()[0].lower() if text.startswith("/") else ""
        if cmd == "/id" and chat not in C.FORBIDDEN:
            return say(chat, f"id этого чата: {chat}")
        if not self.allowed(chat):
            return
        if cmd in ("/start", "/video", "/menu"):
            return say(chat, "Выберите язык, количество и рубрику, потом нажмите «Сделать». Остальное сделаю сам.", reply_markup=menu())
        if cmd == "/status":
            rows = self.s.q("SELECT * FROM jobs WHERE chat=? ORDER BY id DESC LIMIT 10", chat)
            cost = self.s.q("SELECT COALESCE(SUM(cost),0) c, COUNT(*) n FROM jobs WHERE cost>0")[0]
            lines = [f"№{r['id']} {r['hero'] or ''} - {STATUS[r['status']]}" for r in rows]
            return say(chat, "\n".join(lines or ["Пока ничего не заказывали."]) + f"\n\nClaude: ${cost['c']:.2f} за {cost['n']} видео")
        re_id = (m.get("reply_to_message") or {}).get("message_id")
        a = self.s.q("SELECT * FROM asks WHERE chat=? AND msg=?", chat, re_id) if re_id and text and not cmd else []
        if a:
            self.s.q("DELETE FROM asks WHERE chat=? AND msg=?", chat, re_id)
            if a[0]["kind"] == "idea":
                self.order(chat, a[0]["arg"], text[:1500])
            else:
                jid = int(a[0]["arg"])
                self.s.q("UPDATE jobs SET fix=? WHERE id=? AND status='done'", text[:1500], jid)
                if self.s.move(jid, ["done"], "ready"):
                    self.s.q("UPDATE jobs SET msg=NULL WHERE id=?", jid)
                    self.show(jid, "Правка принята.")

    def on_button(self, c):
        m = c.get("message") or {}
        chat = m.get("chat", {}).get("id")
        try:
            tg("answerCallbackQuery", callback_query_id=c["id"])
        except RuntimeError:
            pass   # кнопку нажали, пока бот был выключен
        if not self.allowed(chat):
            return
        kind, _, arg = c.get("data", "").partition(":")
        if kind == "m":
            try:
                tg("editMessageReplyMarkup", chat_id=chat, message_id=m["message_id"], reply_markup=menu(*arg.split(":")))
            except RuntimeError as e:
                if "not modified" not in str(e):
                    raise
            return
        if kind == "go":
            # меню закрываем: второе нажатие не сделает второй заказ
            try:
                tg("editMessageText", chat_id=chat, message_id=m["message_id"], text="Заказ принят 👌 Новый - /video")
            except RuntimeError:
                return
            return self.order(chat, arg)
        if kind == "i":
            return self.ask(chat, "Напишите идею ответом на это сообщение: герой, история или просто тема.", "idea", arg)
        j = self.s.job(int(arg)) if arg.isdigit() else None
        if not j or j["chat"] != chat:
            return
        jid = j["id"]
        if kind == "ok" and self.s.move(jid, ["approve"], "ready"):
            self.show(jid)
        elif kind == "no" and self.s.move(jid, ["approve"], "cancelled"):
            self.show(jid)
        elif kind == "other" and self.s.move(jid, ["approve"], "cancelled"):
            self.show(jid)
            self.order(chat, f"{j['lang']}:1:{j['rubric']}", j["idea"])
        elif kind == "retry" and self.s.move(jid, ["failed"], "ready" if j["hero"] else "new"):
            self.show(jid)
        elif kind == "shot" and j["status"] == "done":
            self.ask(chat, f"Видео №{jid}: ответьте, на какой секунде заменить кадр. Можно добавить, на что.", "fix", str(jid))
        elif kind == "fix" and j["status"] == "done":
            self.ask(chat, f"Видео №{jid}: ответьте, что исправить. Текст и голос уже записаны, их поменять нельзя.", "fix", str(jid))

    # ---------------------------------------------------------- работа над роликами, по одному
    def step(self):
        """Берёт одно задание. Сначала сценарии: пока человек их читает, бот монтирует."""
        r = self.s.q("SELECT * FROM jobs WHERE status IN ('new','ready') ORDER BY status='ready', id LIMIT 1")
        if not r:
            return False
        j = r[0]
        jid = j["id"]
        try:
            if j["status"] == "new":
                if self.s.move(jid, ["new"], "writing"):
                    self.write(j)
            elif self.s.move(jid, ["ready"], "building"):
                self.build(j)
        except Exception as e:
            if not isinstance(e, pipeline.StepError):
                traceback.print_exc()
            self.s.q("UPDATE jobs SET status='failed', cost=cost+? WHERE id=?", getattr(e, "cost", 0), jid)
            why = str(e) if isinstance(e, pipeline.StepError) else "внутренняя ошибка, подробности в журнале сервера"
            self.show(jid, f"Причина: {why}", kb([("🔁 Попробовать ещё раз", f"retry:{jid}")]))
        return True

    def write(self, j):
        jid = j["id"]
        self.show(jid)
        used = [r["hero"] for r in self.s.q("SELECT DISTINCT hero FROM jobs WHERE hero IS NOT NULL")]
        hero, meta, cost = pipeline.write_script(jid, j["lang"], j["rubric"], j["idea"], used)
        self.s.q("UPDATE jobs SET hero=?, description=?, cost=cost+?, status=? WHERE id=?", hero, str(meta.get("description", "")), cost,
                 "approve" if C.APPROVE else "ready", jid)
        text = "\n" + pipeline.spoken(pipeline.phrases(pipeline.job_dir(jid), hero))
        src = meta.get("sources") if isinstance(meta.get("sources"), list) else []
        if src:
            text += "\n\nИсточники:\n" + "\n".join(map(str, src[:6]))
        if meta.get("note"):
            text += f"\n\n❗ {meta['note']}"
        self.show(jid, text, kb([("✅ Делаем", f"ok:{jid}")], [("🔁 Другой сценарий", f"other:{jid}"), ("🚫 Не нужно", f"no:{jid}")])
                  if C.APPROVE else None)

    def build(self, j):
        jid = j["id"]
        self.show(jid, "Обычно это самая долгая часть. Пришлю, как будет готово.")
        if j["video"]:   # уже собран, не дошла только отправка: второй раз не платим
            video, note = Path(j["video"]), j["note"]
        else:
            pipeline.make_voice(jid, j["lang"], j["hero"])
            video, note, cost = pipeline.build(jid, j["lang"], j["hero"], j["fix"])
            self.s.q("UPDATE jobs SET cost=cost+?, video=?, note=? WHERE id=?", cost, str(video), note, jid)
        if video.stat().st_size > 49 * 1024 * 1024:
            raise pipeline.StepError("файл больше 50 МБ, Telegram его не примет")
        with open(video, "rb") as f:
            tg("sendVideo", files={"video": ("video.mp4", f, "video/mp4")}, chat_id=j["chat"], width=1080, height=1920,
               supports_streaming="true", caption=f"Видео №{jid} · {j['hero']}\nПосмотрите до конца перед публикацией.\n{note}"[:1000],
               reply_markup=kb([("🖼 Заменить кадр", f"shot:{jid}"), ("✏️ Исправить", f"fix:{jid}")]))
        self.s.q("UPDATE jobs SET status='done', fix='', video=NULL WHERE id=?", jid)
        if j["description"] and not j["fix"]:
            say(j["chat"], j["description"])   # отдельным сообщением, чтобы скопировать под рилс
        self.show(jid)

    def worker(self):
        while True:
            try:
                if not self.step():
                    time.sleep(2)
            except Exception:
                traceback.print_exc()
                time.sleep(10)

    def recover(self):
        """Бот перезапустили посреди работы: сам заново не тратим, даём кнопку."""
        for r in self.s.q("SELECT id FROM jobs WHERE status IN ('writing','building')"):
            self.s.q("UPDATE jobs SET status='failed' WHERE id=?", r["id"])
            try:
                self.show(r["id"], "Причина: бот перезапускался.", kb([("🔁 Попробовать ещё раз", f"retry:{r['id']}")]))
            except Exception:
                traceback.print_exc()

    def handle(self, u):
        try:
            if "message" in u:
                self.on_message(u["message"])
            elif "callback_query" in u:
                self.on_button(u["callback_query"])
        except Exception:
            traceback.print_exc()

    def run(self):
        me = tg("getMe")
        tg("setMyCommands", commands=[{"command": "video", "description": "Сделать видео"}, {"command": "status", "description": "Что в работе"},
                                      {"command": "id", "description": "Узнать id чата"}])
        print(f"@{me['username']} работает, чаты: {sorted(C.ALLOWED - C.FORBIDDEN) or 'не заданы'}", flush=True)
        self.recover()
        threading.Thread(target=self.worker, daemon=True).start()
        off = 0
        while True:
            try:
                for u in tg("getUpdates", offset=off, timeout=50, allowed_updates=["message", "callback_query"]):
                    off = u["update_id"] + 1
                    self.handle(u)
            except Exception as e:
                print(e, flush=True)
                time.sleep(5)


if __name__ == "__main__":
    if not C.TOKEN:
        sys.exit("Нет TELEGRAM_BOT_TOKEN (см. bot/README.md)")
    Bot().run()
