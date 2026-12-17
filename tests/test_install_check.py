"""Installation reporting uses isolated accounts and synthetic settings only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "persona-core/scripts"))
import install
from install_check import check


class InstallationCheck(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve() / "临时 账户"
        self.home.mkdir(mode=0o700)
        overrides = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                               CODEX_HOME=str(self.home / ".codex"),
                               CLAUDE_CONFIG_DIR=str(self.home / ".claude"),
                               XDG_CONFIG_HOME=str(self.home / ".config"))
        overrides.start()
        self.addCleanup(overrides.stop)
        self.runtime = self.home / ".tecillas/runtime/persona-core"
        self.profile = self.home / ".tecillas/persona-core"
        self.expected = install.released_files()
        self.clients = ("codex", "claude-code")

    def install(self, *args):
        subprocess.run([sys.executable, "-E", "-s", "-S", "-B", ROOT / "install.py", *args],
                       check=True, cwd=self.home, capture_output=True, timeout=25)

    def report(self, **kwargs):
        return check(self.runtime, self.expected, self.clients, **kwargs)

    def test_missing_and_modified_installations_never_execute(self):
        with patch("install_check._status") as status:
            self.assertFalse(self.report()["ok"])
            self.assertFalse((self.home / ".tecillas").exists())
            self.install("--client", "codex")
            rogue = self.runtime / "scripts/unexpected.py"
            rogue.write_text("raise AssertionError")
            self.assertFalse(self.report()["runtime"])
            rogue.unlink()
            (self.runtime / "scripts/core.py").write_text("raise AssertionError")
            self.assertFalse(self.report()["runtime"])
            status.assert_not_called()

    def test_private_results_disabled_and_paused_without_writes(self):
        config = self.home / ".claude/settings.json"
        config.parent.mkdir()
        config.write_text('{"disableAllHooks":true,"env":{"OTHER":"private-value"}}')
        self.install("--client", "all", "--project", self.home)
        # Test project paths first, then the account integration without browser changes.
        self.assertEqual(self.report(project=self.home)["hooks"]["codex"], "registered")
        self.install("--client", "claude-code")
        self.install("--client", "codex")
        subprocess.run([sys.executable, "-B", self.runtime / "scripts/core.py", "pause"],
                       check=True, cwd=self.home, capture_output=True)
        def snapshot():
            return {p: (p.stat().st_size, p.stat().st_mtime_ns, p.stat().st_mode)
                    for p in self.home.rglob("*")}
        before = snapshot()
        report = self.report()
        self.assertEqual(report, {"ok": True, "runtime": True, "profile": True, "enabled": False,
                                  "hooks": {"codex": "registered", "claude-code": "disabled"},
                                  "browser": "not_requested"})
        self.assertEqual(snapshot(), before)
        self.assertNotIn("private-value", json.dumps(report))
        self.assertNotIn(str(self.home), json.dumps(report, ensure_ascii=False))

    def test_wrong_command_and_invalid_config(self):
        self.install("--client", "codex")
        config = self.home / ".codex/hooks.json"
        config.write_text(config.read_text().replace("daily_hook.py", "wrong.py"))
        self.assertEqual(self.report()["hooks"], {"codex": "missing", "claude-code": "missing"})
        config.write_text("{")
        report = self.report()
        self.assertEqual(report["hooks"]["codex"], "unknown")
        self.assertFalse(report["ok"])

    @unittest.skipIf(os.name == "nt", "Never touch the actual Windows registry")
    def test_browser_native_registration_only(self):
        self.install("--client", "all")
        self.assertEqual(self.report(browser=True)["browser"], "registered")
        manifest = next(self.home.rglob("NativeMessagingHosts/*.json"))
        raw = manifest.read_text()
        manifest.write_text(raw.replace("chrome-extension://", "unexpected://"))
        self.assertFalse(self.report(browser=True)["ok"])
        manifest.write_text(raw)
        (self.home / ".tecillas/persona-browser").write_text("exit 0")
        self.assertEqual(self.report(browser=True)["browser"], "missing")

    @unittest.skipUnless(os.name == "posix", "POSIX permissions")
    def test_broken_permissions_are_not_repaired_during_check(self):
        self.install("--client", "codex")
        database = self.profile / "core.sqlite3"
        database.chmod(0o644)
        report = self.report()
        self.assertFalse(report["profile"])
        self.assertTrue(report["runtime"])
        self.assertEqual(database.stat().st_mode & 0o777, 0o644)
