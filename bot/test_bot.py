"""Проверка бота без Telegram и без трат: python3 -m unittest discover bot"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

TMP = Path(tempfile.mkdtemp())
CHAT = -500
os.environ.update(ALLOWED_CHAT_IDS=f"{CHAT} -1002002576337", FORBIDDEN_CHAT_IDS="-1002002576337", DATA_DIR=str(TMP / "db"),
                  JOBS_DIR=str(TMP / "jobs"), DAILY_LIMIT="4", TELEGRAM_BOT_TOKEN="SECRET", AGENT_USER="")
sys.path.insert(0, str(Path(__file__).parent))
import bot as B
import pipeline


class BotTest(unittest.TestCase):
    def setUp(self):
        (TMP / "db/bot.db").unlink(missing_ok=True)
        self.calls, self.fail_send, n = [], False, iter(range(100, 9999))

        def tg(method, files=None, **kw):
            if method == "sendVideo" and self.fail_send:
                raise RuntimeError("нет связи")
            self.calls.append((method, kw))
            return {"message_id": next(n)}
        self.builds = []

        def script(jid, *a):
            d = pipeline.make_dir(jid)
            (d / "script.md").write_text("## 1. Месси\n1. Раз / *два*.\n2. Три.\n", encoding="utf-8")
            return "Месси", {"description": "ОПИСАНИЕ", "sources": ["https://s"], "note": "N"}, 0.5

        def build(jid, lang, hero, fix=""):
            self.builds.append(fix)
            f = pipeline.job_dir(jid) / "v.mp4"
            f.write_bytes(b"x")
            return f, "заметка", 1.0
        for obj, name, fn in ((B, "tg", tg), (pipeline, "write_script", script), (pipeline, "build", build),
                              (pipeline, "make_voice", lambda *a: None)):
            p = mock.patch.object(obj, name, fn); p.start(); self.addCleanup(p.stop)
        self.b = B.Bot()

    def press(self, data, chat=CHAT):
        self.b.on_button({"id": "1", "data": data, "message": {"message_id": 7, "chat": {"id": chat}}})

    def text(self, t, chat=CHAT, reply=None):
        self.b.on_message({"chat": {"id": chat}, "text": t, **({"reply_to_message": {"message_id": reply}} if reply else {})})

    def status(self):
        return [r["status"] for r in self.b.s.q("SELECT status FROM jobs ORDER BY id")]

    def last_ask(self):
        return self.b.s.q("SELECT msg FROM asks")[-1]["msg"]

    def test_full_path_and_fix(self):
        self.text("/video@bot")
        self.press("go:ru:1:kid")
        self.b.step()
        self.assertEqual(self.status(), ["approve"])
        self.assertIn("Раз два.", self.calls[-1][1]["text"])
        self.press("ok:1"); self.press("ok:1")
        self.b.step()
        self.assertEqual(self.status(), ["done"])
        self.assertFalse(self.b.step())
        self.assertIn("ОПИСАНИЕ", [k.get("text") for _, k in self.calls])
        self.press("shot:1")
        self.text("7 секунда", reply=self.last_ask())
        self.b.step()
        self.assertEqual((self.status(), self.builds), (["done"], ["", "7 секунда"]))

    def test_strangers_and_work_chat_get_nothing(self):
        for chat in (-999, -1002002576337):
            self.text("/video", chat); self.press("go:ru:3:auto", chat)
        self.assertEqual((self.status(), [m for m, _ in self.calls if m != "answerCallbackQuery"]), ([], []))

    def test_other_chat_cannot_touch_job(self):
        self.press("go:ru:1:auto"); self.b.step()
        with mock.patch.object(B.C, "ALLOWED", {CHAT, -600}):
            self.press("ok:1", -600)
        self.assertEqual(self.status(), ["approve"])

    def test_daily_limit(self):
        self.press("go:ru:3:auto"); self.press("go:kk:3:auto")
        self.assertEqual(len(self.status()), 3)
        self.assertIn("осталось 1", self.calls[-1][1]["text"])

    def test_send_failure_does_not_rebuild(self):
        self.press("go:ru:1:auto"); self.b.step(); self.press("ok:1")
        self.fail_send = True; self.b.step()
        self.assertEqual(self.status(), ["failed"])
        self.fail_send = False; self.press("retry:1"); self.b.step()
        self.assertEqual((self.status(), len(self.builds)), (["done"], 1))

    def test_restart_waits_for_human(self):
        self.press("go:ru:1:auto"); self.b.s.q("UPDATE jobs SET status='building'")
        self.b.recover()
        self.assertEqual(self.status(), ["failed"])

    def test_idea(self):
        self.press("i:kk:2:mom"); self.text("про маму Мбаппе", reply=self.last_ask())
        self.assertEqual([(r["idea"], r["lang"]) for r in self.b.s.q("SELECT * FROM jobs")], [("про маму Мбаппе", "kk")] * 2)

    def test_buttons_fit_telegram_limit(self):
        for row in B.menu("kk", "3", "doubt")["inline_keyboard"]:
            for b in row:
                self.assertLessEqual(len(b["callback_data"].encode()), 64)


class SafetyTest(unittest.TestCase):
    def test_token_not_in_error(self):
        with mock.patch.object(B.requests, "post", side_effect=B.requests.ConnectionError("url/botSECRET/x")):
            with self.assertRaises(RuntimeError) as e:
                B.tg("getMe")
        self.assertNotIn("SECRET", str(e.exception))

    def test_claude_does_not_see_keys(self):
        with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "k"}):
            self.assertFalse([k for k in pipeline._env() if k.startswith(("TELEGRAM_", "ELEVENLABS_"))])

    def test_symlink_refused(self):
        d = pipeline.make_dir(777)
        (d / "a.mp4").symlink_to("/etc/passwd")
        with self.assertRaises(pipeline.StepError):
            pipeline.safe_file(d, "a.mp4")


if __name__ == "__main__":
    unittest.main()
