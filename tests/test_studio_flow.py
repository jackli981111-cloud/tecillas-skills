"""Exercise the native Studio's JSON boundary in isolated synthetic profiles."""
import base64
from datetime import date, timedelta
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import core
import profile_location
import studio


def call(op, **payload):
    return studio.run(dict(op=op, **payload))


class StudioFlowTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name).resolve()
        env = patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home),
                         CODEX_HOME=str(home / ".codex"), CLAUDE_CONFIG_DIR=str(home / ".claude"))
        env.start()
        self.addCleanup(env.stop)
        self.root = home / "test-archive"
        core.run(["--home", str(self.root), "init"])
        profile_location.bind_home(SCRIPTS.parent, self.root)
        self.assertEqual(profile_location.installed_home(), self.root)

    def test_sample_page_is_a_dry_run_and_uses_the_real_chapter(self):
        sample = call("sample", texts=["小时候每逢下雨，爸爸就带我去巷口放纸船。 -t", "我不想写这段往事。 -n"])
        self.assertEqual((sample["chapter"], sample["section"]), ("小时候", "纸船"))
        self.assertEqual(sample["page"], "小时候每逢下雨，爸爸就带我去巷口放纸船。")
        self.assertFalse(call("state")["items"])

    def test_export_review_matches_redacted_copy_and_order(self):
        last = call("save", text="我叫他发信到 test@example.org。", when="2014")["id"]
        first = call("save", text="我在学校的电话是 310-555-0123。", when="2008")["id"]
        cfg = dict(ids=[last, first], title="我和 test@example.org", style="按时间讲")
        checked = call("scan", **cfg)
        preview = checked["preview"]
        self.assertNotIn("test@example.org", str(preview))
        self.assertNotIn("310-555", str(preview))
        self.assertEqual([r["id"] for r in preview["items"]], [first, last])
        page = call("export", stamp=checked["stamp"], **cfg)["html"]
        for entry in preview["items"]:
            self.assertIn(entry["text"], page)
        self.assertIn(preview["title"], page)

    def test_preview_import_compare_follow_up_and_undo(self):
        existing = call("save", text="我小时候爱看星星。")["id"]
        first, last = "我喜欢坐火车，因为能看风景。", "我现在喜欢坐飞机，因为省时间。"
        source = [{"chat_messages": [
            {"sender": "human", "created_at": "2022-03-04", "text": first + " -t"},
            {"sender": "assistant", "text": "我替你写了这段飞机经历。"},
            {"sender": "human", "text": "我喜欢轮船。 -t -n"},
            {"sender": "human", "text": "帮我代写一段去旅行的经历。"},
            {"sender": "human", "created_at": "2025-06-07", "text": last}]}]
        data = base64.b64encode(json.dumps(source).encode()).decode()
        snapshot = lambda: {p.name: p.read_bytes() for p in self.root.iterdir() if p.is_file()}
        before = snapshot()
        preview = call("preview", name="conversations.json", data=data)
        self.assertEqual(before, snapshot())
        self.assertNotIn("替你写", str(preview))
        self.assertNotIn("轮船", str(preview))
        items = preview["items"]
        self.assertEqual([i["text"] for i in items if i["selected"]], [first, last])
        result = call("import", items=items)
        self.assertEqual(result["inserted"], 2)
        now = call("state")
        self.assertNotIn("代写", str(now))
        self.assertEqual(now["batches"][0]["batch"], result["batch"])
        self.assertEqual(now["items"][1]["source_date"], "2022-03-04")
        self.assertEqual(now["items"][1]["when"], "")
        pair = now["pairs"][0]
        ids = [pair["left"], pair["right"]]
        self.assertEqual(set(ids), set(result["ids"]))
        call("save", text="我这次赶时间，情况不同。", related=ids, reason="有点着急")
        answer = call("state")["items"][-1]
        self.assertEqual(answer["related"], ids)
        self.assertEqual(answer["reason"], "有点着急")
        call("undo", batch=result["batch"])
        self.assertEqual([r["id"] for r in call("state")["items"]], [existing])
        self.assertNotIn("赶时间", (self.root / "PERSONA.md").read_text())

    def test_private_edition_rechecks_scope_text_and_media(self):
        audio = dict(mime="audio/wav", data=base64.b64encode(b"RIFFxxxxWAVEprivate-clip").decode())
        rid = call("save", text="我和爸爸去河边放纸船。", attachment=audio)["id"]
        hidden = call("save", text="我保留了私人便签。", hidden=True)["id"]
        call("save", text="我还收着一封蓝色信件。")
        self.assertEqual(call("getMedia", id=rid), audio)
        with self.assertRaises(ValueError):
            call("scan", ids=[rid, hidden], title="家")
        selected = dict(ids=[rid], title="我和爸爸")
        audit = call("scan", **selected)
        self.assertEqual(audit["mediaCount"], 0)
        page = call("export", stamp=audit["stamp"], **selected)["html"]
        self.assertIn("纸船", page)
        for text in ("私人便签", "蓝色信件", audio["data"], "data:audio"):
            self.assertNotIn(text, page)
        with self.assertRaises(ValueError):
            call("export", stamp=audit["stamp"], media=True, **selected)
        call("edit", id=rid, draft="我和爸爸去桥头折风车。")
        with self.assertRaises(ValueError):
            call("export", stamp=audit["stamp"], **selected)
        checked = call("scan", media=True, **selected)
        page = call("export", media=True, stamp=checked["stamp"], **selected)["html"]
        self.assertIn("风车", page)
        self.assertNotIn("纸船", page)
        self.assertIn(audio["data"], page)

    def test_quiz_review_and_pause(self):
        self.assertEqual(call("state")["daily"], 0)
        call("daily", n=1)
        question = call("offer")["question"]
        self.assertEqual(call("offer")["question"], question)
        result = call("answer", id=question["id"], text="我想起那张白色明信片。", reason="记得字迹")
        self.assertEqual(result["status"], "pending")
        self.assertEqual(call("state")["items"], [])
        self.assertEqual(call("review")["candidates"][0]["id"], result["id"])
        call("confirm", id=result["id"])
        answer, = call("state")["items"]
        self.assertTrue(answer["quiz"])
        self.assertFalse(answer["inBook"])
        self.assertNotIn("白色明信片", (self.root / "mylifebook.html").read_text())
        with self.assertRaises(ValueError):
            call("scan", ids=[answer["id"]], title="仅故事")
        call("pause")
        self.assertFalse(call("state")["enabled"])
        self.assertIsNone(call("offer")["question"])
        with self.assertRaises(ValueError):
            call("save", text="我不应被记住。")
        self.assertEqual(len(call("state")["items"]), 1)
        call("resume")
        self.assertTrue(call("state")["enabled"])

    def test_future_letter(self):
        today, message = date.today(), "下次请带上绿色水壶。"
        due = today + timedelta(days=7)
        with self.assertRaises(ValueError):
            call("letter", due=today.isoformat(), text=message)
        call("letter", due=due.isoformat(), text=message)
        state = call("state")
        self.assertNotIn(message, str(state))
        self.assertEqual(state["letters"][0]["due"], due.isoformat())
        with patch.object(studio, "date", wraps=date) as clock:
            clock.today.return_value = due
            self.assertEqual(call("state")["letters"][0]["body"], message)
        call("removeLetter", id=state["letters"][0]["id"])
        self.assertEqual(call("state")["letters"], [])
