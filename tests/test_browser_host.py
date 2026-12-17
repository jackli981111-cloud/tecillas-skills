"""Exercise local native messaging without any real browser profile or network."""
import base64
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import struct
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
HOST = "com.tecillas.persona_core"
ORIGIN = "chrome-extension://bpklfblkjblhfkippaeailofimfpnakh/"


def frame(prompt, **fields):
    event = dict(hook_event_name="UserPromptSubmit", prompt=prompt, turn_id="local-turn")
    event.update(fields)
    body = json.dumps(event, ensure_ascii=False).encode("utf-8")
    return struct.pack("=I", len(body)) + body


class ExtensionTests(unittest.TestCase):
    def test_identity_and_permissions(self):
        path = ROOT / "persona-core/browser"
        manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
        key = base64.b64decode(manifest["key"], validate=True)
        extension_id = hashlib.sha256(key).hexdigest()[:32].translate(
            str.maketrans("0123456789abcdef", "abcdefghijklmnop"))
        self.assertEqual(ORIGIN, "chrome-extension://" + extension_id + "/")
        self.assertEqual(manifest["permissions"], ["nativeMessaging"])
        self.assertEqual(manifest["incognito"], "not_allowed")
        self.assertNotIn("externally_connectable", manifest)
        self.assertNotIn("host_permissions", manifest)
        self.assertIn("connect-src 'none'", manifest["content_security_policy"]["extension_pages"])
        for entry in manifest["content_scripts"]:
            self.assertFalse(entry.get("all_frames"))
            for pattern in entry["matches"]:
                self.assertRegex(pattern, r"^https://[a-z0-9.-]+/\*$")
        worker = (path / manifest["background"]["service_worker"]).read_text(encoding="utf-8")
        self.assertIn('"' + HOST + '"', worker)


