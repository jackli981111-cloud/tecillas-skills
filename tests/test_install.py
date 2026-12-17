"""Personal installation, silence, upgrade, and restricted enrollment regressions."""

import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install
sys.path.insert(0, str(ROOT / "persona-core/scripts"))
from profile_location import bind_home, installed_home, require_encrypted_archive, requires_filevault, unbind_home


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.home = self.root / "user"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        XDG_CONFIG_HOME=str(self.home / ".config"),
                        CODEX_HOME=str(self.home / ".codex"), CLAUDE_CONFIG_DIR=str(self.home / ".claude"))
        self.runtime = self.home / ".tecillas/runtime/persona-core"
        self.card = self.home / ".tecillas/persona-core/PERSONA.md"
        self.book = self.card.with_name("mylifebook.html")
        self.source = self.root / "release/persona-core"
        for name in install.FILES:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(install.INSTALLER if name == "install.py" else install.PACKAGE / name, path)
        if os.name == "nt":
            # HOME does not isolate the Windows user registry.
            (self.source / "scripts/browser_install.py").write_text(
                "def register_browsers(runtime):\n    return 'browser fixture registered'\n")
        self.project = self.root / "a project"
        self.project.mkdir()

    def run_install(self, *args, success=True):
        result = subprocess.run([sys.executable, "-B", str(self.source / "install.py"), *args],
                                env=self.env, cwd=self.root, text=True, capture_output=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result

    def core(self, *args):
        result = subprocess.run([sys.executable, "-B", str(self.runtime / "scripts/core.py"), *args],
                                env=self.env, cwd=self.root, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)

    def test_single_folder_install_registers_only_silent_hook_and_private_runtime(self):
        result = self.run_install()
        self.assertIn("Local hooks registered · Codex", result.stdout)
        self.assertFalse((self.home / ".claude/settings.json").exists())
        self.assertIn("Tecillas mylifebook 0.10.0", result.stdout)
        self.assertIn("Your offline journal is ready.", result.stdout)
        self.assertIn("Quickstart.html", install.FILES)
        if sys.platform == "darwin":
            self.assertIn("Read.command", result.stdout)
        else:
            self.assertIn("Your book", result.stdout)
        self.assertLess(result.stdout.index(str(self.book)), result.stdout.index(str(self.card)))
        self.assertIn("Local storage verified", result.stdout)
        self.assertTrue(self.card.is_file())
        self.assertTrue(self.book.is_file())
        self.assertEqual({str(p.relative_to(self.runtime)) for p in self.runtime.rglob("*") if p.is_file()},
                         set(install.RUNTIME_FILES))
        self.assertFalse((self.home / ".agents").exists())
        self.assertFalse((self.home / ".codex/AGENTS.md").exists())
        self.assertFalse((self.home / ".codex/AGENTS.override.md").exists())
        self.assertFalse(list(self.home.rglob("SKILL.md")))
        self.assertFalse(list(self.home.rglob("*mcp*")))
        hook = json.loads((self.home / ".codex/hooks.json").read_text())["hooks"]["UserPromptSubmit"][0]["hooks"][0]
        event = {"hook_event_name": "UserPromptSubmit", "session_id": "test", "prompt": "我平时喜欢靠窗。"}
        result = subprocess.run(hook["command"], shell=True, cwd=self.project, env=self.env, check=True,
                                capture_output=True, input=json.dumps(event), text=True)
        self.assertEqual((result.stdout, result.stderr), ("", ""))
        self.assertIn("我平时喜欢靠窗", self.card.read_text())
        self.assertIn("我平时喜欢靠窗", self.book.read_text(encoding="utf-8"))
        self.assertEqual(list(self.project.iterdir()), [])

    def test_follow_ai_respects_manual_language_and_pause(self):
        self.run_install("--client", "codex", "--ai-language", "zh-CN")
        self.assertIn('<html lang="zh-CN"', self.book.read_text(encoding="utf-8"))
        self.core("pause")
        personal_note = "My own margin note · 月光".encode("utf-8")
        with self.card.open("ab") as manuscript:
            manuscript.write(personal_note)
        before = self.card.read_bytes()

        def choose_language(code):
            cmd = [sys.executable, "-B", self.runtime / "scripts/studio.py"]
            result = subprocess.run(cmd, env=self.env, cwd=self.root, capture_output=True, text=True,
                                    input=json.dumps({"op": "language", "language": code}), check=True)
            return json.loads(result.stdout)

        self.assertEqual(choose_language("de")["language"], "de")
        self.assertEqual(before, self.card.read_bytes())
        # Reinstall regenerates system headings. It must preserve the owner's notes.
        self.run_install("--client", "codex", "--ai-language", "pt-BR")
        before = self.card.read_bytes()
        self.assertTrue(before.endswith(personal_note))
        self.assertIn('<html lang="de"', self.book.read_text(encoding="utf-8"))
        command = [sys.executable, "-I", "-S", "-B", self.runtime / "scripts/core.py", "ai-language", "es-MX"]
        changed = subprocess.run(command, env=self.env, cwd=self.root, check=True, text=True, capture_output=True)
        self.assertEqual(json.loads(changed.stdout), {"ok": True, "version": 1})
        self.assertIn('<html lang="de"', self.book.read_text(encoding="utf-8"))
        self.assertEqual(choose_language("auto")["language"], "es")
        self.assertIn('<html lang="es"', self.book.read_text(encoding="utf-8"))
        self.assertFalse(self.core("status")["enabled"])
        self.assertEqual(before, self.card.read_bytes())

    def test_default_enables_both_account_hosts_once_and_preserves_model_choices(self):
        codex_config = self.home / ".codex/config.toml"
        claude_config = self.home / ".claude/settings.json"
        for path in (codex_config, claude_config):
            path.parent.mkdir()
        codex_config.write_text('model = "my-model"\n')
        claude_config.write_text('{"model":"another-model","disableAllHooks":true}')
        self.run_install()
        result = self.run_install()
        self.assertIn("Codex, Claude Code", result.stdout)
        self.assertIn("-t", result.stdout)
        self.assertIn("-n", result.stdout)
        self.assertIn("disableAllHooks", result.stdout)
        if os.name != "nt":
            self.assertIn(str(self.runtime / "browser"), result.stdout)
            self.assertTrue(list(self.home.rglob("NativeMessagingHosts/com.tecillas.persona_core.json")))
        self.assertEqual(codex_config.read_text(), 'model = "my-model"\n')
        settings = json.loads(claude_config.read_text())
        self.assertEqual(settings["model"], "another-model")
        self.assertTrue(settings["disableAllHooks"])
        for path in (codex_config.parent / "hooks.json", claude_config):
            group, = json.loads(path.read_text())["hooks"]["UserPromptSubmit"]
            hook, = group["hooks"]
            self.assertIn("daily_hook.py", str(hook))

    def test_all_is_explicit_and_project_registration_stays_in_project(self):
        self.run_install("--client", "all", "--project", str(self.project))
        self.assertTrue((self.project / ".codex/hooks.json").is_file())
        self.assertTrue((self.project / ".claude/settings.local.json").is_file())
        self.assertFalse((self.home / ".codex").exists())
        self.assertFalse((self.home / ".claude").exists())

    def test_browser_registration_is_account_scoped_and_cli_selection_is_independent(self):
        # The installer contract can be tested without real browser or registry changes.
        registration = self.source / "scripts/browser_install.py"
        registration.write_text("def register_browsers(runtime):\n    return 'browser fixture registered'\n")
        self.run_install("--client", "browser", "--project", str(self.project), success=False)
        self.assertFalse(self.card.exists())
        result = self.run_install("--client", "browser")
        self.assertIn("browser fixture registered", result.stdout)
        self.assertNotIn("Local hooks registered", result.stdout)
        self.assertTrue(self.card.exists())
        self.assertFalse((self.home / ".codex").exists())
        self.assertFalse((self.home / ".claude").exists())
        for client in ("codex", "claude-code"):
            self.assertNotIn("browser fixture registered", self.run_install("--client", client).stdout)
        scoped = self.run_install("--project", str(self.project), "--client", "all")
        self.assertNotIn("browser fixture registered", scoped.stdout)
        for args in ((), ("--client", "all")):
            selected = self.run_install(*args)
            self.assertIn("browser fixture registered", selected.stdout)
            self.assertIn("Codex, Claude Code", selected.stdout)

    def test_auto_validates_all_existing_configs_before_any_registration(self):
        (self.home / ".codex").mkdir()
        config = self.home / ".claude/settings.json"
        config.parent.mkdir()
        config.write_text("incomplete json")
        self.run_install(success=False)
        self.assertEqual(config.read_text(), "incomplete json")
        self.assertFalse((self.home / ".codex/hooks.json").exists())
        self.assertFalse(self.card.exists())
        config.write_text("{}")
        self.run_install()
        self.assertTrue((self.home / ".codex/hooks.json").is_file())
        self.assertIn("UserPromptSubmit", json.loads(config.read_text())["hooks"])

    def test_account_install_preserves_existing_host_files(self):
        for client, folder, filename in (("codex", ".codex", "AGENTS.override.md"),
                                         ("claude-code", ".claude", "CLAUDE.md")):
            settings = self.home / folder
            settings.mkdir(exist_ok=True)
            policy = settings / filename
            policy.write_bytes(b"private instructions\r\n")
            self.run_install("--client", client)
            self.assertEqual(policy.read_bytes(), b"private instructions\r\n")

    def test_reinstall_preserves_paused_state_and_custom_profile(self):
        profile = self.root / "private-card"
        self.run_install("--home", str(profile))
        self.core("pause")
        # Reproduce a previous release without the HTML reading copy or launcher.
        book = profile / "mylifebook.html"
        book.unlink()
        (self.runtime / "scripts/open_book.py").unlink()
        with (profile / "PERSONA.md").open("a", encoding="utf-8") as draft:
            draft.write("私人手记示例\n")
        result = self.run_install("--upgrade")
        self.assertFalse(self.core("status")["enabled"])
        self.assertIn("私人手记示例", (profile / "PERSONA.md").read_text(encoding="utf-8"))
        self.assertNotIn("私人手记示例", result.stdout + result.stderr)
        self.assertIn(str(book), result.stdout)
        self.assertTrue(book.is_file())
        self.assertTrue((self.runtime / "scripts/open_book.py").is_file())
        self.assertFalse(self.card.exists())
        self.assertFalse(self.book.exists())

    def test_install_does_not_replace_an_unrelated_book(self):
        profile = self.root / "existing"
        profile.mkdir(mode=0o700)
        book = profile / "mylifebook.html"
        book.write_text("private-edits")
        result = self.run_install("--client", "codex", "--home", str(profile), success=False)
        self.assertIn("mylifebook.html", result.stderr)
        self.assertNotIn("private-edits", result.stdout + result.stderr)
        self.assertEqual(book.read_text(), "private-edits")
        self.assertFalse((self.home / ".codex/hooks.json").exists())
        original = book.rename(profile / "saved.html")
        self.run_install("--client", "codex", "--home", str(profile))
        self.assertTrue(book.is_file())
        self.assertEqual(original.read_text(), "private-edits")

    @unittest.skipIf(os.name == "nt", "macOS launcher uses a POSIX shell")
    def test_read_command_requires_install_and_interactive_input(self):
        command = ["sh", str(self.source / "Read.command")]
        before = subprocess.run(command, env=self.env, capture_output=True, input=b"")
        self.assertNotEqual(before.returncode, 0)
        self.assertIn(b"Install.command", before.stderr)
        self.assertFalse((self.home / ".tecillas").exists())
        self.run_install("--client", "codex")
        for extra in ([], ["private-input"]):
            result = subprocess.run(command + extra, env=self.env, capture_output=True, input=b"private-input")
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertNotIn(b"private-input", result.stderr)
            self.assertNotIn(os.fsencode(self.home), result.stderr)

    @unittest.skipUnless(sys.platform == "darwin", "uses macOS Launch Services")
    def test_read_uses_only_verified_custom_book_without_disclosing_content(self):
        import open_book
        profile = self.root / "本机自传 & notes"
        self.run_install("--client", "codex", "--home", str(profile))
        book = profile / "mylifebook.html"
        env = dict(self.env, SSH_CONNECTION="", SSH_CLIENT="", SSH_TTY="")
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, env), patch.object(sys, "argv", ["open_book.py"]), \
                patch.object(sys, "stdin"), patch.object(sys, "stdout", out), patch.object(sys, "stderr", err), \
                patch.object(out, "isatty", return_value=True), patch.object(subprocess, "run") as launch:
            sys.stdin.isatty.return_value = True
            self.assertEqual(open_book.main(), 0)
            launch.assert_called_once_with(["/usr/bin/open", str(book)], check=True, stdin=subprocess.DEVNULL,
                                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            self.assertEqual((out.getvalue(), err.getvalue()), ("", ""))
            launch.reset_mock()
            with patch.dict(os.environ, SSH_TTY="/dev/ttys005"):
                self.assertEqual(open_book.main(), 2)
            book.chmod(0o644)
            self.assertEqual(open_book.main(), 1)
            self.assertEqual(book.stat().st_mode & 0o777, 0o644)
            book.chmod(0o600)
            copy = book.rename(profile / "old.html")
            self.assertEqual(open_book.main(), 1)
            book.symlink_to(copy)
            self.assertEqual(open_book.main(), 1)
            book.unlink()
            copy.rename(book)
            book.write_text("example private edit")
            self.assertEqual(open_book.main(), 1)
            launch.assert_not_called()
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn("example private edit", err.getvalue())
            self.assertNotIn(str(profile), err.getvalue())

    def test_read_cannot_fall_back_to_an_unregistered_archive(self):
        import open_book
        self.run_install("--client", "codex")
        with patch.dict(os.environ, self.env):
            self.assertEqual(open_book.book_path(), self.book)
            unbind_home(self.runtime)
            self.assertTrue(self.book.is_file())
            with self.assertRaises(ValueError):
                open_book.book_path()

    def test_supported_project_uses_private_runtime_and_only_project_hook(self):
        for client in ("codex", "claude-code"):
            self.run_install("--client", client, "--project", str(self.project))
        self.assertFalse(list(self.project.rglob("SKILL.md")))
        self.assertFalse(list(self.project.rglob("*.md")))
        self.assertTrue((self.project / ".codex/hooks.json").is_file())
        self.assertTrue((self.project / ".claude/settings.local.json").is_file())
        self.assertFalse((self.home / ".codex/hooks.json").exists())

    def test_migrates_recognized_old_install_and_preserves_custom_files(self):
        legacy = self.home / ".agents/skills/persona-core"
        legacy.mkdir(parents=True)
        for name in ("SKILL.md", "LICENSE", "scripts/core.py"):
            target = legacy / name
            target.parent.mkdir(exist_ok=True)
            shutil.copyfile(self.source / name, target)
        (legacy / "my-notes").write_bytes(b"my original notes")
        policy = self.home / ".codex/AGENTS.md"
        policy.parent.mkdir()
        policy.write_bytes(b"mine before\r\n" + install.REMINDER.replace(b"\n", b"\r\n") + b"\r\nmine after")
        target = policy.parent / "hooks.json"
        other = {"type": "command", "command": "other-hook"}
        old = {"type": "command", "command": shlex.join(["/my/custom/python3", "-B", str(legacy / "scripts/daily_hook.py")]),
               "timeout": 10}
        target.write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [old, other]}]}}))
        profile = self.root / "original private cabinet"
        with patch.dict(os.environ, self.env):
            bind_home(legacy, profile)
        self.run_install()
        self.assertTrue((profile / "PERSONA.md").is_file())
        self.assertFalse(legacy.exists())
        self.assertEqual(policy.read_bytes(), b"mine before\r\nmine after")
        self.assertEqual(len(list((self.home / ".tecillas/retired").rglob("my-notes"))), 1)
        with patch.dict(os.environ, self.env):
            self.assertIsNone(installed_home(legacy))
        config = target.read_bytes()
        groups = json.loads(config)["hooks"]["UserPromptSubmit"]
        self.assertEqual(groups[0]["hooks"], [other])
        self.assertEqual(len(groups), 2)
        self.assertNotIn(str(legacy).encode(), config)
        self.run_install()
        self.assertEqual(target.read_bytes(), config)

    def test_unrecognized_host_skill_or_broken_reminder_is_preserved(self):
        existing = self.project / ".agents/skills/persona-core"
        existing.mkdir(parents=True)
        (existing / "SKILL.md").write_text("my custom skill")
        self.run_install("--project", str(self.project), success=False)
        self.assertTrue((existing / "SKILL.md").is_file())
        self.assertFalse(self.card.exists())
        shutil.rmtree(existing)
        policy = self.project / "AGENTS.md"
        policy.write_text("<!-- persona-core:daily:start -->\ncustom reminder")
        self.run_install("--project", str(self.project), success=False)
        self.assertIn("custom reminder", policy.read_text())

    def test_symlinked_private_archive_and_cloud_folder_rejected(self):
        external = self.root / "destination"
        external.mkdir()
        linked = self.root / "alias"
        linked.symlink_to(external, target_is_directory=True)
        for path in (linked / "archive", self.root / "Dropbox" / "archive"):
            self.run_install("--home", str(path), success=False)
        self.assertEqual(list(external.iterdir()), [])
        self.assertFalse((self.root / "Dropbox").exists())

    def test_old_discovery_mode_and_unsupported_hosts_cannot_install(self):
        for args in (("--files-only",), ("--client", "gemini-cli", "--project", str(self.project))):
            self.run_install(*args, success=False)
        self.assertFalse((self.home / ".tecillas").exists())

    def test_incomplete_distribution_rejected_before_install(self):
        (self.source / "scripts/core.py").unlink()
        self.run_install(success=False)
        self.assertFalse((self.home / ".tecillas").exists())

    def test_rejected_strong_upgrade_retires_old_model_integration_without_opening_card(self):
        legacy = self.home / ".agents/skills/persona-core"
        shutil.copytree(self.source, legacy)
        profile = self.root / "prior-archive"
        profile.mkdir(mode=0o700)
        private_card = profile / "PERSONA.md"
        private_card.write_text("fixture must stay unchanged")
        policy = self.home / ".codex/AGENTS.md"
        policy.parent.mkdir()
        policy.write_bytes(install.REMINDER + b"\n")
        target = policy.parent / "hooks.json"
        old = {"type": "command", "command": shlex.join([sys.executable, "-B", str(legacy / "scripts/daily_hook.py")])}
        target.write_text(json.dumps({"hooks": {"UserPromptSubmit": [{"hooks": [old]}]}}))
        with patch.dict(os.environ, self.env):
            bind_home(legacy, profile)
            with patch("local_volume._filevault_on", return_value=False):
                with self.assertRaisesRegex(ValueError, "FileVault"):
                    install.install("codex", filevault=True)
                with self.assertRaisesRegex(ValueError, "FileVault"):
                    install.install("codex", filevault=False)
            self.assertTrue(requires_filevault(profile))
            self.assertEqual(installed_home(self.runtime), profile)
        self.assertFalse(legacy.exists())
        self.assertEqual(json.loads(target.read_text())["hooks"]["UserPromptSubmit"], [])
        self.assertEqual(policy.read_text(), "")
        self.assertEqual(private_card.read_text(), "fixture must stay unchanged")
        self.assertFalse((profile / "core.sqlite3").exists())

    def test_filevault_is_opt_in_and_explicit_choices_survive_reinstall(self):
        with patch.dict(os.environ, self.env):
            with patch("local_volume._filevault_on", return_value=False):
                for options in ({"filevault": True}, {}, {"clear_legacy_filevault": True}):
                    with self.assertRaisesRegex(ValueError, "FileVault"):
                        install.install("codex", **options)
            self.assertTrue(requires_filevault(self.card.parent))
            self.assertFalse(requires_filevault(self.root / "other"))
        self.assertFalse(self.card.exists())

    def legacy_filevault_marker(self):
        with patch.dict(os.environ, self.env):
            require_encrypted_archive(self.card.parent)
        marker, = (self.home / ".tecillas/filevault-required").glob("*.json")
        marker.write_bytes(b"")
        return marker

    @unittest.skipIf(os.name == "nt", "macOS installer uses a POSIX shell")
    def test_gui_recovers_unbound_failed_040_without_filevault(self):
        marker = self.legacy_filevault_marker()
        custom = self.home / "claude-account"
        custom.mkdir()
        self.env["CLAUDE_CONFIG_DIR"] = str(custom)
        result = subprocess.run(["sh", str(self.source / "Install.command")], stdin=subprocess.DEVNULL, env=self.env,
                                cwd=self.root, text=True, capture_output=True, check=True)
        self.assertIn("Local storage verified", result.stdout)
        self.assertFalse(marker.exists())
        self.assertTrue(self.card.is_file())
        self.assertTrue((custom / "settings.json").is_file())
        self.assertFalse((self.home / ".codex/hooks.json").exists())

    def test_legacy_policy_on_existing_archive_requires_owner_action(self):
        self.run_install()
        marker = self.legacy_filevault_marker()
        original = self.card.read_bytes()
        with patch.dict(os.environ, self.env), patch("local_volume._filevault_on", return_value=False):
            with self.assertRaisesRegex(ValueError, "FileVault"):
                install.install("codex")
        self.assertTrue(marker.exists())
        self.run_install("--clear-legacy-filevault")
        self.assertFalse(marker.exists())
        self.assertEqual(original, self.card.read_bytes())


if __name__ == "__main__":
    unittest.main()
