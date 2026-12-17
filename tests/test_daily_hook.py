import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "persona-core" / "scripts"))
from daily_hook import statement_in
from host_hooks import install_hook
from profile_location import bind_home


class DailyHookTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.home = self.root / "system-user"
        self.home.mkdir()
        self.private = self.root / "private"
        self.project = self.root / "owner's workspace $local"
        self.project.mkdir()
        self.skill = self.project / ".agents/skills/persona-core"
        shutil.copytree(ROOT / "persona-core", self.skill)
        newenv = {"HOME": str(self.home), "USERPROFILE": str(self.home),
                  "CLAUDE_CONFIG_DIR": str(self.home / ".claude"),
                  "CODEX_HOME": str(self.home / ".codex"), "PYTHONDONTWRITEBYTECODE": "1"}
        self.env = patch.dict(os.environ, newenv)
        self.env.start()
        self.addCleanup(self.env.stop)

    def core(self, *args):
        result = subprocess.run([sys.executable, "-B", str(self.skill / "scripts/core.py"),
                                 "--home", str(self.private), *args], capture_output=True, check=True, text=True)
        return json.loads(result.stdout)

    def submit(self, command, message, turn="1"):
        event = {"hook_event_name": "UserPromptSubmit", "session_id": "real-shape-session",
                 "turn_id": turn, "prompt": message, "cwd": str(self.project),
                 "transcript_path": "/no-access-to-transcripts"}
        exec_form = "args" in command
        argv = [command["command"], *command["args"]] if exec_form else command["command"]
        proc = subprocess.run(argv, shell=not exec_form, capture_output=True, text=True,
                              check=True, input=json.dumps(event), cwd=self.project, timeout=15)
        self.assertEqual(proc.stderr, "")
        return proc.stdout

    def test_real_hook_payload_writes_card_without_model_or_magic_words(self):
        path = install_hook("codex", self.project, self.skill)
        command = json.loads(path.read_text())["hooks"]["UserPromptSubmit"][0]["hooks"][0]
        sample = "帮我安排下周出差。我坐火车通常选靠窗的位置，可以看沿途风景。"
        self.core("init")
        self.assertFalse(self.submit(command, sample))
        bind_home(self.skill, self.private)
        self.assertEqual(self.submit(command, sample), "")
        self.assertEqual(self.submit(command, sample, turn="another-turn"), "")
        report = self.core("context", "--scope", "self.reported")["rules"]
        self.assertEqual(len(report), 1)
        self.assertEqual(report[0]["statement"], "我坐火车通常选靠窗的位置，可以看沿途风景")
        files = self.private / "PERSONA.md"
        self.assertIn(report[0]["statement"], files.read_text(encoding="utf-8"))
        self.assertNotIn("帮我安排", files.read_text(encoding="utf-8"))
        data = self.core("explain", "--scope", "self.reported", "--key", report[0]["key"])
        self.assertEqual(data["records"][0]["evidence_count"], 1)
        self.core("pause")
        self.assertFalse(self.submit(command, "I usually travel by bicycle.", "2"))
        self.assertNotIn("bicycle", files.read_text(encoding="utf-8"))

    def test_hook_config_preserves_other_settings_and_is_idempotent(self):
        previous = {"type": "command", "command": "other-tool"}
        for client, rel in (("claude-code", ".claude/settings.local.json"), ("codex", ".codex/hooks.json")):
            target = self.project / rel
            target.parent.mkdir(exist_ok=True)
            target.write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [previous]}]},
                                          "untouched": [1, 2]}), encoding="utf-8")
            self.assertEqual(install_hook(client, self.project, self.skill), target)
            contents = target.read_bytes()
            self.assertEqual(install_hook(client, self.project, self.skill), target)
            self.assertEqual(target.read_bytes(), contents)
            obj = json.loads(contents)
            self.assertEqual(obj["untouched"], [1, 2])
            self.assertEqual(obj["hooks"]["UserPromptSubmit"][0]["hooks"], [previous])
            cmd = obj["hooks"]["UserPromptSubmit"][1]["hooks"][0]
            self.assertFalse(self.submit(cmd, "Just a normal work request."))
            self.assertEqual(install_hook(client, None, self.skill).parent,
                             self.home / (".claude" if client == "claude-code" else ".codex"))
        self.assertIsNone(install_hook("gemini-cli", self.project, self.skill))

    def test_leaves_an_invalid_or_symlinked_host_config_intact(self):
        target = self.project / ".codex/hooks.json"
        target.parent.mkdir()
        target.write_text("{}", encoding="utf-8")
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "other"
            target.rename(destination)
            target.symlink_to(destination)
            with self.assertRaises(ValueError):
                install_hook("codex", self.project, self.skill)
            self.assertEqual(destination.read_text(), "{}")
            target.unlink()
        target.write_text('{"hooks":{"UserPromptSubmit":{}}}', encoding="utf-8")
        with self.assertRaises(ValueError):
            install_hook("codex", self.project, self.skill)
        self.assertEqual(target.read_text(), '{"hooks":{"UserPromptSubmit":{}}}')

    def test_only_short_direct_enduring_first_person_statements(self):
        self.assertEqual(statement_in("Review this memo. I prefer short updates. Thanks."), "I prefer short updates")
        self.assertEqual(statement_in("我习惯先看结论，帮我改一下这段。"), "我习惯先看结论")
        for message in ("请改周报。", "我通常喜欢用这个吗？", "帮我想想。我通常喜欢什么？", "帮忙判断。I usually take the bus?",
                        "这次我想坐靠窗。", "我平时选择 A，但这次优先选 B。", "如果我平时选 A 呢？",
                        "请翻译：我习惯先看结论。", "他说“我平时吃米饭”。", "Example: I prefer dogs.",
                        "My sister usually takes the train.", "```\nI normally walk here.\n```",
                        "转发给你一段内容。\n我平时喜欢坐火车。", "Here is a note:\nI usually walk to work.",
                        "I prefer", "我平时带银行卡出门。", "我习惯把密码写在日历上。", "请不要记录。我平时跑步回家。"):
            self.assertIsNone(statement_in(message), message)


if __name__ == "__main__":
    unittest.main()
