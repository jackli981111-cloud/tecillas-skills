"""Offline recall input, pagination and safe terminal rendering."""

import io
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
ENTRY = SCRIPTS.parent / "Recall.command"
sys.path.insert(0, str(SCRIPTS))
import recall_terminal as terminal


def hit(record=14, text="乌龙茶", offset=0):
    return {"id": record, "snippet": text, "kind": "note", "source": "manual",
            "offset": offset, "total": 5000}


def page(record=14, text="原文 🍵", offset=0, following=None):
    return {"id": record, "text": text, "offset": offset, "total": 5000, "next_offset": following}


def interact(lines, replies, size=(96, 30)):
    writer = io.StringIO()
    with patch.object(terminal.core, "run", side_effect=replies) as backend:
        terminal.session(io.StringIO(lines), writer, lambda: size)
    return writer.getvalue(), backend.call_args_list


class LocalSessionTests(unittest.TestCase):
    def test_no_default_disclosure_and_no_echo_of_search_terms(self):
        text, calls = interact("\n  \nb\nn\np\n/clear\nq\n", [])
        self.assertFalse(calls)
        self.assertNotIn("乌龙茶", text)
        query = "上次我说最喜欢哪种茶？🍵"
        text, calls = interact(query + "\nq\n", [{"results": [hit()]}])
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[0], ["recall"])
        self.assertEqual(calls[0].args[1].getvalue(), query.encode("utf-8"))
        self.assertIn("乌龙茶", text)
        self.assertNotIn("原文", text)
        self.assertNotIn(query, text)

    def test_selection_opens_match_page_then_navigates_in_both_directions(self):
        items = [hit(6), hit(89, "black tea", 2048)]
        text, calls = interact("tea\n9\nb\n2\nn\nn\np\np\np\nb\n/clear\nq\n", [
            {"results": items}, page(89, "第二页", 2048, 4096), page(89, "第三页", 4096),
            page(89, "第二页", 2048, 4096), page(89, "第一页", 0, 2048),
        ])
        self.assertEqual([call.args[0] for call in calls[1:]],
                         [["source", "89", "--offset", offset] for offset in ("2048", "4096", "2048", "0")])
        self.assertIn("No such number", text)
        self.assertIn("第三页", text)
        self.assertIn("第一页", text)
        self.assertNotIn("black tea", text.split(terminal.CLEAR)[-1])

    def test_small_window_unicode_screens_preserve_original_text(self):
        body = ("测试🍵 café\n" * 310)[:2048]
        parts = terminal.screens(body, 29, 5)
        self.assertEqual("".join(text for _, text in parts), body)
        for offset, text in parts:
            self.assertEqual(body[offset:offset + len(text)], text)
        self.assertGreater(len(parts), 5)
        out, calls = interact("饮料\n1\nn\np\nq\n", [{"results": [hit()]}, page(text=body)], (31, 14))
        self.assertEqual(len(calls), 2)
        self.assertIn(f"{parts[1][0] + 1}–", out)
        self.assertIn("测试🍵 café", out)

    def test_control_sequences_cannot_change_terminal_or_inject_rows(self):
        unsafe = "\x1b]52;c;abc\x07\x9b31m\u202e\r\nline\tend🧑‍💻"
        out, _ = interact("a\n1\nq\n", [{"results": [hit(text=unsafe)]}, page(text=unsafe)])
        for char in "\x1b\x07\x9b\u202e\r\t":
            self.assertNotIn(char, out.replace(terminal.CLEAR, ""))
        self.assertNotIn("\nline", terminal.safe(unsafe))
        self.assertIn("🧑‍💻", out)

    def test_query_limit_errors_and_failed_read_do_not_expose_internal_details(self):
        question = "🍜" * 256
        text, calls = interact(question + "x\n" + question + "\na\nbb\nc\n1\nd\nq\n", [
            {"results": []}, {"error": "unindexed"}, {"error": "invalid"},
            {"results": [hit()]}, {"error": "missing"}, ValueError("private secret"),
        ])
        self.assertEqual(len(calls), 6)
        self.assertEqual(calls[0].args[1].getvalue(), question.encode())
        for marker in ("256", "No matches", "Install.command", "Cannot read"):
            self.assertIn(marker, text)
        self.assertNotIn("private secret", text)

    def test_language_selection_reads_only_the_effective_language(self):
        self.assertEqual(set(terminal.MESSAGES), set(terminal.language.LANGUAGES))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "core.sqlite3"
            with patch.object(terminal.core, "database_path", return_value=path):
                self.assertEqual(terminal.display_language(), "en")
                self.assertFalse(path.exists())
                db = sqlite3.connect(path)
                with db:
                    terminal.core.initialize_schema(db)
                    terminal.language.update_ai_language(db, "fr-CA")
                    terminal.language.set_language(db, "zh-TW")
                db.close()
                path.chmod(0o600)
                before = path.read_bytes()
                self.assertEqual(terminal.display_language(), "zh-TW")
                self.assertEqual(path.read_bytes(), before)
                self.assertEqual(list(path.parent.iterdir()), [path])
        for code, words in terminal.MESSAGES.items():
            self.assertEqual(set(words), set(terminal.MESSAGES["en"]))
            writer = io.StringIO()
            terminal.session(io.StringIO("q\n"), writer, lambda: (96, 30), code)
            self.assertIn(words["help"], writer.getvalue())

    def test_refuses_pipes_and_query_arguments(self):
        for args in ([], ["secret"]):
            proc = subprocess.run([sys.executable, "-E", "-s", "-S", "-B",
                                   str(SCRIPTS / "recall_terminal.py"), *args],
                                  input=b"secret", capture_output=True, timeout=5)
            self.assertEqual(proc.returncode, 2)
            self.assertNotIn(b"secret", proc.stdout + proc.stderr)


