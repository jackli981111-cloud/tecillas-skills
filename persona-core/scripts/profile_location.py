"""Private enrollment and sticky per-archive disk-protection policy."""

import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile


def private_dir(directory, *, create=False):
    if directory.is_symlink():
        raise ValueError("Private settings directories must not be symlinks.")
    if create:
        directory.mkdir(mode=0o700, exist_ok=True)
    if directory.exists():
        info = directory.stat()
        if not stat.S_ISDIR(info.st_mode) or (hasattr(os, "getuid") and info.st_uid != os.getuid()):
            raise ValueError("Private settings must belong to the current account.")
        if os.name == "posix" and info.st_mode & 0o077:
            if not create:
                raise ValueError("Private settings permissions are too broad.")
            directory.chmod(0o700)


def _setting(group, identity, create=False):
    base = Path.home() / ".tecillas"
    from local_volume import require_local_volume
    require_local_volume(base)
    directory = base / group
    private_dir(base, create=create)
    private_dir(directory, create=create)
    key = hashlib.sha256(os.fsencode(os.path.normcase(str(identity)))).hexdigest()
    path = directory / (key + ".json")
    if path.is_symlink():
        raise ValueError("A private setting must not be a symlink.")
    if path.exists():
        info = path.stat()
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1
                or (hasattr(os, "getuid") and info.st_uid != os.getuid())
                or (os.name == "posix" and info.st_mode & 0o077)):
            raise ValueError("Private settings must be owner-only regular files.")
    return path


def _marker(skill_root, create=False):
    location = Path(skill_root) if skill_root is not None else Path(__file__).resolve().parents[1]
    return _setting("skill-installs", location.resolve(), create)


def requires_filevault(profile):
    return _setting("filevault-required", Path(profile).resolve()).exists()


def require_encrypted_archive(profile):
    path = _setting("filevault-required", Path(profile).resolve(), create=True)
    if path.exists() and path.stat().st_size:
        return
    # 0.4.0 wrote an empty marker by default, even if installation failed.
    # Publish explicit choices atomically so they cannot look like that legacy default.
    _write_setting(path, {"explicit": True})


def clear_legacy_filevault_policy(profile):
    path = _setting("filevault-required", Path(profile).resolve())
    if path.exists() and path.stat().st_size == 0:
        path.unlink()


def installed_home(skill_root=None):
    marker = _marker(skill_root)
    if not marker.exists():
        return None
    data = json.loads(marker.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("home"), str):
        raise ValueError("Invalid personal installation settings.")
    path = Path(data["home"])
    if not path.is_absolute():
        raise ValueError("The personal archive must be an absolute directory.")
    return path


def unbind_home(skill_root):
    _marker(skill_root).unlink(missing_ok=True)


def bind_home(skill_root, home):
    marker = _marker(skill_root, create=True)
    profile = Path(home)
    record = {"version": 1, "home": str(profile), "require_filevault": requires_filevault(profile)}
    if marker.exists() and json.loads(marker.read_text(encoding="utf-8")) == record:
        return
    _write_setting(marker, record)


def _write_setting(marker, record):
    staged = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=marker.parent, delete=False)
    tmp = Path(staged.name)
    try:
        with staged:
            json.dump(record, staged, ensure_ascii=False)
            staged.flush()
            os.fsync(staged.fileno())
        os.replace(tmp, marker)
    finally:
        tmp.unlink(missing_ok=True)
