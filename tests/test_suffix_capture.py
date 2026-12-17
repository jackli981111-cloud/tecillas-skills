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
import daily_hook
import profile_location


def submit(prompt, **fields):
    return daily_hook.handle({"hook_event_name": "UserPromptSubmit", "prompt": prompt, **fields})


class SuffixTests(unittest.TestCase):
    def test_suffix_only_at_the_end(self):
        for message in ("我想保留这句话-t", "下次还来！-t", "Why?-t", "A thought -t  ",
                        "我的编号是99-t", "今天很开心🙂-t", "我想 -n 表示什么 -t", "git 怎么用？ -t",
                        "两段\n\n  最后一段\n-t\r\n", "Some text\t-t -t"):
            with self.subTest(message=message):
                self.assertEqual(daily_hook.capture_request(message), ("manual", message.split("-t")[0].rstrip()))
        for text in ("model-t", "ls -t", "git ls-files -t", "我说 -t 表示什么？"):
            self.assertEqual(daily_hook.capture_request(text + "\n-t"), ("manual", text))
        for message in ("model-t", "I love t-shirts", "I typed -t here.", "use `-t`",
                        "举例：-n 表示不记录。", "I prefer option -T", "测试 --t", "测试 -test"):
            with self.subTest(message=message):
                self.assertEqual(daily_hook.capture_request(message), ("auto", message))

    def test_veto_precedes_all_profile_access(self):
        with patch.object(profile_location, "installed_home") as home, patch.object(core, "run") as run:
            for suffix in ("-n", " -n  ", "。-n", "\n-n\t", " -n -t", " -t -n", "-t\n-n -t",
                           "123-n", "Express-n", "🙂-n", "-n-t", "-t-n", "-n-t -t",
                           " -n\u200b", " -n\u2060 -t", " -n\u200f\n\ufeff"):
                self.assertFalse(submit("我习惯先看地图。\n我平时坐火车" + suffix))
            for refusal in ("不要存", "别把这条写进卡片", "请不要写进人格卡", "请勿将这条消息加入档案",
                            "不要把这条信息保存下来", "don't save", "do not record"):
                self.assertFalse(submit("我习惯先看地图。" + refusal))
            for message in ("-t", " -t -t", "-n", "ls -t", "git ls-files -t", "$ ls -t",
                            "示例\n```sh\nrun -t", "I prefer this.\ndocker run -t"):
                self.assertFalse(submit(message))
            home.assert_not_called()
            run.assert_not_called()


class OfflineCaptureTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name).resolve()
        override = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                              CODEX_HOME=str(self.home / ".codex"), CLAUDE_CONFIG_DIR=str(self.home / ".claude"))
        override.start()
        self.addCleanup(override.stop)
        self.profile = self.home / "private"
        profile_location.bind_home(SCRIPTS.parent, self.profile)
        core.run(["init"])

    def manual(self):
        return core.run(["context", "--scope", "self.manual"])["rules"]

    def test_normal_filter_and_manual_verbatim_are_separate(self):
        statement = "我出行通常先看天气"
        self.assertTrue(submit(statement + "。帮我查一下明天的安排。"))
        self.assertFalse(submit("今天去哪里？"))
        self.assertFalse(submit("我通常使用编号 123456。"))
        self.assertFalse(self.manual())
        text = "  今天去哪里？\n\n编号 123456。\n```\nkeep -t inside\n```"
        self.assertTrue(submit(text + "\n-t"))
        note, = self.manual()
        self.assertEqual((note["kind"], note["statement"]), ("note", text))
        automatic, = core.run(["context", "--scope", "self.reported"])["rules"]
        self.assertEqual(automatic["statement"], statement)
        self.assertIn("今天去哪里？", (self.profile / "PERSONA.md").read_text(encoding="utf-8"))

    def test_deduplication_forget_replay_and_conscious_resubmission(self):
        prompt = "飞过山谷是什么感觉？-t"
        self.assertTrue(submit(prompt, turn_id="first"))
        self.assertTrue(submit(prompt, turn_id="first"))
        self.assertTrue(submit(prompt, turn_id="second"))
        note, = self.manual()
        target = ["--scope", "self.manual", "--key", note["key"]]
        record, = core.run(["explain", *target])["records"]
        evidence, = record["evidence"]
        self.assertIsNone(evidence["captured_at"])
        self.assertEqual(evidence["quote"], prompt[:-2])
        self.assertEqual(core.run(["forget", *target])["forgotten"], 1)
        self.assertFalse(submit(prompt, turn_id="first"))
        self.assertFalse(self.manual())
        self.assertTrue(submit(prompt, turn_id="third"))
        self.assertEqual(self.manual()[0]["statement"], prompt[:-2])

    def test_no_implicit_resume(self):
        core.run(["pause"])
        self.assertFalse(submit("我通常先看路线。-t"))
        self.assertFalse(core.run(["status"])["enabled"])
        self.assertFalse(self.manual())
        core.run(["resume"])
        self.assertTrue(submit("我通常先看路线。-t"))

    def test_no_turn_id_still_allows_explicit_resave(self):
        prompt = "三年后我会住在哪里？-t"
        self.assertTrue(submit(prompt))
        note, = self.manual()
        core.run(["forget", "--scope", "self.manual", "--key", note["key"]])
        self.assertFalse(self.manual())
        self.assertTrue(submit(prompt))
        self.assertEqual(self.manual()[0]["statement"], prompt[:-2])

    def test_long_hook_message_is_silent_and_complete(self):
        text = "沿途风景" * 9800 + "\n\n这是末尾。"
        event = {"hook_event_name": "UserPromptSubmit", "prompt": text + " -t"}
        proc = subprocess.run([sys.executable, "-E", "-s", "-S", "-B", str(SCRIPTS / "daily_hook.py")],
                              input=json.dumps(event, ensure_ascii=False), capture_output=True,
                              text=True, cwd=self.home, timeout=15, check=True)
        self.assertEqual((proc.stdout, proc.stderr), ("", ""))
        note, = self.manual()
        self.assertEqual(note["statement"], text)


if __name__ == "__main__":
    unittest.main()
