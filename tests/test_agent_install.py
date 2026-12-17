"""Verify the public JSON installer with disposable OS accounts and synthetic data."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
META = json.loads((ROOT / "install.json").read_text(encoding="utf-8"))


@unittest.skipIf(getattr(os, "geteuid", lambda: -1)() == 0, "local user session only")
class AgentInstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "Synthetic 个人文件夹"
        self.home.mkdir(mode=0o700)
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        CODEX_HOME=str(self.home / ".codex"),
                        CLAUDE_CONFIG_DIR=str(self.home / ".claude"),
                        XDG_CONFIG_HOME=str(self.home / ".config"))
        for k in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY", "SUDO_USER", "CODESPACES"):
            self.env.pop(k, None)
        self.source = ROOT
        self.runtime = self.home / ".tecillas/runtime/persona-core"

    def run_agent(self, *args, check=False, ok=True):
        cmd = META["commands"]["windows" if os.name == "nt" else "macos" if sys.platform == "darwin" else "linux"]
        task = cmd["check" if check else "install"]
        command = [sys.executable, *task[task.index("-I"):], *args]
        proc = subprocess.run(command, cwd=self.source, env=self.env, timeout=25, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True)
        self.assertFalse(proc.stderr, proc.stderr)
        self.assertEqual(len(proc.stdout.splitlines()), 1)
        report = json.loads(proc.stdout)
        self.assertEqual(report["ok"], ok, report)
        self.assertEqual(report["version"], META["version"])
        self.assertEqual(proc.returncode, 0 if ok else 1)
        self.assertNotIn("Synthetic", proc.stdout)
        self.assertNotIn("private-value", proc.stdout)
        return report

    @unittest.skipIf(os.name == "nt", "avoid writing to the actual Windows registry")
    def test_silent_zip_and_persistent_shortcuts(self):
        release = self.root / "release.zip"
        subprocess.run([sys.executable, "-B", ROOT / "build_skill.py", "--output", release],
                       cwd=self.root, env=self.env, check=True)
        with zipfile.ZipFile(release) as z:
            z.extractall(self.root / "dist")
        self.source = self.root / "dist" / META["release"]["working_directory"]
        self.assertFalse(self.run_agent(check=True, ok=False)["runtime"])
        self.assertFalse((self.home / ".tecillas").exists())
        result = self.run_agent()
        self.assertEqual(result["hooks"], {})
        self.assertEqual(result["browser"], "registered")
        self.assertFalse((self.home / ".codex").exists())
        self.assertIn("no_cli_hook_selected", result["next"])
        self.assertEqual(self.run_agent(check=True)["mode"], "check")
        if sys.platform == "darwin":
            launch = self.home / result["launcher_dir"][2:]
            self.assertTrue(os.access(launch / "Studio.command", os.X_OK))
            self.assertTrue((launch / "快速上手.html").is_file())
            (launch / "Read.command").write_text("preserve")
            self.assertEqual(self.run_agent(ok=False)["error"], "launcher_conflict")
            self.assertEqual((launch / "Read.command").read_text(), "preserve")

    @unittest.skipIf(os.name == "nt", "avoid writing to the actual Windows registry")
    def test_detect_disabled_reinstall_and_keep_pause(self):
        settings = self.home / ".claude/settings.json"
        settings.parent.mkdir()
        settings.write_text('{"model":"private-value","disableAllHooks":true}')
        (self.home / ".codex").mkdir()
        result = self.run_agent()
        self.assertEqual(result["hooks"], {"codex": "registered", "claude-code": "disabled"})
        self.assertIn("claude_hooks_disabled", result["next"])
        subprocess.run([sys.executable, "-B", self.runtime / "scripts/core.py", "pause"], env=self.env,
                       check=True, capture_output=True, cwd=self.root)
        again = self.run_agent()
        self.assertFalse(again["enabled"])
        self.assertIn("capture_remains_paused", again["next"])
        self.assertFalse(self.run_agent(check=True)["enabled"])
        for path in (self.home / ".codex/hooks.json", settings):
            self.assertEqual(path.read_text().count("daily_hook.py"), 1)
        self.assertEqual(json.loads(settings.read_text())["model"], "private-value")

    def test_error_does_not_dump_settings_or_write_in_cloud(self):
        self.env["CODESPACES"] = "true"
        self.assertEqual(self.run_agent("--client", "codex", ok=False)["error"], "run_in_local_user_session")
        self.assertFalse((self.home / ".tecillas").exists())
        self.env.pop("CODESPACES")
        configuration = self.home / ".codex/hooks.json"
        configuration.parent.mkdir()
        configuration.write_text('{"model":"private-value"')
        self.assertEqual(self.run_agent("--client", "codex", ok=False)["error"], "invalid_existing_json")
        self.assertEqual(configuration.read_text(), '{"model":"private-value"')
        self.assertFalse(self.runtime.exists())

    def test_no_privileged_flags_and_tampering_fails(self):
        self.assertEqual(self.run_agent("--clear-legacy-filevault", ok=False)["error"], "unsupported_agent_option")
        self.assertFalse((self.home / ".tecillas").exists())
        r = self.run_agent("--client", "codex")
        self.assertEqual(r["browser"], "not_requested")
        self.assertEqual(r["hooks"], {"codex":"registered"})
        (self.runtime / "scripts/core.py").write_text("raise SystemExit('private-value')")
        report = self.run_agent("--client", "codex", check=True, ok=False)
        self.assertFalse(report["runtime"])
        self.assertFalse(report["profile"])

    def test_reply_language_is_optional_private_and_install_only(self):
        client = ("--client", "codex")
        option = META["optional_install_arguments"]["ai_language"]
        self.assertEqual(option["flag"], "--ai-language")
        self.assertEqual(option["example"], ["--ai-language", "zh-CN"])
        for commands in META["commands"].values():
            for base in ("install", "check"):
                self.assertNotIn(option["flag"], commands[base])
        report = self.run_agent(*client, option["flag"], "zh-Hant-HK")
        self.assertNotIn("zh-Hant-HK", json.dumps(report))
        self.assertNotIn("zh-TW", json.dumps(report))
        self.assertNotIn("zh-Hant-HK", (self.home / ".codex/hooks.json").read_text())
        self.assertTrue((self.runtime / "browser/language.js").is_file())
        book = self.home / ".tecillas/persona-core/mylifebook.html"
        self.assertIn('<html lang="zh-TW"', book.read_text(encoding="utf-8"))
        before = book.read_bytes()
        denied = self.run_agent(*client, "--ai-language", "fr", check=True, ok=False)
        self.assertEqual(denied["error"], "unsupported_agent_option")
        self.assertEqual(before, book.read_bytes())
        self.run_agent(*client, "--ai-language", "private-value")
        self.assertIn('<html lang="zh-TW"', book.read_text(encoding="utf-8"))
        self.run_agent(*client, "--ai-language", "fr-CA")
        self.assertIn('<html lang="fr"', book.read_text(encoding="utf-8"))
        self.run_agent(*client)
        self.assertIn('<html lang="fr"', book.read_text(encoding="utf-8"))
