"""Test private question state, offer quotas and the evidence review lifecycle."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import core
import quiz
from language import LANGUAGES, set_language, update_ai_language


class QuizTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "owner"

    def call(self, *args, payload=None):
        stream = io.BytesIO(json.dumps(payload).encode()) if payload is not None else None
        return core.run(["--home", str(self.home), *args], observation_stream=stream)

    def enable(self, daily=1):
        self.call("init")
        self.call("quiz-settings", "--daily", str(daily))

    def language(self, code):
        with sqlite3.connect(self.home / "core.sqlite3") as db:
            set_language(db, code)

    def test_default_english_switch_preserves_offers_answers_and_quotas(self):
        self.enable()
        now = datetime.now().astimezone()
        original = self.dated_offer(now)["question"]
        english = json.loads(quiz.TRANSLATIONS.read_text(encoding="utf-8"))["en"]
        self.assertEqual(original["prompt"], english[original["id"]][0])
        self.language("zh-CN")
        self.assertEqual(self.dated_offer(now)["reason"], "daily_limit")
        first = self.call("quiz-answer", original["id"], "--choice", "B", "--reason", "I know this.")
        self.assertIn("My answer", first["statement"])
        self.assertIn(original["options"][1]["text"], first["statement"])
        self.assertIn("My reason was", first["statement"])
        nxt = self.dated_offer(now + timedelta(days=1))["question"]
        self.assertNotEqual(nxt["id"], original["id"])
        self.assertIn("？", nxt["prompt"])
        self.language("en")
        second = self.call("quiz-answer", nxt["id"], "--choice", "C")
        self.assertIn("我的选择", second["statement"])
        self.assertIn(nxt["options"][2]["text"], second["statement"])

    def test_all_localizations_match_ids_options_and_long_answer_budget(self):
        bank = json.loads(quiz.BANK.read_text(encoding="utf-8"))
        translations = json.loads(quiz.TRANSLATIONS.read_text(encoding="utf-8"))
        self.assertEqual(set(translations) | {"zh-CN"}, set(LANGUAGES))
        self.assertEqual(set(quiz.REFLECTIONS), set(LANGUAGES))
        for lang in LANGUAGES:
            if lang != "zh-CN":
                self.assertEqual(set(translations[lang]), {row["id"] for row in bank}, lang)
                self.assertTrue(all(len(item) == 4 for item in translations[lang].values()), lang)
            prompts = set()
            for question in bank:
                with self.subTest(lang=lang, question=question["id"]):
                    q = quiz.localized_question(question, lang, translations)
                    prompts.add(quiz.fingerprint(q["prompt"]))
                    self.assertEqual([option["key"] for option in q["options"]], list("ABC"))
                    self.assertEqual(len({quiz.fingerprint(o["text"]) for o in q["options"]}), 3)
                    self.assertTrue(all(0 < len(o["text"]) <= 96 for o in q["options"]))
                    evidence, choice, statement = quiz.format_answer(dict(q, _lang=lang), "x"*120, "y"*120)
                    for text in (evidence, statement):
                        self.assertIn(q["prompt"], text)
                        self.assertIn("x"*120, text)
                        self.assertIn("y"*120, text)
                    self.assertNotIn("y"*120, choice)
                    self.assertLessEqual(len(evidence), 320)
                    self.assertLessEqual(len(statement), 500)
            self.assertEqual(len(prompts), len(bank), lang)

    def test_host_language_changes_do_not_rewrite_pending_or_answered_questions(self):
        self.enable()
        with sqlite3.connect(self.home / "core.sqlite3") as db:
            update_ai_language(db, "ja-JP")
        original = self.call("quiz-offer")["question"]
        localized = json.loads(quiz.TRANSLATIONS.read_text(encoding="utf-8"))["ja"][original["id"]]
        self.assertEqual(original["prompt"], localized[0])
        self.assertNotIn("_lang", original)
        self.language("fr")
        args = ("quiz-answer", original["id"], "--choice", "C", "--reason", "私の理由 {a}")
        first = self.call(*args)
        self.assertIn(localized[3], first["statement"])
        self.assertIn("私の理由 {a}", first["statement"])
        self.assertIn("と答えた", first["statement"])
        self.language("ar")
        retry = self.call(*args)
        self.assertTrue(retry["duplicate"])
        self.assertEqual(retry["statement"], first["statement"])

    def dated_offer(self, when, topic=None):
        # Test the clock boundary without exposing a caller-controlled production clock.
        with sqlite3.connect(self.home / "core.sqlite3") as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN IMMEDIATE")
            return quiz.offer_question(db, quiz.read_limit(db), topic, when)

    def test_opt_in_pause_and_stop(self):
        self.assertEqual(self.call("quiz-settings")["daily"], 0)
        self.assertIsNone(self.call("quiz-offer")["question"])
        self.assertFalse(self.home.exists())
        self.call("init")
        self.assertEqual(self.call("quiz-offer")["reason"], "off")
        self.enable(2)
        q = self.call("quiz-offer")["question"]
        self.call("pause")
        self.assertEqual(self.call("quiz-offer")["reason"], "paused")
        with self.assertRaises(ValueError):
            self.call("quiz-answer", q["id"], "--choice", "A")
        self.call("resume")
        with self.assertRaises(ValueError):
            self.call("quiz-answer", q["id"], "--choice", "A")
        self.call("quiz-settings", "--daily", "0")
        self.assertIsNone(self.call("quiz-offer")["question"])
        self.assertEqual(self.call("review")["candidates"], [])

    def test_skip_limit_cooldown_local_midnight_and_topic(self):
        self.enable(2)
        pacific = timezone(timedelta(hours=-8))
        evening = datetime(2026, 12, 10, 23, 30, tzinfo=pacific)
        self.assertIsNone(self.dated_offer(evening, "no-match")["question"])
        q = self.dated_offer(evening, "memory")["question"]
        self.assertEqual(q["topic"], "memory")
        self.assertIsNone(self.dated_offer(evening)["question"])
        self.call("quiz-skip", q["id"])
        self.assertEqual(self.call("quiz-skip", q["id"])["status"], "skipped")
        with self.assertRaises(ValueError):
            self.call("quiz-answer", q["id"], "--choice", "A")
        self.assertEqual(self.dated_offer(evening + timedelta(hours=2))["reason"], "cooldown")
        morning = evening + timedelta(hours=5)
        next_q = self.dated_offer(morning)["question"]
        self.assertNotEqual(next_q["topic"], "memory")
        self.call("quiz-skip", next_q["id"])
        self.assertEqual(self.dated_offer(morning + timedelta(hours=3))["reason"], "cooldown")
        another = self.dated_offer(morning + timedelta(hours=4))["question"]
        self.call("quiz-skip", another["id"])
        self.assertEqual(self.dated_offer(morning + timedelta(hours=9))["reason"], "daily_limit")
        self.assertEqual(self.call("review")["candidates"], [])

    def test_real_bank_and_candidate_only_then_confirm_correct_forget(self):
        self.enable()
        cli = [sys.executable, str(SCRIPTS / "core.py"), "--home", str(self.home)]
        response = subprocess.run(cli + ["quiz-offer", "--topic", "knowhow"], check=True,
                                  text=True, capture_output=True)
        q = json.loads(response.stdout)["question"]
        option = q["options"][0]
        with self.assertRaises(ValueError):
            self.call("quiz-answer", q["id"], "--choice", "invalid")
        args = ("quiz-answer", q["id"], "--choice", option["key"].lower(), "--reason", "这次特有的理由")
        result = self.call(*args)
        self.assertEqual(result["status"], "pending")
        self.assertTrue(self.call(*args)["duplicate"])
        with self.assertRaises(ValueError):
            self.call("quiz-answer", q["id"], "--text", "Actually, a different option.")
        self.assertEqual(self.call("context", "--scope", q["scope"])["rules"], [])
        candidate = self.call("review")["candidates"][0]
        self.assertEqual(candidate["evidence_count"], 1)
        self.assertIn(q["prompt"], candidate["evidence"][0]["quote"])
        self.assertIn(option["text"], candidate["statement"])
        self.assertIn("这次特有的理由", candidate["evidence"][0]["quote"])
        self.call("confirm", str(result["id"]))
        rules = self.call("context", "--scope", q["scope"])["rules"]
        self.assertEqual([r["statement"] for r in rules], [candidate["statement"]])
        self.assertIn("这次特有的理由", rules[0]["statement"])
        self.assertNotIn("evidence", rules[0])
        revised = self.call("observe", payload={"scope": q["scope"], "key": result["key"],
            "kind": "decision", "statement": "这道题我现在会选另一项。", "basis": "explicit",
            "event": "correction-chat/1", "evidence": "这次我改主意了。"})
        self.call("confirm", str(revised["id"]))
        self.assertNotEqual(self.call("context", "--scope", q["scope"])["rules"], rules)
        self.call("forget", "--scope", q["scope"], "--key", result["key"])
        self.assertEqual(self.call("review")["candidates"], [])
        self.assertEqual(self.call("context", "--scope", q["scope"])["rules"], [])
        with self.assertRaises(ValueError):
            self.call(*args)

    def test_two_hosts_racing_and_retries_save_one_custom_answer(self):
        self.enable(2)
        with ThreadPoolExecutor(max_workers=4) as pool:
            offers = list(pool.map(lambda _: self.call("quiz-offer")["question"], range(4)))
        shown = [q for q in offers if q]
        self.assertEqual(len(shown), 1)
        q = shown[0]
        answer = "我会先问大家想不想一起试试。"
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(lambda _: self.call("quiz-answer", q["id"], "--text", answer), range(4)))
        self.assertEqual(len({r["id"] for r in replies}), 1)
        self.assertEqual(sum(not r["duplicate"] for r in replies), 1)
        candidate = self.call("review")["candidates"][0]
        self.assertIn(answer, candidate["statement"])
        self.assertEqual(candidate["evidence_count"], 1)
        self.assertNotIn("我给出的理由", candidate["statement"])

    def test_legacy_replay_preserves_original_statement_and_long_draft_reason_fits(self):
        self.enable()
        self.language("zh-CN")
        draft = {"id": "long", "topic": "memory", "scope": "family",
                 "prompt": "题" * 60, "options": [{"key": key, "text": key} for key in "ABC"]}
        empty = self.home / "empty-bank.json"
        empty.write_text("[]", encoding="utf-8")
        with patch.object(quiz, "BANK", empty):
            self.assertEqual(self.call("quiz-offer", "--draft-stdin", payload=draft)["question"], draft)
        reason = "因" * 120
        answer = "答" * 120
        args = ("quiz-answer", "long", "--text", answer, "--reason", reason)
        r = self.call(*args)
        self.assertIn(reason, r["statement"])
        candidate = self.call("review")["candidates"][0]
        self.assertLessEqual(len(candidate["evidence"][0]["quote"]), 320)
        self.assertEqual(len(candidate["evidence"][0]["quote"]), 311)
        self.call("confirm", str(r["id"]))
        legacy = r["statement"].partition("我给出的理由")[0]
        with sqlite3.connect(self.home / "core.sqlite3") as db:
            db.execute("UPDATE records SET statement=? WHERE id=?", (legacy, r["id"]))
            db.execute("UPDATE quiz_offers SET snapshot=? WHERE question_id='long'", (json.dumps(draft),))
        replay = self.call(*args)
        self.assertEqual(replay["statement"], legacy)
        self.assertTrue(replay["duplicate"])
        self.assertNotIn(reason, self.call("context", "--scope", "family")["rules"][0]["statement"])

    def test_snapshot_survives_changed_bank_and_old_question_expires_on_replacement(self):
        self.enable()
        now = datetime.now().astimezone()
        old = self.dated_offer(now)["question"]
        new = self.dated_offer(now + timedelta(days=1))["question"]
        self.assertNotEqual(old["id"], new["id"])
        with self.assertRaises(ValueError):
            self.call("quiz-answer", old["id"], "--choice", "B")
        with patch.object(quiz, "BANK", self.home / "missing.json"):
            result = self.call("quiz-answer", new["id"], "--choice", "B")
        self.assertIn(new["options"][1]["text"], result["statement"])

    def test_repeated_offers_stop_at_bank_exhaustion_and_off_switch_closes_open_offer(self):
        self.enable()
        bank = json.loads(quiz.BANK.read_text(encoding="utf-8"))
        now = datetime.now().astimezone()
        ids = set()
        for i in range(len(bank)):
            q = self.dated_offer(now + timedelta(days=i))["question"]
            ids.add(q["id"])
            if i == 0:
                self.call("quiz-settings", "--daily", "0")
                self.call("quiz-settings", "--daily", "1")
                with self.assertRaises(ValueError):
                    self.call("quiz-answer", q["id"], "--choice", "C")
        self.assertEqual(len(ids), len(bank))
        self.assertEqual(self.dated_offer(now + timedelta(days=len(bank)))["reason"], "exhausted")

    def test_fresh_agent_questions_only_after_exhaustion_and_still_subject_to_limits(self):
        self.enable()
        fixed = json.loads(quiz.BANK.read_text(encoding="utf-8"))[0]
        draft = {"id": "camera", "scope": "family.weekend", "topic": "memory",
                 "prompt": "若周末只能拍一张照片，你会选什么？", "options": [
                     {"key": "A", "text": "街角"}, {"key": "B", "text": "餐桌"}, {"key": "C", "text": "天空"}]}
        small = self.home / "test-bank.json"
        small.write_text(json.dumps([fixed]), encoding="utf-8")
        now = datetime.now().astimezone()
        with patch.object(quiz, "BANK", small):
            with self.assertRaises(ValueError):
                self.call("quiz-offer", "--draft-stdin", payload={**draft, "trait": "bad guess"})
            with self.assertRaises(ValueError):
                self.call("quiz-offer", "--draft-stdin", payload={**draft, "options": [{"key": "A", "text": "!!!"}] * 3})
            self.assertEqual(self.call("quiz-offer", "--draft-stdin", payload=draft)["reason"], "bank_not_exhausted")
            self.dated_offer(now - timedelta(days=1))
            self.call("quiz-skip", fixed["id"])
            arabic = json.loads(quiz.TRANSLATIONS.read_text(encoding="utf-8"))["ar"][fixed["id"]][0]
            for repeat in [{"id": fixed["id"]}, {"prompt": "  " + fixed["prompt"] + "！"}, {"prompt": arabic}]:
                result = self.call("quiz-offer", "--draft-stdin", payload={**draft, **repeat})
                self.assertEqual(result["reason"], "duplicate_question")
            chosen = self.call("quiz-offer", "--draft-stdin", payload=draft)["question"]
            self.assertEqual(chosen, draft)
            self.assertEqual(self.call("quiz-offer", "--draft-stdin", payload=draft)["reason"], "daily_limit")
            result = self.call("quiz-answer", "camera", "--choice", "B", "--reason", "刚好在一起")
            self.assertEqual(result["status"], "pending")
            self.call("forget", "--scope", result["scope"], "--key", result["key"])
            with sqlite3.connect(self.home / "core.sqlite3") as db:
                snapshot = json.loads(db.execute("SELECT snapshot FROM quiz_offers WHERE question_id='camera'").fetchone()[0])
                self.assertEqual(set(snapshot), {"prompt_hash"})
                self.assertEqual(db.execute("SELECT count(*) FROM evidence").fetchone()[0], 0)
            self.call("quiz-settings", "--daily", "0")
            self.assertEqual(self.call("quiz-offer", "--draft-stdin", payload=draft)["reason"], "off")


if __name__ == "__main__":
    unittest.main()
