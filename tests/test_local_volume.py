"""Exercise real local-volume detection and fixture-only FileVault status reports."""

import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import local_volume as volume


class VolumeTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.parent = Path(scratch.name).resolve()
        self.profile = self.parent / "new" / "archive"

    @unittest.skipUnless(sys.platform == "darwin", "uses native Darwin volume attributes")
    def test_host_can_identify_local_temporary_volume_without_creating_anything(self):
        self.assertEqual(volume.require_local_volume(self.profile), self.parent)
        self.assertFalse(self.profile.parent.exists())

    def test_sync_locations_traversal_and_non_absolute_paths_refused(self):
        for path in ("local", "//fileserver/team", self.parent / "x" / ".." / "safe",
                     self.parent / "Library" / "cLoUdStORaGE" / "Box" / "data",
                     self.parent / "OneDrive - Company" / "offline",
                     self.parent / "Dropbox (Personal)" / "card"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                volume.require_local_volume(path)

    @unittest.skipUnless(sys.platform in ("darwin", "win32"), "native synced common folders")
    def test_home_desktop_and_documents_are_not_private_locations(self):
        with patch.object(Path, "home", return_value=self.parent):
            for name in ("Desktop", "Documents", "doCUments"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    volume.require_local_volume(self.parent / name / "archive")

    def test_refuses_symlink_and_dangling_link_in_parent(self):
        for name in ("exists", "missing"):
            self.profile.parent.mkdir(exist_ok=True)
            alias = self.parent / ("redirect-" + name)
            alias.symlink_to(self.profile.parent if name == "exists" else self.parent / "absent",
                             target_is_directory=True)
            with self.subTest(name=name), self.assertRaises(ValueError):
                volume.require_local_volume(alias / "subdir")

    @unittest.skipUnless(hasattr(os, "major"), "requires POSIX device numbers")
    def test_linux_requires_a_matching_trusted_device_and_filesystem(self):
        device = self.parent.stat().st_dev
        dev = f"{os.major(device)}:{os.minor(device)}"
        for disk, fs_type, ok in ((dev, "ext4", True), (dev, "nfs4", False),
                                  (dev, "overlay", False), ("15:9", "ext4", False)):
            mounts = f"20 1 {disk} / / rw - {fs_type} /dev/unit rw\n"
            with self.subTest(disk=disk, fs_type=fs_type), patch("builtins.open", return_value=io.StringIO(mounts)):
                self.assertEqual(volume._linux_is_local(self.parent), ok)

    def test_unknown_filesystems_rejected(self):
        with patch.object(sys, "platform", "other-os"), self.assertRaises(ValueError):
            volume.require_local_volume(self.profile)
        with patch.object(sys, "platform", "darwin"), patch.object(volume, "_darwin_is_local", return_value=False):
            with self.assertRaises(ValueError):
                volume.require_private_volume(self.profile)

    def test_strict_mode_checks_every_time_and_fails_if_status_is_unavailable(self):
        outcomes = [True, False, subprocess.TimeoutExpired([], 3), PermissionError()]
        with patch.object(volume, "require_local_volume", return_value=self.parent), \
             patch.object(volume, "_filevault_on", side_effect=outcomes) as verify:
            volume.require_private_volume(self.profile)
            verify.assert_not_called()
            volume.require_private_volume(self.profile, require_filevault=True)
            for _ in outcomes[1:]:
                with self.assertRaisesRegex(ValueError, "FileVault"):
                    volume.require_filevault(self.profile)
            self.assertEqual(verify.call_count, len(outcomes))

    @unittest.skipUnless(sys.platform == "darwin", "FileVault requires macOS")
    def test_converting_unknown_and_command_errors_never_count_as_encrypted(self):
        cases = [(0, b"FileVault is On.\n", True), (0, b"FileVault is Off.\n", False),
                 (0, b"FileVault is On.\nEncryption in progress: 4%", False),
                 (1, b"FileVault is On.\n", False), (0, b"", False)]
        with patch.object(Path, "stat") as st:
            st.return_value.st_dev = 2
            for code, output, ok in cases:
                response = subprocess.CompletedProcess([], code, output, b"")
                with self.subTest(output=output, code=code), patch.object(subprocess, "run", return_value=response):
                    self.assertEqual(volume._filevault_on(self.parent), ok)

    def test_filevault_cannot_attest_a_different_disk(self):
        from types import SimpleNamespace
        with patch.object(sys, "platform", "darwin"), \
             patch.object(Path, "stat", side_effect=[SimpleNamespace(st_dev=1), SimpleNamespace(st_dev=2)]), \
             patch.object(subprocess, "run") as run:
            self.assertFalse(volume._filevault_on(self.parent))
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
