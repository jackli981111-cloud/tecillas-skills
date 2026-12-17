"""Exercise the local Codex editor in an isolated terminal with synthetic data."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core/scripts"
sys.path.insert(0, str(SCRIPTS))
import terminal_tab as tab


@unittest.skipUnless(os.name == "posix", "Codex-Tab requires a POSIX terminal")
class LocalPanelTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="回顾 panel ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.codex = self.home / ".codex"
        self.draft = self.codex / "editor/.tmpA1cD34.md"
        self.draft.parent.mkdir(parents=True)
        self.draft.write_bytes(b"-r")
        self.draft.chmod(0o600)
        self.env = {"HOME": str(self.home), "CODEX_HOME": str(self.codex),
                    "TERM": "xterm-256color", "TECILLAS_TAB_PID": str(os.getpid())}
        scripts = self.home / "scripts"
        scripts.mkdir()
        for name in ("terminal_tab.py", "recall_terminal.py", "language.py", "daily_hook.py"):
            shutil.copyfile(SCRIPTS / name, scripts / name)
        (scripts / "core.py").write_text("""
import sys
def database_path(home):
    raise ValueError("test profile with no preference")
def run(args, stream):
    try:
        sys.audit('socket.connect')
    except PermissionError:
        if args == ['recall'] and stream.read().decode() == '纸船':
            return {'results': [{'id': 1, 'source': 'manual', 'snippet': '测试灯塔'}]}
    return {'error': 'invalid'}
""", encoding="utf-8")
        self.command = [sys.executable, "-E", "-s", "-S", "-B", str(scripts / "terminal_tab.py"),
                        "--edit", "codex", str(self.draft)]

    def test_exact_codex_trigger_only_and_protected_drafts(self):
        with patch.dict(os.environ, self.env), patch.object(tab, "inline_recall") as panel:
            for text in ("-R", "  -r", "-r ", "-r\n", "纸船 -r", "纸船-r", "草稿\n-r", "-n -r"):
                self.draft.write_bytes(text.encode())
                self.assertEqual(tab.edit("codex", self.draft), 0)
                self.assertEqual(self.draft.read_bytes(), text.encode())
            self.draft.write_bytes(b"-r")
            with patch.object(tab, "draft_path", return_value=True):
                self.assertEqual(tab.edit("claude", self.draft), 0)
            panel.assert_not_called()
            self.assertEqual(tab.edit("codex", self.draft), 0)
            panel.assert_called_once_with()
            self.assertEqual(self.draft.read_bytes(), b"-r")
            self.assertEqual(tab.suffix("普通草稿"), " -t")

    def test_redirected_editor_is_silent(self):
        result = subprocess.run(self.command, input="纸船\n".encode(), cwd=self.home,
                                env=self.env, capture_output=True, timeout=5, check=True)
        self.assertEqual((result.stdout, result.stderr), (b"", b""))
        self.assertEqual(self.draft.read_bytes(), b"-r")

    def run_panel(self, raw, quit_keys):
        import fcntl
        import pty
        import select
        import struct
        import termios
        import tty

        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 100, 0, 0))
        if raw:
            tty.setraw(slave)
        # Check the restored TTY while the simulated host still owns its session.
        own_tty = """
import fcntl,os,select,subprocess,sys,termios
fcntl.ioctl(0, termios.TIOCSCTTY, 0)
saved = termios.tcgetattr(0)
os.environ['TECILLAS_TAB_PID'] = str(os.getpid())
subprocess.run(sys.argv[1:], timeout=10, check=True)
assert termios.tcgetattr(0) == saved
assert not select.select([0], [], [], .05)[0]
"""
        proc = subprocess.Popen([sys.executable, "-I", "-S", "-c", own_tty, *self.command],
                                env=self.env, cwd=self.home, start_new_session=True,
                                stdin=slave, stdout=slave, stderr=slave)

        def read_until(marker):
            data = bytearray()
            deadline = time.monotonic() + 4
            while marker.encode() not in data:
                if time.monotonic() > deadline:
                    self.fail(f"missing terminal output {marker!r}: {data!r}")
                if select.select([master], [], [], .05)[0]:
                    data.extend(os.read(master, 16384))
            return data.decode("utf-8")

        try:
            start = read_until("› ")
            self.assertIn("\033[?1049h", start)
            self.assertNotIn("测试灯塔", start)
            # A pasted quit command and newline must not return input to the host.
            os.write(master, b"\033[200~q\rPRIVATE\033[201~\025")
            os.write(master, "纸山\b船\r".encode())
            self.assertIn("Saved by you", read_until("测试灯塔"))
            os.write(master, quit_keys + b"NEVERFORWARD\r")
            end = read_until("\033[?1049l")
            self.assertEqual(proc.wait(timeout=4), 0)
            self.assertIn("\033[2J\033[H", end)
            self.assertNotIn("NEVERFORWARD", end)
            self.assertEqual([p for p in self.codex.rglob("*") if p.is_file()], [self.draft])
            self.assertEqual(self.draft.read_bytes(), b"-r")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=2)

    def test_raw_pty_exit_and_discard_queued_input(self):
        self.run_panel(True, b"q\r")

    def test_cooked_pty_interrupt_and_restore_echo(self):
        self.run_panel(False, b"\003")


if __name__ == "__main__":
    unittest.main()
