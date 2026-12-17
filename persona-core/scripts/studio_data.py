"""Local owner edits. The caller holds the archive transaction and publishes views."""

from collections import defaultdict
from datetime import date
import hashlib
import json
import re
import secrets
from types import SimpleNamespace
import unicodedata

import core
from daily_hook import capture_request, digest, statement_in


def _exists(db, table):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone()


def ensure(db):
    """Additive schema. Never infer past event dates from import or edit times."""
    db.execute("""CREATE TABLE IF NOT EXISTS studio_items (
        record_id INTEGER PRIMARY KEY REFERENCES records(id) ON DELETE CASCADE,
        draft TEXT NOT NULL DEFAULT '', hidden INTEGER NOT NULL DEFAULT 0,
        star INTEGER NOT NULL DEFAULT 0, happened TEXT NOT NULL DEFAULT '',
        people TEXT NOT NULL DEFAULT '[]', reason TEXT NOT NULL DEFAULT '',
        source_date TEXT NOT NULL DEFAULT '', added TEXT NOT NULL DEFAULT '',
        origin TEXT NOT NULL DEFAULT '', batch TEXT NOT NULL DEFAULT '')""")
    db.execute("CREATE INDEX IF NOT EXISTS studio_batch ON studio_items(batch) WHERE batch<>''")
    db.execute("""CREATE TABLE IF NOT EXISTS studio_links (
        record_id INTEGER NOT NULL REFERENCES records(id) ON DELETE CASCADE,
        parent INTEGER NOT NULL REFERENCES records(id) ON DELETE CASCADE,
        CHECK (record_id > parent), PRIMARY KEY(record_id,parent))""")
    db.execute("CREATE INDEX IF NOT EXISTS studio_parent ON studio_links(parent)")
    db.execute("CREATE TABLE IF NOT EXISTS studio_erased (fingerprint BLOB PRIMARY KEY) WITHOUT ROWID")


def record_day(db, record_id):
    """On first capture only. No clock time, user/session ID or access log."""
    if not _exists(db, "studio_items"):
        ensure(db)
    db.execute("INSERT OR IGNORE INTO studio_items(record_id,added) VALUES (?,?)",
               (record_id, date.today().isoformat()))


def list_items(db):
    """Old archives can also be read without a migration or a write."""
    details, links = {}, defaultdict(list)
    if _exists(db, "studio_items"):
        for row in db.execute("SELECT s.* FROM studio_items s JOIN records r ON r.id=s.record_id WHERE r.status='active'"):
            details[row["record_id"]] = dict(row)
        for child, parent in db.execute("SELECT record_id,parent FROM studio_links ORDER BY rowid"):
            links[child].append(parent)
    items = []
    for rid, scope, key, kind, text in db.execute(
            "SELECT id,scope,key,kind,statement FROM records WHERE status='active' ORDER BY id"):
        info = details.get(rid, {})
        quiz = key.startswith("quiz.") or "这道情境题，我的选择是" in text
        default = {"self.manual": "主动留下", "self.reported": "日常聊天"}.get(scope, "已确认")
        items.append({
            "id": rid, "text": text, "kind": kind, "quiz": quiz, "draft": info.get("draft", ""),
            "hidden": bool(info.get("hidden")), "star": bool(info.get("star")),
            "when": info.get("happened", ""), "people": json.loads(info.get("people", "[]")),
            "source_date": info.get("source_date", ""), "added": info.get("added", ""),
            "origin": info.get("origin") or ("趣味题" if quiz else default),
            "batch": info.get("batch", ""), "related": links[rid], "reason": info.get("reason", "")
        })
    return items


def book_rows(db):
    """Return only reading copies. Never alter evidence or include quiz answers."""
    where = """WHERE r.status='active' AND substr(r.key,1,5)<>'quiz.'
               AND instr(r.statement,'这道情境题，我的选择是')=0"""
    if not _exists(db, "studio_items"):
        return db.execute("SELECT r.status,r.kind,r.statement FROM records r " + where + " ORDER BY r.id")
    return db.execute("""SELECT r.status,r.kind,coalesce(nullif(s.draft,''),r.statement) AS statement
                       FROM records r LEFT JOIN studio_items s ON s.record_id=r.id """ + where +
                      " AND coalesce(s.hidden,0)=0 ORDER BY r.id")


def _fingerprint(text):
    # Normalize whitespace and the full stop sometimes trimmed by the daily hook.
    normal = unicodedata.normalize("NFC", " ".join(text.split())).rstrip("。.")
    return hashlib.sha256((normal or text).encode("utf-8")).digest()


