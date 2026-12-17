"""Exercise the reading-copy publisher in isolated synthetic archives."""

from hashlib import sha256
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import book_store


class BookStoreTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.home = Path(scratch.name).resolve()
        override = patch.dict(os.environ, HOME=str(self.home), USERPROFILE=str(self.home),
                              CODEX_HOME=str(self.home / ".codex"), CLAUDE_CONFIG_DIR=str(self.home / ".claude"))
        override.start()
        self.addCleanup(override.stop)
        self.root = self.home / "private"
        self.root.mkdir(mode=0o700)
        self.path = self.root / "mylifebook.html"
        self.body = "<!doctype html>\r\n<html><body>旧约定：白鹭岛 🌲</body></html>\n"
        self.new = "<!doctype html><html><body>新的一页</body></html>"

    def test_utf8_checksum_and_no_write_on_identical_content(self):
        with self.assertRaises(ValueError):
            book_store.checked_book(self.root)
        self.assertEqual(book_store.write_book(self.root, self.body), str(self.path))
        self.assertEqual(book_store.checked_book(self.root), self.path)
        data = self.body.encode("utf-8")
        marker = f"\n<!-- tecillas:mylifebook v1 sha256={sha256(data).hexdigest()} -->\n"
        self.assertEqual(self.path.read_bytes(), data + marker.encode("ascii"))
        before = self.path.stat()
        with patch.object(book_store.tempfile, "NamedTemporaryFile", side_effect=AssertionError):
            self.assertEqual(book_store.write_book(str(self.root), self.body), str(self.path))
        self.assertTrue(os.path.samestat(self.path.stat(), before))
        self.assertEqual(self.path.stat().st_mtime_ns, before.st_mtime_ns)

    def test_preserves_unknown_files_edits_and_changed_checksum(self):
        book_store.write_book(self.root, self.body)
        original = self.path.read_bytes()
        for edited in (b"<html>unrelated</html>", b"\xff", original.replace(b"body", b"main"),
                       original + b"extra", original[:-5], original.replace(b"sha256=", b"sha256=f")):
            with self.subTest(size=len(edited)):
                self.path.write_bytes(edited)
                with self.assertRaisesRegex(ValueError, "mylifebook.html"):
                    book_store.checked_book(self.root)
                with self.assertRaisesRegex(ValueError, "mylifebook.html"):
                    book_store.write_book(self.root, self.body)
                self.assertEqual(self.path.read_bytes(), edited)
                self.assertEqual(list(self.root.iterdir()), [self.path])

    @unittest.skipUnless(os.name == "posix", "requires POSIX permissions")
    def test_read_only_check_does_not_silently_change_permissions(self):
        old_mask = os.umask(0)
        try:
            book_store.write_book(self.root, self.body)
        finally:
            os.umask(old_mask)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.path.chmod(0o644)
        with self.assertRaises(ValueError):
            book_store.checked_book(self.root)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o644)
        book_store.write_book(self.root, self.body)
        self.assertEqual(stat.S_IMODE(self.path.stat().st_mode), 0o600)
        self.root.chmod(0o755)
        with self.assertRaises(ValueError):
            book_store.write_book(self.root, self.new)

    @unittest.skipUnless(os.name == "posix", "requires POSIX links")
    def test_refuses_directory_and_file_links_including_broken_links(self):
        outside = self.home / "outside"
        self.path.symlink_to(outside)
        with self.assertRaises(ValueError):
            book_store.write_book(self.root, self.body)
        self.assertFalse(outside.exists())
        outside.write_bytes(b"owner's file")
        with self.assertRaises(ValueError):
            book_store.write_book(self.root, self.body)
        self.assertEqual(outside.read_bytes(), b"owner's file")
        self.path.unlink()
        book_store.write_book(self.root, self.body)
        os.link(self.path, self.home / "linked")
        with self.assertRaises(ValueError):
            book_store.checked_book(self.root)
        with self.assertRaises(ValueError):
            book_store.write_book(self.root, self.new)
        (self.home / "linked").unlink()
        alias = self.home / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ValueError):
            book_store.write_book(alias, self.new)

    def test_new_file_and_edits_during_publication_are_preserved(self):
        link = os.link

        def create_competing_file(*args, **kwargs):
            self.path.write_bytes(b"owner's new file")
            return link(*args, **kwargs)

        with patch.object(book_store.os, "link", side_effect=create_competing_file), self.assertRaises(ValueError):
            book_store.write_book(self.root, self.body)
        self.assertEqual(self.path.read_bytes(), b"owner's new file")
        self.path.unlink()
        book_store.write_book(self.root, self.body)
        with patch.object(book_store.os, "fsync", side_effect=lambda _: self.path.write_bytes(b"new edits")):
            with self.assertRaises(ValueError):
                book_store.write_book(self.root, self.new)
        self.assertEqual(self.path.read_bytes(), b"new edits")
        self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_failed_staging_or_replacement_does_not_publish_or_leave_a_copy(self):
        book_store.write_book(self.root, self.body)
        old = self.path.read_bytes()
        for operation in ("fsync", "replace"):
            with self.subTest(operation=operation), patch.object(book_store.os, operation, side_effect=OSError):
                with self.assertRaises(OSError):
                    book_store.write_book(self.root, self.new)
            self.assertEqual(self.path.read_bytes(), old)
            self.assertEqual(list(self.root.iterdir()), [self.path])

    def test_republishing_after_removal_cleans_recognizable_stale_copies_only(self):
        book_store.write_book(self.root, self.body)
        raw = self.path.read_bytes()
        stale = self.root / ".mylifebook-abcd1234"
        stale.write_bytes(raw)
        # A previous writer synchronized the trailer but was killed mid-body.
        partial = self.root / ".mylifebook-2345abcd"
        end = len(self.body.encode("utf-8"))
        cut = raw.index(b"</body>")
        partial.write_bytes(raw[:cut] + bytes(end - cut) + raw[end:])
        linked = self.root / ".mylifebook-5678abcd"
        os.link(self.path, linked)
        owner = self.root / ".mylifebook-zzzzzzzz"
        owner.write_bytes(b"unrelated")
        card = self.root / "PERSONA.md"
        card.write_bytes(b"markdown")
        book_store.write_book(self.root, self.new)
        self.assertEqual(set(self.root.iterdir()), {self.path, owner, card})
        self.assertEqual(owner.read_bytes(), b"unrelated")
        self.assertEqual(card.read_bytes(), b"markdown")
        self.assertEqual(book_store.checked_book(self.root), self.path)
        for file in self.root.iterdir():
            self.assertNotIn("白鹭岛".encode("utf-8"), file.read_bytes())


if __name__ == "__main__":
    unittest.main()
