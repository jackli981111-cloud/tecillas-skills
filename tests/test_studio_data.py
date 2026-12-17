"""Synthetic archive tests for local editing, provenance and erasure."""

from datetime import date
from pathlib import Path
import sqlite3
import sys
import tempfile
from types import SimpleNamespace
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "persona-core" / "scripts"))
import core
from daily_hook import digest
import recall
import studio_data as studio


class StudioDataTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        core.initialize_schema(self.db)
        recall.prepare(self.db)

    def call(self, op, **data):
        result = studio.action(self.db, dict(op=op, **data))
        if op != "batches":
            recall.prepare(self.db)
        return result

    def items(self):
        return studio.list_items(self.db)

    def book(self):
        return [r["statement"] for r in studio.book_rows(self.db)]

    def test_upgrade_does_not_fill_in_old_dates_or_require_a_write(self):
        old = dict(scope="general", key="bread", statement="我小时候常去面包房。", event="event",
                   basis="explicit", evidence="我小时候常去面包房。", kind="experience")
        new = core.execute(self.db, SimpleNamespace(command="capture"), old)
        self.db.execute("PRAGMA query_only=ON")
        row, = self.items()
        self.assertEqual(row["added"], "")
        self.assertEqual(row["when"], "")
        self.assertEqual(self.book(), [old["statement"]])
        self.assertEqual(self.call("batches"), {"batches": []})
        self.db.execute("PRAGMA query_only=OFF")
        self.call("edit", id=new["id"], star=True)
        self.assertEqual(self.items()[0]["added"], "")
        self.assertEqual(self.db.execute("SELECT captured_at FROM evidence").fetchone()[0], None)

    def test_edit_is_non_destructive_and_hiding_is_not_forgetting(self):
        text = "我第一次学会叠纸船。"
        rid = self.call("save", text=text + " -t", when="1999-10",
                        people=["爸爸", "妈妈", "爸爸"], star=True)["id"]
        studio.record_day(self.db, rid)
        self.call("edit", id=rid, draft="我会叠纸船了。", reason="练了几回")
        row, = self.items()
        self.assertEqual(row["text"], text)
        self.assertTrue(row["star"])
        self.assertEqual(row["people"], ["爸爸", "妈妈"])
        self.assertEqual(row["when"], "1999-10")
        self.assertEqual(row["added"], date.today().isoformat())
        self.assertEqual(row["reason"], "练了几回")
        self.assertEqual(self.book(), ["我会叠纸船了。"])
        self.call("edit", id=rid, hidden=True)
        self.assertEqual(self.book(), [])
        self.assertEqual(recall.search(self.db, "纸船")["results"][0]["id"], rid)
        self.assertEqual(recall.source(self.db, rid, 0)["text"], text)
        self.assertTrue(self.call("save", text=text)["duplicate"])
        self.assertTrue(self.items()[0]["hidden"])
        self.call("edit", id=rid, hidden=False, draft="", people=[])
        self.assertEqual(self.book(), [text])
        self.assertEqual(self.items()[0]["people"], [])

    def test_rollback_does_not_damage_a_preexisting_record(self):
        old = "小时候我爱去田里摘菜。"
        self.call("save", text=old)
        fresh = {"text": "我在办公室写了一封信。", "source_date": "2024-12-03",
                 "origin": "聊天 · 第 7 条", "when": "2012", "selected": True}
        group = [dict(text=old), fresh, dict(text=fresh["text"].rstrip("。")),
                 dict(text="别人说的话", selected=False), dict(text="不留 -n -t"),
                 dict(text="第一段 -n\n第二段"), dict(text="再次否决-t-n")]
        staged = studio.preview(self.db, group)
        self.assertEqual(staged["items"], [fresh, group[3]])
        self.assertEqual(self.book(), [old])
        result = self.call("import", items=group)
        self.assertEqual((result["inserted"], result["skipped"]), (1, 6))
        row = self.items()[1]
        self.assertEqual(row["source_date"], "2024-12-03")
        self.assertEqual(row["when"], "2012")
        self.assertEqual(row["added"], date.today().isoformat())
        self.assertEqual(row["origin"], fresh["origin"])
        self.assertEqual(self.call("import", items=group)["inserted"], 0)
        self.assertEqual(self.call("batches")["batches"],
                         [dict(batch=result["batch"], added=row["added"], count=1)])
        dependent = self.call("save", text="这回我想写更多细节。", related=[row["id"]])
        self.assertEqual(self.call("undo", batch=result["batch"])["removed"], 2)
        self.assertEqual(self.call("batches")["batches"], [])
        self.assertEqual(self.book(), [old])
        self.assertEqual(recall.source(self.db, dependent["id"], 0), {"error": "missing"})
        self.assertEqual(self.call("import", items=group)["inserted"], 1)

    def test_keep_paragraph_breaks_and_respect_an_embedded_line_veto(self):
        sample = "我小时候用电脑练习打字。\n\nls -t\n我还记得这行。"
        result = self.call("import", items=[dict(text=sample), dict(text="第一句话 -n\n\n第二句话")])
        self.assertEqual((result["inserted"], result["skipped"]), (1, 1))
        self.assertEqual(self.items()[0]["text"], sample)

    def test_removing_one_source_clears_follow_ups_even_outside_studio(self):
        text = "我的第一份工作离家很近。"
        before = self.call("save", text=text, draft="我在书局上班。", reason="我想了解古籍。")["id"]
        after = self.call("save", text="后来我坐班车去市里。")["id"]
        answer = self.call("save", text="我离家是因为想看看别的城市。", related=[before, after])["id"]
        self.call("save", text="当时我喜欢旅行。", related=[answer])
        self.assertEqual(self.items()[2]["related"], [before, after])
        core.execute(self.db, SimpleNamespace(command="forget", scope="self.manual",
                                              key="note-" + digest(text)), None)
        self.assertEqual([r["id"] for r in self.items()], [after])
        self.assertEqual(recall.search(self.db, "旅行")["results"], [])
        self.assertEqual(list(self.db.execute("PRAGMA foreign_key_check")), [])
        dump = "\n".join(self.db.iterdump())
        for fragment in ["第一份工作", "书局", "古籍", "别的城市", "旅行"]:
            self.assertNotIn(fragment, dump)
        self.assertEqual(self.call("import", items=[{"text": text}, {"text": "当时我喜欢旅行。"}])["inserted"], 0)

    def test_delete_blocks_old_file_but_allows_owner_to_add_again(self):
        item = {"text": "我喜欢在家里画画。"}
        rid = self.call("import", items=[item])["ids"][0]
        self.call("delete", id=rid)
        self.assertFalse(studio.preview(self.db, [item])["items"])
        self.assertFalse(self.call("import", items=[item])["inserted"])
        self.assertGreater(self.call("save", text=item["text"])["id"], rid)
        self.assertEqual(recall.source(self.db, rid, 0), {"error": "missing"})

    def test_same_answer_to_different_questions_keeps_separate_links(self):
        old = self.call("save", text="我打算在家乡开小店。")["id"]
        other = self.call("save", text="明年我想去乡下看萤火虫。")["id"]
        answer = "我明年还是会这样选。"
        a = self.call("save", text=answer, related=[old])
        b = self.call("save", text=answer, related=[other])
        self.assertNotEqual(a["id"], b["id"])
        self.assertTrue(self.call("save", text=answer, related=[old])["duplicate"])
        self.call("delete", id=old)
        self.assertEqual([row["id"] for row in self.items()], [other, b["id"]])
        self.assertEqual(self.items()[1]["related"], [other])

    def test_old_self_report_erasure_applies_to_import(self):
        text = "我平时更喜欢喝绿茶"
        token = digest(text.casefold())
        self.db.execute("CREATE TABLE forgotten_events(digest TEXT PRIMARY KEY)")
        self.db.execute("INSERT INTO forgotten_events VALUES(?)",
                        (core.event_digest("self.reported", "quote-" + token, "prompt:" + token),))
        self.assertEqual(studio.preview(self.db, [{"text": text + "。帮我找茶具。"}])["items"], [])

    def test_edited_quiz_stays_out_of_book(self):
        record = dict(scope="family.sounds", key="quiz.family", statement="我选择了厨房。", event="quiz/family",
                      basis="explicit", evidence="厨房", kind="decision")
        new = core.execute(self.db, SimpleNamespace(command="capture"), record)
        self.call("edit", id=new["id"], draft="我在厨房里唱歌。")
        self.assertTrue(self.items()[0]["quiz"])
        self.assertEqual(self.book(), [])

    def test_savepoint_and_validation(self):
        rid = self.call("save", text="今天我在花园里。")["id"]
        for req in [dict(op="import", items=[dict(text="我先走"), dict(text="我再走", when="2023-02-29")]),
                    dict(op="save", text="我没去", related=[9999]),
                    dict(op="save", text="我不记 -n"), dict(op="edit", id=rid, hidden="no"),
                    dict(op="edit", id=rid, when="2024-13"), dict(op="edit", id=True, star=True),
                    dict(op="delete", id=-1), dict(op="undo", batch="")]:
            with self.subTest(req=req), self.assertRaises(ValueError):
                self.call(**req)
            self.assertEqual(self.book(), ["今天我在花园里。"])
        self.assertEqual(len(self.items()), 1)
        self.assertEqual(self.call("batches")["batches"], [])

    def test_pause_blocks_writes_but_allows_forget_and_undo(self):
        rid = self.call("save", text="我的家门口。")["id"]
        batch = self.call("import", items=[dict(text="我的书桌。")])["batch"]
        self.db.execute("UPDATE settings SET capture=0")
        for req in [dict(op="save", text="我回家了。"), dict(op="edit", id=rid, when="2025"),
                    dict(op="import", items=[dict(text="我带了两支笔。")])]:
            with self.assertRaises(ValueError):
                self.call(**req)
        self.call("delete", id=rid)
        self.call("undo", batch=batch)
        self.assertEqual(self.items(), [])

    def test_private_archive_publishes_edits_and_clears_dependencies(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = Path(temp).resolve() / "isolated"
            common = ["--home", str(profile)]
            core.run(common + ["init"])

            def request(op, **options):
                return core.run(common + ["status"], studio_request=dict(op=op, **options))

            book = profile / "mylifebook.html"
            card = profile / "PERSONA.md"
            original, draft = "小时候我去长桥边放纸船。", "小时候我和弟弟去河边折纸船。"
            rid = request("save", text=original, when="2003")["id"]
            request("edit", id=rid, draft=draft)
            self.assertIn(draft, book.read_text())
            self.assertNotIn(original, book.read_text())
            self.assertIn(original, card.read_text())
            request("save", text="我想记住弟弟手上的风车。", related=[rid])
            state = request("state")
            self.assertIn(rid, state["week"])
            self.assertEqual(state["years"]["2003"], [rid])
            request("edit", id=rid, hidden=True)
            self.assertNotIn(draft, book.read_text())
            self.assertIn(original, card.read_text())
            request("delete", id=rid)
            self.assertEqual(request("state")["items"], [])
            for path in (book, card, profile / "core.sqlite3"):
                self.assertNotIn("长桥边".encode(), path.read_bytes())
                self.assertNotIn("手上的风车".encode(), path.read_bytes())


if __name__ == "__main__":
    unittest.main()