@unittest.skipUnless(os.name == "posix", "POSIX terminal launcher")
class LauncherTest(unittest.TestCase):
    def test_command_in_isolated_terminal_network_blocked_and_no_history(self):
        import pty
        import select

        with tempfile.TemporaryDirectory(prefix="recall 终端 ") as dirname:
            root = Path(dirname).resolve()
            scripts = root / ".tecillas/runtime/persona-core/scripts"
            scripts.mkdir(parents=True)
            for name in ("recall_terminal.py", "daily_hook.py", "language.py"):
                shutil.copyfile(SCRIPTS / name, scripts / name)
            (scripts / "core.py").write_text("""
import sys
def database_path(home):
    raise ValueError()
def run(args, stream):
    try:
        sys.audit('socket.connect')
    except PermissionError:
        if args == ['recall'] and stream.read().decode() == '测试🍵':
            return {'results': [{'id': 1, 'source': 'manual', 'snippet': 'found fixture'}]}
    return {'error': 'invalid'}
""", encoding="utf-8")
            before = set(root.rglob("*"))
            master, slave = pty.openpty()
            self.addCleanup(os.close, master)
            env = {"HOME": str(root), "TERM": "xterm-256color", "PATH": os.environ["PATH"]}
            self.addCleanup(os.close, slave)
            proc = subprocess.Popen(["/bin/sh", str(ENTRY)], cwd=root, env=env,
                                    stdin=slave, stdout=slave, stderr=slave)
            try:
                os.write(master, "测试🍵\n/clear\nq\n".encode())
                self.assertEqual(proc.wait(timeout=6), 0)
                chunks = []
                while select.select([master], [], [], .1)[0]:
                    part = os.read(master, 8192)
                    if not part:
                        break
                    chunks.append(part)
                result = b"".join(chunks).decode()
            finally:
                if proc.poll() is None:
                    proc.kill()
                    proc.wait()
            self.assertIn(terminal.ENTER, result)
            self.assertIn("found fixture", result)
            self.assertTrue(result.endswith(terminal.LEAVE))
            self.assertEqual(before, set(root.rglob("*")))
