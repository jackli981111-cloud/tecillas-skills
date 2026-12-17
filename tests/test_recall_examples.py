"""Look up synthetic statements from previous chats in a fresh local process."""

import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import core
import profile_location


class RecallExamples(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name).resolve()
        override = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                              CODEX_HOME=str(self.home / ".codex"), CLAUDE_CONFIG_DIR=str(self.home / ".claude"))
        override.start()
        self.addCleanup(override.stop)
        profile_location.bind_home(SCRIPTS.parent, self.home / "private")
        core.run(["init"])

    def chat(self, session, *messages):
        # The hook exits after each turn. The reader gets neither the session
        # identifiers nor the conversation, only the account's local archive.
        for turn, prompt in enumerate(messages, start=1):
            event = {"hook_event_name": "UserPromptSubmit", "session_id": session,
                     "turn_id": str(turn), "prompt": prompt}
            proc = subprocess.run([sys.executable, "-E", "-s", "-S", "-B", str(SCRIPTS / "daily_hook.py")],
                                  input=json.dumps(event, ensure_ascii=False).encode("utf-8"),
                                  capture_output=True, check=True, cwd=self.home, timeout=15)
            self.assertEqual((proc.stdout, proc.stderr), (b"", b""))

    def recall(self, query):
        return core.run(["recall"], io.BytesIO(query.encode("utf-8")))["results"]

    def first_match(self, query, expected, source="manual"):
        hits = self.recall(query)
        self.assertTrue(hits, query)
        hit = hits[0]
        self.assertEqual(hit["source"], source)
        self.assertEqual(hit["kind"], "note" if source == "manual" else "preference")
        self.assertTrue(hit["snippet"].strip())
        self.assertEqual(hit["total"], len(expected))
        self.assertTrue(0 <= hit["offset"] < hit["total"])

        offset = 0
        pieces = []
        while offset is not None:
            page = core.run(["source", str(hit["id"]), "--offset", str(offset)])
            self.assertEqual((page["id"], page["offset"], page["total"]), (hit["id"], offset, len(expected)))
            self.assertTrue(page["text"])
            pieces.append(page["text"])
            end = offset + len(page["text"])
            self.assertEqual(page["next_offset"], end if end < len(expected) else None)
            offset = page["next_offset"]
        self.assertEqual("".join(pieces), expected, query)
        return hit

    def test_only_the_saved_part_of_a_chat_is_searchable(self):
        self.chat("planning", "我出行通常先看天气。帮我查一下明天的游轮。")
        self.chat("packing", "我通常会带着橙鲸挂件。-n", "今天帮我安排一次攀岩。")
        self.first_match("出行前我通常看什么天气信息？", "我出行通常先看天气", source="automatic")
        for query in ("游轮", "橙鲸", "攀岩", "海王星矿井"):
            with self.subTest(query=query):
                self.assertEqual(self.recall(query), [])

    def test_chinese_questions_and_travel_alias(self):
        flight = "我坐飞机习惯选靠窗的位置"
        self.chat("air", flight + "。")
        self.chat("rail", "我坐火车通常选过道的位置。")
        for query in ("坐飞机时我习惯坐哪里？", "航班", "航班 靠窗"):
            with self.subTest(query=query):
                self.first_match(query, flight, source="automatic")

    def test_album_numbers_and_multiple_clues_disambiguate_similar_notes(self):
        first = "我的北海旅行相册编号是 NH-2048，封面选了灯塔。"
        second = "北海旅行另一个相册的封面选了帆船，编号 NH-2050。"
        self.chat("album-one", first + "-t")
        self.chat("album-two", second + "-t", "厦门的旅行相册里拍到了灯塔。-t")
        for query, expected in (("北海 灯塔", first), ("NH-2048", first),
                                ("北海 帆船 NH-2050", second), ("NH-2050", second)):
            with self.subTest(query=query):
                self.first_match(query, expected)

    def test_english_and_mixed_queries_across_sessions(self):
        mask = "For long flights I pack a lavender eye mask."
        self.chat("packing", mask + " -t")
        self.chat("shopping", "For long flights I pack an extra sweater. -t")
        for query in ("LAVENDER", "我的 lavender 眼罩", "flights lavender"):
            with self.subTest(query=query):
                self.first_match(query, mask)

    def test_verbatim_note_and_forget_invalidate_the_search_result(self):
        original = "  当时为什么出发？\n\n" + "沿途是起伏的山坡。🌲\n" * 400 + "\n最后抵达了白鹭岛。"
        self.chat("journal", original + "\n-t")
        self.chat("calendar", "下周有空就去图书馆。-t")
        hit = self.first_match("白鹭岛", original)
        self.assertIn("白鹭岛", hit["snippet"])
        notes = core.run(["context", "--scope", "self.manual"])["rules"]
        key = next(note["key"] for note in notes if note["statement"] == original)
        core.run(["forget", "--scope", "self.manual", "--key", key])
        self.assertEqual(self.recall("白鹭岛"), [])
        self.assertEqual(core.run(["source", str(hit["id"]), "--offset", "0"]), {"error": "missing"})


if __name__ == "__main__":
    unittest.main()