def _family(seed):
    # An answer or comparison belongs to all of its sources. Protect nested answers too.
    return f"""WITH RECURSIVE family(id) AS (
        {seed} UNION SELECT l.record_id FROM studio_links l JOIN family f ON l.parent=f.id)
        """


def mark_erased(db, scope, key):
    """Before core.forget drops a source, erase dependents and bar stale reimports."""
    ensure(db)
    family = _family("SELECT id FROM records WHERE scope=? AND key=?")
    roots = (scope, key)
    rows = db.execute(family + """SELECT r.statement,s.draft,s.reason,e.quote FROM family f
                      JOIN records r ON r.id=f.id LEFT JOIN studio_items s ON s.record_id=f.id
                      LEFT JOIN evidence e ON e.record_id=r.id""", roots)
    db.executemany("INSERT OR IGNORE INTO studio_erased VALUES(?)",
                   ((_fingerprint(value),) for row in rows for value in row if value))
    # Let core handle the root itself, including its evidence, quiz and replay guards.
    db.execute(family + """DELETE FROM records WHERE id IN (SELECT id FROM family)
                         AND NOT (scope=? AND key=?)""", roots + roots)


def _text(value, label, limit, multiline=False):
    if (not isinstance(value, str) or len(value) > limit or any(
            (ord(c) < 32 and (not multiline or c not in "\r\n\t")) or 0xd800 <= ord(c) <= 0xdfff
            for c in value)):
        raise ValueError(f"{label}应为不超过 {limit} 个字符的文字，请检查格式。")
    return value.replace("\r\n", "\n").replace("\r", "\n").strip()


def _date(value):
    value = _text(value, "日期", 10)
    if not value:
        return ""
    if re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", value):
        try:
            date.fromisoformat(value + "-01" * (2 - value.count("-")))
            return value
        except ValueError:
            pass
    raise ValueError("请填写真实的年份、年月或日期，例如 2017、2017-05 或 2017-05-20。也可以留空。")


def _flag(value):
    if not isinstance(value, bool):
        raise ValueError("请选择开启或关闭。")
    return value


def _people(value):
    if not isinstance(value, list) or len(value) > 60:
        raise ValueError("每段回忆最多添加 60 个人。")
    names = dict.fromkeys(_text(p, "人物", 80) for p in value)
    return json.dumps([n for n in names if n], ensure_ascii=False)


def _active(db, rid):
    if type(rid) is int and 0 < rid < 2**63:
        row = db.execute("SELECT scope,key FROM records WHERE id=? AND status='active'", (rid,)).fetchone()
        if row:
            return row
    raise ValueError("这条记忆已不可用，请刷新后再试。")


def _edit(db, rid, item):
    fields = {"when": ("happened", _date), "people": ("people", _people),
              "draft": ("draft", lambda text: _text(text, "阅读稿", core.MAX_HOOK_BYTES, True)),
              "reason": ("reason", lambda text: _text(text, "补充理由", 4000, True)),
              "star": ("star", _flag), "hidden": ("hidden", _flag)}
    values = {column: check(item[key]) for key, (column, check) in fields.items() if key in item}
    if values:
        db.execute("INSERT OR IGNORE INTO studio_items(record_id) VALUES(?)", (rid,))
        db.execute("UPDATE studio_items SET " + ",".join(f"{col}=?" for col in values) +
                   " WHERE record_id=?", (*values.values(), rid))


def _body(item):
    if not isinstance(item, dict):
        raise ValueError("请检查所选条目的格式。")
    value = _text(item.get("text"), "正文", 65536, True)
    mode, value = capture_request(value)
    # One imported paragraph may contain several previously submitted lines.
    if mode == "skip" or ("-n" in value and any(
            "-n" in line and capture_request(line)[0] == "skip" for line in value.splitlines())):
        return ""
    return value


def _old_erasure(text, forgotten):
    """The prior release saved only hashes of automatic self-reports."""
    if not forgotten:
        return False
    for candidate in (text, statement_in(text), text.rstrip("。. ")):
        if candidate:
            token = digest(candidate.casefold())
            if core.event_digest("self.reported", "quote-" + token, "prompt:" + token) in forgotten:
                return True
    return False


