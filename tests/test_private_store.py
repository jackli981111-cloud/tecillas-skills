"""Validate the privacy boundary with synthetic records in disposable directories."""

import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import core


class PrivateStoreTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.base = Path(scratch.name)
        self.root = self.base / "private"
        self.database = self.root / "core.sqlite3"
        self.card = self.root / "PERSONA.md"

    def run_core(self, *args, signal=None, legacy_event=None):
        data = io.BytesIO(json.dumps(signal).encode()) if signal else None
        return core.run(["--home", str(self.root), *args], data, legacy_event=legacy_event)

    def signal(self):
        unique = "9" * 24
        text = "I usually choose a quiet route for the scenic view."
        return {"scope": "self.reported", "key": "quote-" + unique, "event": "prompt:" + unique,
                "kind": "preference", "statement": text, "evidence": text, "basis": "explicit"}

    def test_automatic_capture_keeps_no_event_timeline(self):
        self.run_core("init")
        report = self.signal()
        self.run_core("capture", signal=report)
        self.run_core("capture", signal={**report, "event": "older-host-second-conversation"})
        with sqlite3.connect(self.database) as db:
            rows = db.execute("SELECT event,quote,captured_at FROM evidence").fetchall()
            self.assertEqual(rows, [(report["event"], "", None)])
        entry = self.run_core("explain", "--scope", report["scope"], "--key", report["key"])["records"][0]
        self.assertEqual(entry["evidence"][0]["quote"], report["statement"])
        self.run_core("forget", "--scope", report["scope"], "--key", report["key"])
        self.assertNotIn(report["statement"], self.card.read_text())
        self.assertNotIn(report["statement"].encode(), self.database.read_bytes())
        self.assertEqual(self.run_core("capture", signal=report)["status"], "forgotten")

    def test_cannot_replay_pre_upgrade_erasure(self):
        self.run_core("init")
        report = self.signal()
        old_event = "prior-session-derived-event-hash"
        with sqlite3.connect(self.database) as db:
            db.execute("CREATE TABLE forgotten_events (digest TEXT PRIMARY KEY)")
            db.execute("INSERT INTO forgotten_events VALUES(?)",
                       (core.event_digest(report["scope"], report["key"], old_event),))
        self.assertEqual(self.run_core("capture", signal=report, legacy_event=old_event)["status"], "forgotten")
        self.assertNotIn(report["statement"], self.card.read_text())

    def test_forget_scrubs_old_wal_and_abandoned_publication_files(self):
        self.run_core("init")
        report = self.signal()
        db = sqlite3.connect(self.database)
        self.addCleanup(db.close)
        self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone()[0], "wal")
        db.execute("BEGIN")
        db.execute("SELECT COUNT(*) FROM records").fetchone()
        self.run_core("capture", signal=report)
        wal = self.database.with_name("core.sqlite3-wal")
        self.assertIn(report["statement"].encode(), wal.read_bytes())
        db.commit()
        stale = self.root / ".persona-card-12345678"
        stale.write_bytes(self.card.read_bytes())
        partial = self.root / ".persona-card-abcdabcd"
        partial.write_bytes(stale.read_bytes().partition(b"<!-- /tecillas:generated -->")[0])
        unrelated = self.root / ".persona-card-yyyyyyyy"
        unrelated.write_text("owner note", encoding="utf-8")
        self.run_core("forget", "--scope", report["scope"], "--key", report["key"])
        self.assertFalse(stale.exists())
        self.assertFalse(partial.exists())
        self.assertEqual(unrelated.read_text(), "owner note")
        self.assertEqual(wal.stat().st_size, 0)
        self.assertNotIn(report["statement"].encode(), self.database.read_bytes())

    def test_encryption_guard_checks_capture_but_allows_owner_erasure(self):
        self.run_core("init")
        report = self.signal()
        self.run_core("capture", signal=report)
        with patch("profile_location.requires_filevault", return_value=True), patch(
                "local_volume.require_filevault", side_effect=ValueError("unverified encryption")):
            with self.assertRaisesRegex(ValueError, "unverified encryption"):
                self.run_core("capture", signal=report)
            self.assertTrue(self.run_core("status")["initialized"])
            self.run_core("pause")
            self.run_core("forget", "--scope", report["scope"], "--key", report["key"])
            self.assertNotIn(report["statement"], self.card.read_text())

    @unittest.skipUnless(os.name == "posix", "requires POSIX permissions and links")
    def test_private_creation_and_permission_repair_without_cli_umask(self):
        before = os.umask(0o022)
        try:
            self.run_core("init")
        finally:
            os.umask(before)
        self.assertEqual(self.database.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.card.stat().st_mode & 0o777, 0o600)
        for file in (self.database, self.card):
            file.chmod(0o644)
        self.run_core("card")
        for file in (self.database, self.card):
            self.assertEqual(file.stat().st_mode & 0o777, 0o600)
        self.root.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "only to its owner"):
            self.run_core("capture", signal=self.signal())
        self.assertEqual(self.root.stat().st_mode & 0o777, 0o755)

    @unittest.skipUnless(os.name == "posix", "requires POSIX links")
    def test_reject_external_directory_database_card_and_journal_links(self):
        external = self.base / "other"
        external.mkdir(mode=0o700)
        self.root.symlink_to(external)
        with self.assertRaisesRegex(ValueError, "local disk"):
            self.run_core("init")
        self.assertEqual(list(external.iterdir()), [])
        self.root.unlink()
        self.run_core("init")
        for target in (self.database, self.card):
            outside = external / target.name
            os.link(target, outside)
            with self.assertRaisesRegex(ValueError, "regular"):
                self.run_core("card")
            outside.unlink()
        journal = self.root / "core.sqlite3-journal"
        journal.symlink_to(external / "unused")
        with self.assertRaisesRegex(ValueError, "regular"):
            self.run_core("status")
        self.assertEqual(list(external.iterdir()), [])

    def test_cloud_directory_is_refused_before_writes(self):
        self.root = self.base / "OneDrive - Example" / "cards"
        with self.assertRaisesRegex(ValueError, "sync folders"):
            self.run_core("init")
        self.assertFalse(self.root.exists())
