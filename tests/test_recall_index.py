"""Read-only retrieval, two distinct pointer hops and their transaction boundaries."""
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import core
import recall


class RecallIndexTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name).resolve()
        env = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home))
        env.start()
        self.addCleanup(env.stop)
        self.root = self.home / "personal"
        self.path = self.root / "core.sqlite3"
        self.cmd("init")

    def cmd(self, *args, text=None):
        stream = io.BytesIO(text.encode("utf-8")) if text is not None else None
        return core.run(["--home", str(self.root), *map(str, args)], stream)

    def add(self, statement, quote=None, event="one", key="gift", pending=False):
        payload = {"scope":"family", "key":key, "kind":"decision",
                   "statement":statement, "basis":"explicit", "event":event,
                   "evidence":quote or statement}
        return self.cmd("observe" if pending else "capture", text=json.dumps(payload))["id"]

    def find(self, query):
        return self.cmd("recall", text=query)["results"]

    def snapshot(self):
        return {p.name:p.read_bytes() for p in self.root.iterdir()}

    def test_pointer_targets_evidence_and_read_never_mutates(self):
        summary, quote = "生日礼物选定了画册。", "给妈妈买一本海鸟摄影集，她喜欢看白鹭。"
        record = self.add(summary, quote)
        self.cmd("pause")
        before = self.snapshot()
        for query in ("画册", "白鹭", "母亲", "#" + str(record)):
            hit, = self.find(query)
            self.assertEqual(hit["id"], record)
            self.assertEqual(hit["source"], "confirmed")
            for private in ("event", "scope", "key", "path", "captured_at", "session_id"):
                self.assertNotIn(private, hit)
        self.assertEqual(self.cmd("source", record)["text"], quote)
        self.assertEqual(self.find("虚构内容ZX9991"), [])
        self.assertEqual(self.snapshot(), before)
        with sqlite3.connect(self.path) as db:
            # The first lookup must be possible without access to ANY text table.
            def allow_index(action, table, *unused):
                if action == sqlite3.SQLITE_READ and table not in ("recall_terms", "recall_sources"):
                    return sqlite3.SQLITE_DENY
                return sqlite3.SQLITE_OK
            db.set_authorizer(allow_index)
            best, = recall.locate(db, recall.interpret("海鸟"), 1)
            self.assertEqual(best[1], record)
            self.assertEqual(quote[best[2]:best[2]+2], "海鸟")
            self.assertEqual(db.execute("SELECT DISTINCT typeof(token) FROM recall_terms").fetchall(), [("blob",)])

    def test_pending_dismissed_replaced_and_deleted_pointers(self):
        first = self.add("灯塔明信片")
        other = self.add("海盐汽水", event="two", pending=True)
        self.assertEqual(self.find("海盐"), [])
        self.assertEqual(self.cmd("source", other), {"error":"missing"})
        self.cmd("dismiss", other)
        self.assertEqual(self.find("海盐"), [])
        new = self.add("橙色风筝", event="three", pending=True)
        self.assertEqual(self.find("灯塔")[0]["id"], first)
        self.cmd("confirm", new)
        for query in ("灯塔", "#" + str(first), "海盐"):
            self.assertEqual(self.find(query), [])
        self.assertEqual(self.cmd("source", first), {"error":"missing"})
        self.assertEqual(self.find("风筝")[0]["id"], new)
        self.cmd("forget", "--scope", "family", "--key", "gift")
        self.assertEqual(self.cmd("source", new), {"error":"missing"})
        self.assertEqual(self.find("风筝"), [])
        with sqlite3.connect(self.path) as db:
            for table in ("recall_terms", "recall_sources"):
                self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0)
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertNotIn("风筝".encode(), self.path.read_bytes())
        self.assertGreater(self.add("新的卡片", event="four"), new)

    def test_upgrade_backfills_active_only_and_is_idempotent(self):
        good = self.add("曙光号行李牌")
        self.add("雪松号行李牌", event="two", pending=True)
        with sqlite3.connect(self.path) as db:
            for item in ("recall_terms", "recall_sources"):
                db.execute("DROP TABLE " + item)
            db.execute("DROP TRIGGER recall_retire")
        before = self.snapshot()
        self.assertEqual(self.cmd("recall", text="行李牌"), {"error":"unindexed"})
        self.assertEqual(self.snapshot(), before)
        self.cmd("init")
        self.cmd("init")
        hit, = self.find("行李牌")
        self.assertEqual(hit["id"], good)
        self.assertEqual(self.find("雪松"), [])
        self.assertEqual(before["PERSONA.md"], self.snapshot()["PERSONA.md"])

    def test_write_rolls_back_if_pointer_publication_fails(self):
        first = self.add("红色气球")
        with patch.object(recall, "refresh", side_effect=sqlite3.DatabaseError("simulated")):
            with self.assertRaises(sqlite3.DatabaseError):
                self.add("黑色幕布", event="two")
        self.assertEqual(self.find("气球")[0]["id"], first)
        self.assertEqual(self.find("幕布"), [])
        self.assertNotIn("幕布", (self.root / "PERSONA.md").read_text(encoding="utf-8"))

    def test_input_limits_and_no_accidental_listing(self):
        self.add("我们去看日出。")
        for text in ("", "  ", "字" * 257, "🙂" * 257):
            self.assertEqual(self.cmd("recall", text=text), {"error":"invalid"})
        for text in ("*", "%", "你还记得吗", "what is my", "111111"):
            self.assertEqual(self.find(text), [])
        self.assertEqual(self.cmd("source", 0), {"error":"invalid"})
        self.assertEqual(self.cmd("source", 1, "--offset", -1), {"error":"invalid"})
        self.assertEqual(self.cmd("source", 1, "--offset", 999), {"error":"missing"})
        for i in range(7):
            self.add("午后看日出" + str(i), key="q" + str(i))
        self.assertEqual(len(self.find("日出")), 5)

    def test_independent_archive_and_foreign_evidence_cannot_be_resolved(self):
        record = self.add("南极的磷虾")
        second = self.add("加拿大的枫叶", key="other")
        other = ["--home", str(self.home / "another")]
        core.run(other + ["init"])
        self.assertEqual(core.run(other + ["recall"], io.BytesIO("磷虾".encode())), {"results":[]})
        self.assertEqual(core.run(other + ["source", str(record)]), {"error":"missing"})
        with sqlite3.connect(self.path) as db:
            db.execute("""UPDATE recall_sources SET evidence_id=(SELECT id FROM evidence WHERE record_id=?)
                          WHERE record_id=?""", (second,record))
        self.assertEqual(self.cmd("source", record), {"error":"missing"})
        self.assertEqual(self.find("磷虾"), [])

    def test_exact_id_and_numeric_keyword_have_distinct_meanings(self):
        one = self.add("第一次参加了接力赛。")
        two = self.add(f"编号是 {one}。", key="second")
        self.assertEqual(self.find(str(one))[0]["id"], two)
        self.assertEqual(self.find("#" + str(one))[0]["id"], one)

    def test_later_dense_passage_wins_over_an_isolated_mention(self):
        original = "最初说起纸船。\n" + ("缓慢的旅途。\n" * 780) + "父亲在海边给我折了一只纸船。"
        data = {"scope":"self.manual", "key":"note-synthetic", "kind":"note",
                "statement":original, "basis":"explicit", "event":"weekend", "evidence":""}
        ident = self.cmd("capture", text=json.dumps(data, ensure_ascii=False))["id"]
        hit, = self.find("纸船 爸爸")
        self.assertIn("父亲在海边", hit["snippet"])
        self.assertGreater(hit["offset"], 0)
        page = self.cmd("source", ident, "--offset", hit["offset"])
        self.assertIn("折了一只纸船", page["text"])