def preview(db, items):
    """Recheck before committing, even if this preview has since gone stale."""
    if not isinstance(items, list) or len(items) > 5000:
        raise ValueError("一次最多预览 5,000 条内容，请分批选择。")
    seen = {_fingerprint(row[0]) for row in db.execute("SELECT statement FROM records")}
    erased, forgotten = set(), set()
    if _exists(db, "studio_erased"):
        erased = {row[0] for row in db.execute("SELECT fingerprint FROM studio_erased")}
    if _exists(db, "forgotten_events"):
        forgotten = {row[0] for row in db.execute("SELECT digest FROM forgotten_events")}
    result = []
    for item in items:
        text = _body(item)
        if not text:
            continue
        fingerprint = _fingerprint(text)
        if fingerprint in seen or fingerprint in erased or _old_erasure(text, forgotten):
            continue
        report = statement_in(text)
        if report and _fingerprint(report) in erased:
            continue
        seen.add(fingerprint)
        result.append({**item, "text": text})
    return {"items": result, "skipped": len(items) - len(result)}


def _add(db, text, item, batch=""):
    origin = _text(item.get("origin", "文件导入"), "来源", 240) if batch else "本机写下"
    source_date = _date(item.get("source_date", "")) if batch else ""
    related = item.get("related", []) if not batch else []
    if not isinstance(related, list) or len(related) > 32:
        raise ValueError("请选择不超过 32 条关联记忆。")
    for parent in related:
        _active(db, parent)
    # "我还是会这样选" may answer two entirely unrelated stories. Keep those
    # answers distinct so that forgetting one cannot erase the other.
    key = ("reply-" + digest(json.dumps([sorted(set(related)), text], ensure_ascii=False))
           if related else "note-" + digest(text))
    body = {"scope": "self.manual", "key": key, "kind": "note",
            "statement": text, "basis": "explicit", "evidence": "",
            "event": "import:" + digest(text) if batch else "studio:" + secrets.token_hex(16)}
    result = core.execute(db, SimpleNamespace(command="capture"), body)
    if result["duplicate"]:
        return result
    rid = result["id"]
    record_day(db, rid)
    db.execute("UPDATE studio_items SET source_date=?,origin=?,batch=? WHERE record_id=?",
               (source_date, origin, batch, rid))
    db.executemany("INSERT INTO studio_links(record_id,parent) VALUES (?,?)",
                   ((rid, parent) for parent in dict.fromkeys(related)))
    if batch:
        item = {k: item[k] for k in ("when", "people") if k in item}
    _edit(db, rid, item)
    return result


def _change(db, req):
    op = req["op"]
    if op in ("save", "edit", "import") and not core.capture_enabled(db):
        raise ValueError("记录已暂停，恢复后再保存。")
    if op == "save":
        text = _body(req)
        if not text:
            raise ValueError("未保存，请检查正文是否为空或带有 -n。")
        return _add(db, text, req)
    if op == "edit":
        _active(db, req.get("id"))
        _edit(db, req["id"], req)
        return {"id": req["id"]}
    if op == "delete":
        scope, key = _active(db, req.get("id"))
        return core.execute(db, SimpleNamespace(command="forget", scope=scope, key=key), None)
    if op == "import":
        items = req.get("items")
        if not isinstance(items, list) or not items or len(items) > 5000:
            raise ValueError("请确认要导入的内容，每批最多 5,000 条。")
        selected = [item for item in items if isinstance(item, dict) and item.get("selected", True) is True]
        batch, ids = secrets.token_hex(12), []
        for item in preview(db, selected)["items"]:
            result = _add(db, item["text"], item, batch)
            if not result["duplicate"]:
                ids.append(result["id"])
        return {"batch": batch if ids else "", "ids": ids,
                "inserted": len(ids), "skipped": len(items) - len(ids)}
    if op == "undo":
        batch = req.get("batch")
        if not isinstance(batch, str) or not re.fullmatch(r"[0-9a-f]{24}", batch):
            raise ValueError("请选择有效的导入批次。")
        # Undo is reversible by reimport. Unlike Forget, it leaves no erasure marker.
        family = _family("SELECT record_id FROM studio_items WHERE batch=?")
        db.execute(family + "DELETE FROM records WHERE id IN (SELECT id FROM family)", (batch,))
        return {"batch": batch, "removed": db.execute("SELECT changes()").fetchone()[0]}
    raise ValueError("无法识别这项操作。")


def action(db, request):
    if not isinstance(request, dict) or "op" not in request:
        raise ValueError("请重新选择操作。")
    if request["op"] == "batches":
        if not _exists(db, "studio_items"):
            return {"batches": []}
        rows = db.execute("""SELECT batch, max(added) AS added, count(*) AS count FROM studio_items
                           WHERE batch<>'' GROUP BY batch ORDER BY max(record_id) DESC""")
        return {"batches": [dict(row) for row in rows]}
    db.execute("SAVEPOINT studio_action")
    try:
        ensure(db)
        result = _change(db, request)
    except Exception:
        db.execute("ROLLBACK TO studio_action")
        raise
    finally:
        db.execute("RELEASE studio_action")
    return result
