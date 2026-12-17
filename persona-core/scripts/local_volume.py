"""Check the local storage destination without reading any archive contents."""

import ctypes
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys


_LOCAL_FS = {"apfs", "hfs", "ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs",
             "jfs", "bcachefs", "exfat", "vfat", "msdos", "ntfs", "ntfs3", "ufs"}
_SYNC_DIRS = {"cloudstorage", "mobile documents", "icloud drive", "icloudrive",
              "iclouddrive", "dropbox", "onedrive", "google drive", "googledrive",
              "my drive", "box sync", "box drive", "nextcloud", "owncloud",
              "syncthing", "pcloud drive", "proton drive"}
_LOCAL_ERROR = "The archive must be on a verifiable local disk outside sync folders."
_FILEVAULT_ERROR = ("FileVault protection could not be confirmed. Use macOS with FileVault "
                    "fully enabled and a profile on the startup Data volume.")


def _existing_parent(path):
    path = Path(path).expanduser()
    if not path.is_absolute() or ".." in path.parts or str(path).startswith(("//", "\\\\")):
        raise ValueError(_LOCAL_ERROR)
    # These two macOS aliases are installed by the OS on its read-only root volume.
    # Permit only their canonical destinations, never an arbitrary linked parent.
    if sys.platform == "darwin" and len(path.parts) > 1 and path.parts[1] in ("var", "tmp"):
        alias = Path("/") / path.parts[1]
        canonical = Path("/private") / alias.name
        if alias.is_symlink() and os.readlink(alias) in (str(canonical), "private/" + alias.name):
            path = canonical.joinpath(*path.parts[2:])
    home = Path.home()
    if sys.platform in ("darwin", "win32"):
        full = tuple(part.casefold() for part in path.parts)
        owner = tuple(part.casefold() for part in home.parts)
        data_alias = ("/", "system", "volumes", "data")
        if sys.platform == "darwin" and full[:4] == data_alias:
            full = ("/",) + full[4:]
        if sys.platform == "darwin" and owner[:4] == data_alias:
            owner = ("/",) + owner[4:]
        if full[:len(owner)] == owner and full[len(owner):len(owner) + 1] in (("desktop",), ("documents",)):
            raise ValueError(_LOCAL_ERROR)
    existing = Path(path.anchor)
    for part in path.parts[1:]:
        name = part.casefold()
        if name in _SYNC_DIRS or name.startswith(("onedrive -", "dropbox (", "googledrive-")):
            raise ValueError(_LOCAL_ERROR)
    for candidate in [*reversed(path.parents), path]:
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            break
        if (not stat.S_ISDIR(info.st_mode)
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(_LOCAL_ERROR)
        existing = candidate
    return existing


class _DarwinAttributes(ctypes.Structure):
    _fields_ = [("count", ctypes.c_uint16), ("reserved", ctypes.c_uint16),
                ("common", ctypes.c_uint32), ("volume", ctypes.c_uint32),
                ("directory", ctypes.c_uint32), ("file", ctypes.c_uint32),
                ("fork", ctypes.c_uint32)]


def _darwin_is_local(path):
    # SDK sys/attr.h: ATTR_VOL_INFO | ATTR_VOL_MOUNTFLAGS | ATTR_VOL_FSTYPENAME.
    request = _DarwinAttributes(5, 0, 0, 0x80104000, 0, 0, 0)
    reply = ctypes.create_string_buffer(256)
    get_attributes = ctypes.CDLL(None).getattrlist
    get_attributes.argtypes = [ctypes.c_char_p, ctypes.POINTER(_DarwinAttributes),
                               ctypes.c_void_p, ctypes.c_size_t, ctypes.c_ulong]
    if get_attributes(os.fsencode(path), ctypes.byref(request), reply, ctypes.sizeof(reply), 0):
        return False
    # attrreference_t's offset is relative to that field, after length + flags.
    size, flags, offset, length = struct.unpack_from("=IIiI", reply.raw)
    start = 8 + offset
    if not 16 <= start < start + length <= size <= ctypes.sizeof(reply):
        return False
    fs_type = reply.raw[start:start + length].rstrip(b"\x00").decode("ascii")
    return bool(flags & 0x1000) and fs_type in _LOCAL_FS  # MNT_LOCAL from sys/mount.h


def _linux_is_local(path):
    # MAJ:MIN selects the actual mounted device. A bind mount retains its type.
    device = path.stat().st_dev
    major_minor = f"{os.major(device)}:{os.minor(device)}"
    matches = set()
    with open("/proc/self/mountinfo", encoding="utf-8", errors="surrogateescape") as mounts:
        for line in mounts:
            left, _, right = line.partition(" - ")
            fields = left.split()
            if len(fields) < 5 or fields[2] != major_minor or not right.strip():
                continue
            point = Path(re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), fields[4]))
            if point == path or point in path.parents:
                matches.add(right.split()[0])
    return bool(matches) and matches <= _LOCAL_FS


def _windows_is_local(path):
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    root = ctypes.create_unicode_buffer(32768)
    if not kernel.GetVolumePathNameW(str(path), root, len(root)):
        return False
    # DRIVE_FIXED. Refuse mapped drives, UNC, removable media and unknown types.
    return kernel.GetDriveTypeW(root.value) == 3


def require_local_volume(path):
    """Fail closed on an unknown filesystem or a recognized sync folder."""
    probes = {"darwin": _darwin_is_local, "linux": _linux_is_local, "win32": _windows_is_local}
    try:
        existing = _existing_parent(path)
        probe = probes.get(sys.platform)
        if probe is not None and probe(existing):
            return existing
    except (AttributeError, OSError, UnicodeError, struct.error) as error:
        raise ValueError(_LOCAL_ERROR) from error
    raise ValueError(_LOCAL_ERROR)


def _filevault_on(existing):
    data_volume = Path("/System/Volumes/Data")
    if sys.platform != "darwin" or existing.stat().st_dev != data_volume.stat().st_dev:
        return False
    check = subprocess.run(["/usr/bin/fdesetup", "status"], capture_output=True,
                           stdin=subprocess.DEVNULL, timeout=3,
                           env={"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C"})
    # Apart from the stable On state, fdesetup can report conversion in progress.
    return check.returncode == 0 and check.stdout.strip() == b"FileVault is On."


def require_private_volume(path, require_filevault=False):
    existing = require_local_volume(path)
    if require_filevault:
        try:
            protected = _filevault_on(existing)
        except (OSError, subprocess.SubprocessError) as error:
            raise ValueError(_FILEVAULT_ERROR) from error
        if not protected:
            raise ValueError(_FILEVAULT_ERROR)


def require_filevault(path):
    require_private_volume(path, require_filevault=True)
