"""Maintain a private, offline-readable Markdown view of committed profile entries."""

from hashlib import sha256
import html
import os
from pathlib import Path
import re
import stat
import tempfile


FILENAME = "PERSONA.md"
START = "<!-- tecillas:generated sha256="
END = "<!-- /tecillas:generated -->"
NOTES = "\n\n## 我的手记\n\n在这里写下自己的批注。手记只留在底稿里。上方的整理区由 mylifebook 更新。\n"
TITLE = "# Tecillas mylifebook · 私人底稿\n\n"
KINDS = {
    "note": "我主动留下的原话",
    "experience": "我想留下的经历",
    "value": "我看重的事",
    "decision": "我的选择与理由",
    "preference": "我的偏好",
    "communication": "我习惯的表达与协作方式",
    "boundary": "我的边界",
}


def plain_text(text):
    """Keep user statements on one line and prevent active Markdown links or images."""
    text = html.escape(" ".join(text.split()), quote=False)
    return re.sub(r"([\\`*_{\[\]}])", r"\\\1", text)


def manual_note(text):
    """Indent literal text as a Markdown code block, including links and HTML."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    # The snapshot reader looks for these markers even inside literal blocks.
    safe = [line.replace("<!-- tecillas:generated", "&lt;!-- tecillas:generated")
                .replace(END, "&lt;!-- /tecillas:generated -->") for line in lines]
    return "\n".join("    " + line for line in safe)


def render(db):
    rows = db.execute("SELECT kind,scope,statement,status FROM records "
                      "WHERE status IN ('active','pending') ORDER BY id").fetchall()
    lines = ["## 我明确表达或确认过的内容", ""]
    active = [row for row in rows if row["status"] == "active"]
    pending = [row for row in rows if row["status"] == "pending"]

    def item(row):
        if row["kind"] == "note":
            return manual_note(row["statement"])
        scene = "" if row["scope"] in ("general", "self.reported") else f"　（适用场景：{plain_text(row['scope'])}）"
        return f"- {plain_text(row['statement'])}{scene}"

    for kind, label in KINDS.items():
        group = [item(row) for row in active if row["kind"] == kind]
        if group:
            contents = ["\n\n---\n\n".join(group)] if kind == "note" else group
            lines.extend([f"### {label}", "", *contents, ""])
    if not active:
        lines.extend(["当日常交流里出现明确的经历、偏好或取舍时，它们会逐渐出现在这里。", ""])
    lines.extend(["## 待我核对的线索", "", "这些是从具体情境中观察到的线索，尚未成为我的长期约定。", ""])
    if pending:
        lines.extend(item(row) for row in pending)
    else:
        lines.append("目前没有待核对的线索。")
    return "\n".join(lines) + "\n", len(active), len(pending)


def file_stamp(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular offline card, found another file type: {path}")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def clear_abandoned_cards(directory, path):
    # The caller holds SQLite's publication lock. A previous process may have
    # died after writing a complete temporary view or after linking the first
    # card into place. Never remove unrelated files matching the same prefix.
    for tmp in directory.glob(".persona-card-*"):
        if not re.fullmatch(r"\.persona-card-[a-z0-9_]{8}", tmp.name):
            continue
        info = tmp.lstat()
        if not stat.S_ISREG(info.st_mode) or (os.name == "posix" and info.st_uid != os.geteuid()):
            continue
        if not path.is_symlink() and path.exists() and os.path.samestat(info, path.lstat()):
            tmp.unlink()
            continue
        if info.st_nlink != 1:
            continue
        data = tmp.read_bytes()
        marker = re.search(re.escape(START.encode()) + rb"([0-9a-f]{64}) -->\n", data)
        if marker:
            block, end, _notes = data[marker.end():].partition(END.encode())
            complete = end and sha256(block).hexdigest().encode() == marker[1]
            interrupted = not end and block.startswith("## 我明确表达或确认过的内容\n".encode())
            if complete or interrupted:
                tmp.unlink()


def write_card(db, directory):
    """Called under a database write lock so concurrent publishers cannot regress the snapshot."""
    from core import protect_file
    path = Path(directory) / FILENAME
    clear_abandoned_cards(path.parent, path)
    protect_file(path)
    stamp = file_stamp(path)
    before, after = TITLE, NOTES
    old = None
    if stamp is not None:
        old = path.read_bytes().decode("utf-8")
        if old.count(START) != 1 or old.count(END) != 1:
            raise ValueError(f"Offline card already exists without intact Tecillas markers. "
                             f"Keep your file by moving it aside, then run card: {path}")
        before, block = old.split(START, 1)
        if before == "# 我的人格卡\n\n":
            before = TITLE
        match = re.match(r"([0-9a-f]{64}) -->\n", block)
        if not match or END not in block:
            raise ValueError(f"Offline card markers were edited. Move the file aside, then run card: {path}")
        generated, after = block[match.end():].split(END, 1)
        if sha256(generated.encode()).hexdigest() != match[1]:
            raise ValueError(f"Generated text was edited. Move the file aside, run card and copy "
                             f"your edits to the personal notes section: {path}")
    generated, active, pending = render(db)
    checksum = sha256(generated.encode()).hexdigest()
    content = f"{before}{START}{checksum} -->\n{generated}{END}{after}"
    if content != old:
        with tempfile.NamedTemporaryFile(prefix=".persona-card-", dir=directory, delete=False) as file:
            tmp = Path(file.name)
            try:
                file.write(content.encode("utf-8"))
                file.flush()
                os.fsync(file.fileno())
            except BaseException:
                file.close()
                tmp.unlink(missing_ok=True)
                raise
        try:
            if stamp is None:
                os.link(tmp, path)  # Never replace a file the owner just created.
            else:
                if file_stamp(path) != stamp:
                    raise ValueError("The offline card changed during this update. Retry to preserve those edits.")
                os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
    return {"path": str(path), "active": active, "pending": pending}
