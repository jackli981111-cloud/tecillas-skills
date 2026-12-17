"""Use fake host drafts only. No model, real account, or keyboard is involved."""

import contextlib
import io
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import terminal_tab


class CompletionTests(unittest.TestCase):
    def test_manual_suffix(self):
        self.assertEqual(terminal_tab.suffix("我喜欢晚霞"), " -t")
        self.assertEqual(terminal_tab.suffix("I like rice "), "-t")
        self.assertEqual(terminal_tab.suffix("第一行\n第二行🙂"), " -t")

    def test_leave_marked_or_ineligible_drafts_unchanged(self):
        for draft in ("", "  \n ", "-n", "我喜欢晚霞-t", "my note -n  ", "my note -n-t",
                      "my note -t-n", "my note-n", "🙂-n", "我喜欢晚霞 -t\n-n -t",
                      "/mo", " @foo", "提问 @路径", "$skill", "!ls", "git status",
                      "示例\n```sh\nls", "# context\n", "x\x00y"):
            with self.subTest(draft=draft):
                self.assertEqual(terminal_tab.suffix(draft), "")


@unittest.skipUnless(os.name == "posix", "The opt-in CLI launcher is POSIX-only.")
class DraftEditorTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory(prefix="draft 'testing ")
        self.addCleanup(work.cleanup)
        self.home = Path(work.name).resolve()
        self.parent = self.home / ".codex" / "editor"
        self.parent.mkdir(parents=True)
        self.draft = self.parent / ".tmpr9Hz1s.md"
        self.draft.write_text("我喜欢晚霞", encoding="utf-8")
        self.draft.chmod(0o600)
        env = patch.dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.home),
                         TMPDIR=str(self.home), EDITOR="original")
        env.start()
        self.addCleanup(env.stop)

    def launched(self, host):
        with patch.object(terminal_tab.shutil, "which", return_value="/bin/" + host), \
                patch.object(os, "execve") as start, contextlib.redirect_stderr(io.StringIO()):
            terminal_tab.launch(host)
        executable, args, env = start.call_args.args
        self.assertEqual(executable, "/bin/" + host)
        self.assertEqual(args[0], executable)
        self.assertEqual(os.environ["EDITOR"], "original")
        self.assertEqual(env["VISUAL"], env["EDITOR"])
        return args[1:], env

    def run_editor(self, env, path, code=0):
        proc = subprocess.run([*shlex.split(env["VISUAL"]), str(path)], env=env,
                              capture_output=True, cwd=self.home, timeout=5)
        self.assertEqual(proc.returncode, code)
        self.assertEqual((proc.stdout, proc.stderr), (b"", b""))

    def test_codex_launch_strict_editor_only_and_repeat(self):
        opts, env = self.launched("codex")
        self.assertIn("--strict-config", opts)
        self.assertIn('tui.keymap.global.open_external_editor=["tab"]', opts)
        self.assertIn("tui.keymap.composer.queue=[]", opts)
        before = list(self.home.rglob("*"))
        self.run_editor(env, self.draft)
        self.run_editor(env, self.draft)
        self.assertEqual(self.draft.read_text(encoding="utf-8"), "我喜欢晚霞 -t")
        self.assertEqual(before, list(self.home.rglob("*")))
        self.draft.write_bytes("我习惯看地图 -n\r\n".encode())
        self.run_editor(env, self.draft)
        self.assertEqual(self.draft.read_bytes(), "我习惯看地图 -n\r\n".encode())

    def test_claude_fixture_and_context(self):
        opts, env = self.launched("claude")
        self.assertEqual(opts, [])
        scratch = self.home / "claude-prompt-12345678-abcd-0123-4567-abcd98765432.md"
        self.draft.rename(scratch)
        self.run_editor(env, scratch)
        self.assertEqual(scratch.read_text(encoding="utf-8"), "我喜欢晚霞 -t")
        scratch.write_bytes(b"# prior assistant response\n\n")
        self.run_editor(env, scratch)
        self.assertEqual(scratch.read_bytes(), b"# prior assistant response\n\n")

    def test_unrelated_and_unsafe_files_are_refused(self):
        _, env = self.launched("codex")
        expected = self.draft.read_bytes()
        link = self.parent / ".tmpabcd12.md"
        link.symlink_to(self.draft)
        self.run_editor(env, link, 1)
        link.unlink()
        os.link(self.draft, link)
        self.run_editor(env, self.draft, 1)
        link.unlink()
        self.draft.chmod(0o644)
        self.run_editor(env, self.draft, 1)
        self.draft.chmod(0o600)
        other = self.home / self.draft.name
        self.draft.rename(other)
        self.run_editor(env, other, 1)
        self.assertEqual(other.read_bytes(), expected)

    def test_never_accepts_a_pipe_in_place_of_an_interactive_session(self):
        proc = subprocess.run([sys.executable, "-B", str(SCRIPTS / "terminal_tab.py"), "codex"],
                              capture_output=True, input=b"mock private input", timeout=5)
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn(b"mock private input", proc.stdout + proc.stderr)
