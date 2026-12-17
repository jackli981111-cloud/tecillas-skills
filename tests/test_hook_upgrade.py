"""Hook migration uses only synthetic settings and disposable home directories."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "persona-core" / "scripts"))
from host_hooks import configure_hook, definition, hook_config


CLIENTS = ("codex", "claude-code")


class UpgradeHookTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        home = Path(temp.name).resolve() / "owner's 临时 home"
        home.mkdir()
        self.runtime = home / ".tecillas/runtime/persona-core"
        self.previous = str(home / "old Python/bin" / ("python.exe" if os.name == "nt" else "python3.11"))
        env = patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home),
                         CODEX_HOME=str(home / ".codex"), CLAUDE_CONFIG_DIR=str(home / ".claude"))
        env.start()
        self.addCleanup(env.stop)

    def seed(self, client, groups):
        path = hook_config(client, None)
        path.parent.mkdir(exist_ok=True)
        settings = {"disableAllHooks": True, "model": "own-model", "unrelated": [1, 2],
                    "hooks": {"UserPromptSubmit": groups, "Stop": [{"hooks": []}]}}
        path.write_text(json.dumps(settings), encoding="utf-8")
        return path, settings

    def test_interpreter_change_preserves_order_and_deduplicates_only_our_defaults(self):
        for client in CLIENTS:
            with self.subTest(client=client):
                with patch.object(sys, "executable", self.previous):
                    old = definition(client, self.runtime)
                desired = definition(client, self.runtime)
                other = definition(client, self.runtime.with_name("other"))
                custom = dict(old, timeout=30, disabled=True)
                tail = {"type": "command", "command": "another-tool"}
                groups = [{"hooks": [other, old, tail, old]}, {"hooks": [desired]},
                          {"hooks": [custom, old]}, {"matcher": "custom", "hooks": [old]},
                          {"hooks": []}]
                path, expected = self.seed(client, groups)
                raw = path.read_bytes()
                configure_hook(client, None, self.runtime, validate_only=True)
                self.assertEqual(path.read_bytes(), raw)
                configure_hook(client, None, self.runtime)
                expected["hooks"]["UserPromptSubmit"] = [
                    {"hooks": [other, desired, tail]}, {"hooks": [custom]},
                    {"matcher": "custom", "hooks": [old]}, {"hooks": []}]
                saved = path.read_bytes()
                self.assertEqual(json.loads(saved), expected)
                configure_hook(client, None, self.runtime)
                self.assertEqual(path.read_bytes(), saved)

    def test_custom_only_does_not_get_a_second_unrestricted_registration(self):
        for client in CLIENTS:
            current = definition(client, self.runtime)
            for group in ({"hooks": [dict(current, timeout=35)]},
                          {"hooks": [dict(current, disabled=True)]},
                          {"hooks": [current], "matcher": "custom"}):
                with self.subTest(client=client, group=group):
                    path, _ = self.seed(client, [group])
                    before = path.read_bytes()
                    for validate in (False, True):
                        with self.assertRaisesRegex(ValueError, "customized"):
                            configure_hook(client, None, self.runtime, validate_only=validate)
                        self.assertEqual(path.read_bytes(), before)

    def test_retirement_pass_never_reenables_an_unselected_client(self):
        for client in CLIENTS:
            with patch.object(sys, "executable", self.previous):
                old = definition(client, self.runtime)
            path, _ = self.seed(client, [{"hooks": [old, old]}])
            raw = path.read_bytes()
            configure_hook(client, None, self.runtime, legacy=self.runtime.with_name("legacy"), enable=False)
            self.assertEqual(path.read_bytes(), raw)

    def test_legacy_hook_with_custom_flags_is_preserved(self):
        legacy = self.runtime.with_name("legacy")
        hook = {"type": "command", "command": self.previous, "disabled": True,
                "args": ["-B", str(legacy / "scripts/daily_hook.py")]}
        path, _ = self.seed("claude-code", [{"hooks": [hook]}])
        raw = path.read_bytes()
        with self.assertRaisesRegex(ValueError, "custom hook"):
            configure_hook("claude-code", None, self.runtime, legacy=legacy, enable=False)
        self.assertEqual(path.read_bytes(), raw)
