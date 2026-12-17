"""Read the materialized Markdown directly as a person would, using temporary stores."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).resolve().parents[1] / "persona-core/scripts/core.py"


class OfflineCardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "我的卡"
        self.card = self.root / "PERSONA.md"

    def cli(self, *args, data=None, ok=True):
        proc = subprocess.run([sys.executable, "-B", str(CLI), "--home", str(self.root), *map(str, args)],
                              input=json.dumps(data, ensure_ascii=False) if data else "",
                              text=True, capture_output=True, timeout=15)
        if ok:
            self.assertEqual(proc.returncode, 0, proc.stderr)
            return json.loads(proc.stdout)
        self.assertNotEqual(proc.returncode, 0)
        return json.loads(proc.stderr)["error"]

    def signal(self, event="t1", text="我习惯先和同伴谈妥节奏，因为想给交流留出时间。", **fields):
        return {"scope": "travel.family", "key": "pace", "kind": "value", "event":event, "basis": "explicit",
                "statement": text, "evidence": "不必把这段私有佐证全文复制到卡上。", **fields}

    def test_capture_updates_file_without_extra_commands(self):
        self.assertFalse(self.cli("status")["initialized"])
        self.assertFalse(self.root.exists())
        self.cli("init")
        self.assertTrue(self.card.is_file())
        self.assertEqual(self.cli("card")["path"], str(self.card.resolve()))
        first = self.signal()
        initial = self.cli("capture", data=first)
        self.assertEqual(initial["status"], "active")
        content = self.card.read_text()
        self.assertIn(first["statement"], content)
        self.assertIn(first["scope"], content)
        self.assertNotIn(first["evidence"], content)
        self.assertNotIn(first["event"], content)
        self.assertIn("What matters to me", content)
        if os.name != "nt":
            self.assertEqual(self.card.stat().st_mode & 0o077, 0)
        with self.card.open("a", encoding="utf-8") as notes:
            notes.write("这行手写的备注只留给自己。\n")
        revised = self.signal("t2", "家庭出游时，我现在更看重随时停下看风景。")
        self.cli("capture", data=revised)
        self.assertIn(revised["statement"], self.card.read_text())
        self.assertNotIn(first["statement"], self.card.read_text())
        self.assertIn("这行手写的备注", self.card.read_text())
        self.assertEqual(self.cli("capture", data=first)["status"], "superseded")
        self.cli("pause")
        self.assertIn("paused", self.cli("capture", data=self.signal("paused"), ok=False))
        self.cli("forget", "--scope", first["scope"], "--key", first["key"])
        self.assertNotIn(revised["statement"], self.card.read_text())
        self.assertIn("这行手写的备注", self.card.read_text())
        self.cli("resume")
        self.assertEqual(self.cli("capture", data=revised)["status"], "forgotten")
        self.assertNotIn(revised["statement"], self.card.read_text())
        self.assertEqual(self.cli("capture", data={**revised, "event": "new-turn"})["status"], "active")

    def test_card_language_only_changes_on_refresh_and_keeps_personal_text(self):
        self.cli("init", "--ai-language", "zh-CN")
        self.cli("capture", data=self.signal())
        original = self.card.read_bytes()
        self.assertIn("## 我明确表达或确认过的内容".encode(), original)
        start = b"<!-- tecillas:generated "
        end = b"<!-- /tecillas:generated -->"
        title = b"# Private journal\r\n\r\n"
        personal = title + start + original.split(start)[1] + b"  My own note.\r\n"
        self.card.write_bytes(personal)
        partial = self.root / ".persona-card-abc12345"
        partial.write_bytes(original.partition(end)[0])
        self.cli("ai-language", "zh-Hant")
        self.assertEqual(self.card.read_bytes(), personal)
        self.cli("card")
        refreshed = self.card.read_bytes()
        self.assertTrue(refreshed.startswith(title + start))
        self.assertEqual(refreshed.partition(end)[2], personal.partition(end)[2])
        self.assertIn("## 我明確表達或確認過的內容".encode(), refreshed)
        self.assertIn(self.signal()["statement"].encode(), refreshed)
        self.assertFalse(partial.exists())

    def test_inference_pending_and_legacy_observe_unchanged(self):
        self.cli("init")
        guess = self.signal("g1", "可能偏好提前购票。", basis="observed")
        item = self.cli("capture", data=guess)
        self.assertEqual(item["status"], "pending")
        confirmed, pending = self.card.read_text().split("## For my review")
        self.assertIn(guess["statement"], pending)
        self.assertNotIn(guess["statement"], confirmed)
        self.assertEqual(self.cli("context","--scope",guess["scope"])["rules"], [])
        self.cli("dismiss", item["id"])
        self.assertEqual(self.cli("capture", data={**guess,"basis":"explicit"})["status"], "dismissed")
        self.assertNotIn(guess["statement"], self.card.read_text())
        manual = self.cli("observe",data=self.signal("m1", "改用书面沟通。"))
        self.assertEqual(manual["status"], "pending")
        self.cli("confirm", manual["id"])
        self.assertIn("改用书面沟通。", self.card.read_text().split("## For my review")[0])

    def test_concurrent_publication_and_legacy_regeneration(self):
        self.cli("init")
        # Exercise a real legacy table with no timestamp column.
        with sqlite3.connect(self.root / "core.sqlite3") as db:
            db.execute("ALTER TABLE evidence RENAME COLUMN captured_at TO legacy_time")
        items = [self.signal(f"turn{i}", f"第{i}项选择。", key=f"key{i}", kind="experience") for i in range(10)]
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(lambda item: self.cli("capture", data=item), items))
        content = self.card.read_text()
        for item in items:
            self.assertEqual(content.count(item["statement"]), 1)
        self.card.unlink()
        self.assertEqual(self.cli("card")["active"], 10)
        self.assertEqual(self.card.read_text(), content)

    def test_conflicts_are_preserved_and_failed_writes_can_be_retried(self):
        self.cli("init")
        self.card.write_text("owner's independent note")
        item = self.signal()
        self.assertIn("committed", self.cli("capture", data=item, ok=False))
        self.assertEqual(self.card.read_text(), "owner's independent note")
        self.card.rename(self.root / "note.md")
        self.assertTrue(self.cli("capture",data=item)["duplicate"])
        self.assertEqual(self.card.read_text().count(item["statement"]), 1)
        self.card.write_text(self.card.read_text().replace(item["statement"],"manually edited content"))
        self.assertIn("edited", self.cli("card",ok=False))
        self.assertIn("manually edited content", self.card.read_text())
        self.card.unlink()
        self.card.symlink_to(self.root / "note.md")
        self.assertIn("regular", self.cli("card",ok=False))
        self.assertEqual((self.root / "note.md").read_text(), "owner's independent note")

    def test_quiz_is_optional_and_its_answer_refreshes_the_right_section(self):
        self.cli("init")
        self.assertEqual(self.cli("quiz-settings")["daily"], 0)
        self.cli("quiz-settings", "--daily", 1)
        question = self.cli("quiz-offer")["question"]
        answer = self.cli("quiz-answer", question["id"], "--text", "我的虚构测试答案")
        confirmed, pending = self.card.read_text().split("## For my review")
        self.assertIn("我的虚构测试答案", pending)
        self.assertNotIn("我的虚构测试答案", confirmed)
        self.cli("confirm", answer["id"])
        self.assertIn("我的虚构测试答案", self.card.read_text().split("## For my review")[0])
        self.cli("forget", "--scope", answer["scope"], "--key", answer["key"])
        self.assertNotIn("我的虚构测试答案", self.card.read_text())


if __name__ == "__main__":
    unittest.main()
