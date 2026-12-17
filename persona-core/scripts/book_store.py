"""Publish one private reading copy under the caller's SQLite write lock."""

from hashlib import sha256
import os
from pathlib import Path
import re
import stat
import tempfile

from local_volume import require_local_volume


FILENAME = "mylifebook.html"
PREFIX = ".mylifebook-"
TRAILER = b"\n<!-- tecillas:mylifebook v1 sha256=%s -->\n"
TRAILER_SIZE = len(TRAILER % (b"0" * 64))
MARKER = re.compile(TRAILER % rb"([0-9a-f]{64})")
CONFLICT = ("mylifebook.html already exists or was edited. Resolve the file conflict "
            "and run card again. Your changes have not been overwritten.")


def _regular(info):
    return (stat.S_ISREG(info.st_mode)
            and not getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and (os.name != "posix" or info.st_uid == os.geteuid()))


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)


def _open_checked(path, info):
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    stream = os.fdopen(os.open(path, flags | getattr(os, "O_BINARY", 0)), "rb")
    if _stamp(os.fstat(stream.fileno())) != _stamp(info):
        stream.close()
        raise ValueError(CONFLICT)
    return stream


def _marker(stream, size):
    if size >= TRAILER_SIZE:
        stream.seek(size - TRAILER_SIZE)
        return MARKER.fullmatch(stream.read(TRAILER_SIZE))
    return None


def _matches(stream, size, checksum, *, allow_interrupted=False):
    # A valid-looking trailer can survive an edit. Verify the body itself
    # without loading a second complete copy into memory.
    stream.seek(0)
    digest = sha256()
    left = size - TRAILER_SIZE
    while left:
        block = stream.read(min(left, 1024 * 1024))
        if not block:
            return False
        # Writing the trailer first leaves zero-filled holes in an
        # interrupted staging file. Never accept those in a published book.
        if allow_interrupted and b"\0" in block:
            return True
        digest.update(block)
        left -= len(block)
    return digest.hexdigest().encode("ascii") == checksum


def _previous(path, *, repair=False):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None, None
    if not _regular(info) or info.st_nlink != 1:
        raise ValueError("mylifebook.html must be a regular file owned by this account, without links.")
    with _open_checked(path, info) as old:
        marker = _marker(old, info.st_size)
        if (not marker or not _matches(old, info.st_size, marker[1])
                or _stamp(path.lstat()) != _stamp(info)):
            raise ValueError(CONFLICT)
        # Only repair permissions on a verified generated copy.
        if os.name == "posix" and stat.S_IMODE(info.st_mode) != 0o600:
            if not repair:
                raise ValueError("The reading copy needs owner-only permissions. Run card again.")
            os.fchmod(old.fileno(), 0o600)
        return _stamp(os.fstat(old.fileno())), marker[1]


def _clear_abandoned(path):
    for tmp in path.parent.glob(PREFIX + "*"):
        if not re.fullmatch(r"\.mylifebook-[a-z0-9_]{8}", tmp.name):
            continue
        info = tmp.lstat()
        if not _regular(info):
            continue
        if info.st_nlink != 1:
            # A crash between the first link and unlink leaves two names
            # for the published file. Other hard links are never ours.
            if info.st_nlink != 2:
                continue
            try:
                if not os.path.samestat(info, path.lstat()):
                    continue
            except FileNotFoundError:
                continue
        with _open_checked(tmp, info) as old:
            marked = _marker(old, info.st_size)
            if not marked or not _matches(old, info.st_size, marked[1], allow_interrupted=True):
                continue
        if _stamp(tmp.lstat()) == _stamp(info):
            tmp.unlink()


def _book_path(directory):
    directory = Path(directory)
    require_local_volume(directory)
    info = directory.lstat()
    if not stat.S_ISDIR(info.st_mode) or (os.name == "posix" and
            (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o077)):
        raise ValueError("The reading copy requires a private archive directory.")
    return directory / FILENAME


def checked_book(directory):
    """Read-only check before opening a generated book. The checksum is not a signature."""
    path = _book_path(directory)
    stamp, _ = _previous(path)
    if stamp is None:
        raise ValueError("mylifebook.html has not been generated. Run card first.")
    return path


def write_book(directory, html_text):
    """Write UTF-8 HTML verbatim plus an edit-detection trailer. Return its path."""
    path = _book_path(directory)
    _clear_abandoned(path)
    stamp, previous = _previous(path, repair=True)
    body = html_text.encode("utf-8")
    checksum = sha256(body).hexdigest().encode("ascii")
    if previous == checksum:
        return str(path)

    staged = tempfile.NamedTemporaryFile(dir=path.parent, prefix=PREFIX, delete=False)
    tmp = Path(staged.name)
    created = None
    try:
        with staged:
            created = os.fstat(staged.fileno())
            if os.name == "posix":
                os.fchmod(staged.fileno(), 0o600)
            # Persist the ownership marker before any private content. Even
            # a partially written snapshot can then be recognized on retry.
            staged.seek(len(body))
            staged.write(TRAILER % checksum)
            staged.flush()
            os.fsync(staged.fileno())
            staged.seek(0)
            staged.write(body)
            staged.flush()
            os.fsync(staged.fileno())
            ready = os.fstat(staged.fileno())
        current = tmp.lstat()
        if (current.st_nlink != 1 or not os.path.samestat(current, ready)
                or current.st_size != len(body) + TRAILER_SIZE
                or (os.name == "posix" and _stamp(current) != _stamp(ready))):
            raise ValueError(CONFLICT)
        if stamp is None:
            try:
                os.link(tmp, path)  # Refuse a destination created during generation.
            except FileExistsError as exc:
                raise ValueError(CONFLICT) from exc
        else:
            if _stamp(path.lstat()) != stamp:
                raise ValueError(CONFLICT)
            os.replace(tmp, path)
    finally:
        try:
            if created is not None and os.path.samestat(created, tmp.lstat()):
                tmp.unlink()
        except FileNotFoundError:
            pass  # Successful replacement already consumed the staged file.
    return str(path)