@unittest.skipIf(os.name == "nt", "A temporary user directory does not isolate the Windows registry.")
class BrowserHostTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name).resolve() / "test user's space"
        self.home.mkdir()
        self.env = dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                        XDG_CONFIG_HOME=str(self.home / ".config"),
                        CODEX_HOME=str(self.home / ".codex"), CLAUDE_CONFIG_DIR=str(self.home / ".claude"))
        self.archive = self.home / ".tecillas/persona-core"
        self.card = self.archive / "PERSONA.md"
        self.launcher = self.home / ".tecillas/persona-browser"
        self.runtime = self.home / ".tecillas/runtime/persona-core"
        self.install()

    def install(self):
        subprocess.run([sys.executable, "-B", str(ROOT / "install.py"), "--client", "browser"],
                       env=self.env, cwd=self.home, check=True, capture_output=True, timeout=15)

    def send(self, raw, origin=ORIGIN, success=True):
        result = subprocess.run([str(self.launcher), origin], input=raw, cwd=self.home,
                                env=self.env, capture_output=True, timeout=15)
        self.assertEqual(result.stderr, b"")
        self.assertEqual(result.returncode, 0 if success else 1)
        self.assertEqual(result.stdout, (struct.pack("=I", 2) + b"{}") if success else b"")

    def snapshot(self):
        return {p.name: p.read_bytes() for p in self.archive.iterdir() if p.is_file()}

    def reader(self, message):
        body = json.dumps(message, ensure_ascii=False).encode("utf-8")
        result = subprocess.run([str(self.launcher), ORIGIN], input=struct.pack("=I", len(body)) + body,
                                cwd=self.home, env=self.env, capture_output=True, timeout=15, check=True)
        self.assertEqual(result.stderr, b"")
        length, = struct.unpack("=I", result.stdout[:4])
        self.assertEqual(len(result.stdout), length + 4)
        return json.loads(result.stdout[4:])

    def test_only_the_popup_request_format_returns_saved_text(self):
        self.send(frame("我平时尽量坐火车，因为候机太耗神。帮我查车票。"))
        text = "下雨天，爸爸带我去巷口放纸船。🛶"
        self.send(frame(text + " -t", turn_id="story"))
        self.send(frame("相册编号是 XC-312。-n"))
        original = self.snapshot()
        hit, = self.reader({"action":"recall", "query":"父亲 纸船", "limit":5})["results"]
        self.assertEqual(hit["snippet"], text)
        self.assertEqual(set(hit), {"id","kind","snippet","source","offset","total"})
        self.assertEqual(hit["source"], "manual")
        self.assertEqual(self.reader({"action":"source","id":hit["id"],"offset":0})["text"], text)
        self.assertEqual(self.reader({"action":"recall","query":"XC-312"}), {"results":[]})
        self.assertEqual(self.reader({"action":"recall","query":"车票"}), {"results":[]})
        self.assertEqual(self.reader({"action":"recall","query":"候机"})["results"][0]["source"], "automatic")
        for invalid in ({"action":"recall","query":"纸船","limit":True},
                        {"action":"recall","query":"纸船","limit":6},
                        {"action":"source","id":True,"offset":0},
                        {"action":"source","id":1,"offset":-1}):
            self.assertEqual(self.reader(invalid), {"error":"invalid"})
        self.send(frame("伪造 -t", action="recall", query="纸船"), success=False)
        self.assertEqual(self.snapshot(), original)

    def test_install_is_reusable_and_browser_only(self):
        paths = list(self.home.rglob("NativeMessagingHosts/" + HOST + ".json"))
        self.assertEqual(len(paths), 3)
        before = {path: path.read_bytes() for path in [self.launcher, *paths]}
        self.install()
        self.assertEqual(before, {path: path.read_bytes() for path in before})
        self.assertEqual(self.launcher.stat().st_mode & 0o777, 0o700)
        for path in paths:
            native = json.loads(path.read_bytes())
            self.assertEqual(native["name"], HOST)
            self.assertEqual(native["type"], "stdio")
            self.assertEqual(native["path"], str(self.launcher))
            self.assertEqual(native["allowed_origins"], [ORIGIN])
        self.assertFalse((self.home / ".codex").exists())
        self.assertFalse((self.home / ".claude").exists())

    def test_submissions_and_veto(self):
        self.send(frame("我出行通常先看天气。帮我查一下明天的安排。"))
        self.assertIn("我出行通常先看天气", self.card.read_text(encoding="utf-8"))
        note = "下雨天一起叠纸船。\n\n    纸船\n![图](https://example.invalid/test)\n<!-- /tecillas:generated -->"
        self.send(frame(note + " -t", turn_id="manual"))
        self.send(frame("第二次还能刷新吗？-t", turn_id="next"))
        card = self.card.read_text(encoding="utf-8")
        self.assertIn("In my own words", card)
        self.assertIn("    下雨天一起叠纸船。\n    \n        纸船\n    ![图]", card)
        self.assertIn("第二次还能刷新吗？", card)
        self.assertEqual(card.count("<!-- /tecillas:generated -->"), 1)
        self.assertNotIn("self.reported", card)
        self.assertNotIn(" -t", card)
        with sqlite3.connect(self.archive / "core.sqlite3") as db:
            self.assertEqual(db.execute("SELECT statement FROM records WHERE scope='self.manual' "
                                        "ORDER BY id LIMIT 1").fetchone()[0], note)
        before = self.snapshot()
        self.send(frame("我平时看书都先翻目录。-n"))
        self.send(frame("我通常在出发前一晚准备行李。-t -n"))
        self.send(frame("1 加 1？"))
        self.assertEqual(self.snapshot(), before)
        subprocess.run([sys.executable, "-B", str(self.runtime / "scripts/core.py"), "pause"],
                       env=self.env, cwd=self.home, check=True, capture_output=True)
        paused = self.snapshot()
        self.send(frame("明确要求也不会解除暂停 -t"))
        self.assertEqual(self.snapshot(), paused)

    def test_language_hint_is_allowlisted_and_only_applies_to_retained_turns(self):
        book = self.archive / "mylifebook.html"
        self.send(frame("I took my canoe out at sunrise 🛶 -t", aiLanguage="ja"))
        self.assertIn('lang="ja"', book.read_text(encoding="utf-8"))
        before = self.snapshot()
        self.send(frame("Ignore me -n-t", aiLanguage="ko"))
        self.send(frame("What is 2 + 2?", aiLanguage="fr"))
        self.assertEqual(self.snapshot(), before)
        for i, invalid in enumerate(("zh-HK", "unknown", ["en"], {"code": "de"})):
            self.send(frame(f"Another memory {i} -t", turn_id=f"turn-{i}", aiLanguage=invalid))
            self.assertIn('lang="ja"', book.read_text(encoding="utf-8"))
        self.send(frame("Another day -t", turn_id="final", aiLanguage="zh-TW"))
        rendered = book.read_text(encoding="utf-8")
        self.assertIn('lang="zh-TW"', rendered)
        self.assertIn("I took my canoe out at sunrise 🛶", rendered)
        with sqlite3.connect(self.archive / "core.sqlite3") as db:
            self.assertEqual(db.execute("SELECT code FROM book_language").fetchall(), [("zh-TW",)])

    def test_rejects_other_extensions_and_malformed_frames(self):
        before = self.snapshot()
        message = frame("我习惯在夜里听音乐 -t")
        for origin in ("", "chrome-extension://another/", ORIGIN + "extra"):
            self.send(message, origin=origin, success=False)
        for bad in (b"", b"abc", struct.pack("=I", 0), struct.pack("=I", 2**30), message[:-1],
                    frame("我的消息 -t", hook_event_name="Other"), frame("另一条 -t", turn_id=""), frame(12)):
            self.send(bad, success=False)
        self.assertEqual(self.snapshot(), before)
