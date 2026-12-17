"""Exercise profile privacy at the same local RPC boundary used by Studio."""
import base64
from io import BytesIO
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile
import zlib

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import core
import profile_location
import studio


def call(op, **kwargs):
    return studio.run(dict(op=op, **kwargs))


def fixture():
    return dict(nickname="夏日小熊", city="海蓝城", bio="一起骑车", contact="@social_only",
                name="林秋", email="job@example.org", summary="制作 <script> 示例",
                skills=[dict(name="排版", level="熟练", years="7", proof="每周完成12张海报"),
                        dict(name="配音")],
                experience=[dict(title="主编", org="测试周刊", detail="用新模板自动排版")],
                education=[dict(org="合成大学")], projects=[dict(title="私人项目")])


class PersonalTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name).resolve()
        env = patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home),
                         CODEX_HOME=str(home / ".codex"), CLAUDE_CONFIG_DIR=str(home / ".claude"))
        env.start()
        self.addCleanup(env.stop)
        self.root = home / "synthetic-archive"
        core.run(["--home", str(self.root), "init"])
        profile_location.bind_home(SCRIPTS.parent, self.root)
        self.assertEqual(profile_location.installed_home(), self.root)
        self.empty = call("profileRead")
        self.assertEqual(self.empty["revision"], "")
        self.saved = call("profilePut", revision="", profile=fixture())
        self.rev = self.saved["revision"]
        self.social = dict(revision=self.rev, mode="social", fields=["nickname", "bio"], groups={"skills": [0]})
        self.resume = dict(revision=self.rev, mode="resume", fields=["name", "summary"],
                           groups={"skills": [0], "experience": [0]})

    def test_profile_does_not_enter_stories_books_or_review_queue(self):
        self.assertEqual(call("profileRead"), self.saved)
        self.assertEqual(call("state")["items"], [])
        self.assertEqual(call("review")["candidates"], [])
        rid = call("save", text="我在院子里种了一棵松树。")["id"]
        cfg = dict(ids=[rid], title="我的故事")
        page = call("export", stamp=call("scan", **cfg)["stamp"], **cfg)["html"]
        self.assertIn("松树", page)
        for body in (page, str(call("state")), str(call("card")),
                     (self.root / "PERSONA.md").read_text(), (self.root / "mylifebook.html").read_text()):
            for secret in ("夏日小熊", "job@example.org", "每周完成12张海报", "测试周刊"):
                self.assertNotIn(secret, body)

    def test_revisions_reject_stale_edits_preview_export_and_deletion(self):
        audit = call("profileScan", **self.resume)
        updated = call("profilePut", revision=self.rev, profile=dict(fixture(), name="新名字"))
        self.assertNotEqual(updated["revision"], self.rev)
        for op, args in (("profilePut", {"revision": self.rev, "profile": {}}),
                         ("profileScan", self.resume),
                         ("profileExport", dict(self.resume, format="copy", confirmed=True, stamp=audit["stamp"])),
                         ("profileClear", dict(revision=self.rev, confirmed=True))):
            with self.subTest(op=op), self.assertRaises(ValueError):
                call(op, **args)
        self.assertEqual(call("profileRead"), updated)

    def test_pause_blocks_edits_and_still_allows_confirmed_clear(self):
        call("save", text="我在树下乘凉。")
        call("pause")
        with self.assertRaisesRegex(ValueError, "paused"):
            call("profilePut", revision=self.rev, profile={})
        with self.assertRaises(ValueError):
            call("profileClear", revision=self.rev)
        self.assertEqual(call("profileRead"), self.saved)
        self.assertEqual(call("profileClear", revision=self.rev, confirmed=True), self.empty)
        self.assertEqual(call("profileRead"), self.empty)
        state = call("state")
        self.assertFalse(state["enabled"])
        self.assertEqual(state["items"][0]["text"], "我在树下乘凉。")

    def test_bad_fields_and_malformed_rows_are_atomic(self):
        for bad in ({"unknown": "bad"}, {"photo": "https://example.org/avatar.jpg"},
                    {"photo": "data:image/jpeg;base64,?"}, {"bio": "a\x00b"},
                    {"name": "a" * 81}, {"experience": [{"detail": "untitled"}]},
                    {"skills": [{"name": "Ｐython"}, {"name": " python "}]},
                    {"skills": [{"name": "test", "secret": "bad"}]}, {"skills": [{}]}):
            with self.subTest(fields=bad), self.assertRaises(ValueError):
                call("profilePut", revision=self.rev, profile=bad)
        self.assertEqual(call("profileRead"), self.saved)

    def test_only_scope_specific_fields_and_unique_real_indices_are_allowed(self):
        for change in ({"fields": ["nickname", "name"]}, {"fields": ["nickname", "email"]},
                       {"fields": ["nickname", "nickname"]}, {"groups": {"projects": [0]}},
                       {"skillFields": ["proof"]}, {"fields": ["bio"]}, {"theme": "x"},
                       *({"groups": {"skills": indices}} for indices in ([True], [-1], [2], [1, 1], ["0"]))):
            with self.subTest(change=change), self.assertRaises(ValueError):
                call("profileScan", **dict(self.social, **change))
        for field in ("nickname", "contact", "photo", "looking", "interests"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                call("profileScan", **dict(self.resume, fields=["name", field]))

    def test_social_shows_only_selected_skill_names(self):
        audit = call("profileScan", **self.social)
        self.assertEqual(audit["preview"]["skills"], [{"name": "排版"}])
        text = call("profileExport", **self.social, confirmed=True, stamp=audit["stamp"], format="copy")["data"]
        self.assertEqual(text, audit["plain"])
        self.assertIn("夏日小熊", text)
        for secret in ("海蓝城", "@social_only", "林秋", "job@example.org", "配音", "熟练", "海报", "测试周刊"):
            self.assertNotIn(secret, str(audit))

    def test_resume_content_matches_preview_across_formats(self):
        audit = call("profileScan", **self.resume)
        def export(fmt):
            return call("profileExport", **self.resume, confirmed=True, stamp=audit["stamp"], format=fmt)["data"]
        self.assertEqual(export("copy"), audit["plain"])
        self.assertEqual(export("pdf"), {"lang": "en", "lines": audit["lines"]})
        page = export("html")
        self.assertIn("&lt;script&gt;", page)
        self.assertNotIn("<script>", page)
        with ZipFile(BytesIO(base64.b64decode(export("docx")))) as package:
            word = "".join(package.read(k).decode() for k in package.namelist())
        for body in (str(audit), audit["plain"], page, word):
            for public in ("林秋", "排版", "测试周刊"):
                self.assertIn(public, body)
            for secret in ("夏日小熊", "job@example.org", "海蓝城", "熟练", "海报", "配音", "私人项目", "合成大学"):
                self.assertNotIn(secret, body)
        fuller = dict(self.resume, lang="en", fields=["name", "email"], skillFields=["years", "proof"])
        optional = call("profileScan", **fuller)
        self.assertTrue(optional["warnings"])
        self.assertIn("7 years", optional["plain"])
        self.assertIn("每周完成12张海报", optional["plain"])
        self.assertNotIn("熟练", optional["plain"])

    def test_export_confirmation_is_bound_to_content_and_style(self):
        for req, changes in ((self.resume, [{"skillFields": ["proof"]}, {"fields": ["name", "email"]},
                                            {"groups": {"skills": [1]}}, {"format": "png"}]),
                             (self.social, [{"theme": "ink"}, {"fields": ["nickname", "contact"]},
                                            {"format": "docx"}])):
            args = dict(req, confirmed=True, format="copy", stamp=call("profileScan", **req)["stamp"])
            for delta in changes + [{"confirmed": 1}, {"stamp": ""}, {"lang": "es"}]:
                with self.subTest(delta=delta), self.assertRaises(ValueError):
                    call("profileExport", **dict(args, **delta))

    def test_png_drops_private_comments_and_rejects_malformed_chunks(self):
        def chunk(kind, body):
            return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
        start = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1080, 1, 8, 2, 0, 0, 0))
        end = chunk(b"IDAT", zlib.compress(bytes(1080*3+1))) + chunk(b"IEND", b"")
        args = dict(self.social, format="png", confirmed=True, stamp=call("profileScan", **self.social)["stamp"])
        def export(blob):
            return base64.b64decode(call("profileExport", **args, image=base64.b64encode(blob).decode())["data"])
        self.assertEqual(export(start + chunk(b"tEXt", b"Comment\x00private") + end), start + end)
        stored = zlib.compress(bytes(1080*3+1), 0)
        raw = start + chunk(b"IDAT", stored[:60]) + chunk(b"IDAT", stored[60:]) + chunk(b"IEND", b"")
        self.assertEqual(export(raw), start + end)
        for bad_stream in (stored[:-1], stored + stored, zlib.compress(bytes(1080*4))):
            with self.assertRaises(ValueError):
                export(start + chunk(b"IDAT", bad_stream) + chunk(b"IEND", b""))
        for bad in (b"not png", start + end[:-1], start + end + b"tail", start + end[:-1] + b"x"):
            with self.assertRaises(ValueError):
                export(bad)

    def test_suggestions_are_read_only_and_refresh_after_deletion(self):
        rid = call("save", text="我用 Python 写了一个排班工具。")["id"]
        call("save", text="我会用 Excel。", hidden=True)
        interest = call("save", text="我喜欢徒步。")["id"]
        self.assertCountEqual(call("profileSuggest")["ideas"], [
            dict(kind="skill", name="Python", source=rid), dict(kind="interest", name="徒步", source=interest)])
        call("delete", id=rid)
        self.assertEqual(call("profileSuggest")["ideas"], [dict(kind="interest", name="徒步", source=interest)])
        self.assertEqual(call("profileRead"), self.saved)
