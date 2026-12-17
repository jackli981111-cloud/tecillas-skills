"""mylifebook's private local editor. One bounded JSON request per native process."""
import base64
from datetime import date
import hashlib
import io
import json
import os
import sqlite3
import sys

import core
from daily_hook import deny_network
from profile_location import installed_home
import personal
from language import get_language, preference, set_language

MUTATIONS = {"language", *personal.WRITE_OPS, "save", "edit", "delete", "import", "undo", "letter", "removeLetter"}
MAX_BYTES = 32 * 1024 * 1024
AUDIO = {"audio/mp4", "audio/m4a", "audio/x-m4a", "audio/mpeg", "audio/wav", "audio/x-wav"}


def exists(db, name):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone())


def decode(raw):
    if not isinstance(raw, str) or len(raw) > (MAX_BYTES + 2) // 3 * 4:
        raise ValueError("文件不能超过 32 MB。")
    data = base64.b64decode(raw, validate=True)
    if not data or len(data) > MAX_BYTES:
        raise ValueError("请选择非空且不超过 32 MB 的文件。")
    return data


def media_update(db, key, attachment):
    db.execute("""CREATE TABLE IF NOT EXISTS story_media (
        record_id INTEGER PRIMARY KEY REFERENCES records(id) ON DELETE CASCADE,
        mime TEXT NOT NULL, body BLOB NOT NULL)""")
    if attachment is None:
        db.execute("DELETE FROM story_media WHERE record_id=?", (key,))
        return
    if not isinstance(attachment, dict):
        raise ValueError("附件格式不正确。")
    mime, data = attachment.get("mime"), decode(attachment.get("data"))
    if mime == "image/jpeg":
        if not (data.startswith(b"\xff\xd8\xff") and data.endswith(b"\xff\xd9")):
            raise ValueError("请重新选择图片。")
    elif mime not in AUDIO:
        raise ValueError("请选择照片或 MP3、M4A、WAV 录音。")
    db.execute("INSERT OR REPLACE INTO story_media VALUES (?,?,?)", (key, mime, data))


def get_media(db, key):
    if exists(db, "story_media"):
        row = db.execute("""SELECT m.mime,m.body FROM story_media m JOIN records r
             ON r.id=m.record_id AND r.status='active' WHERE r.id=?""", (key,)).fetchone()
        if row:
            return {"mime": row[0], "data": base64.b64encode(row[1]).decode("ascii")}
    raise ValueError("这份附件已不可用。请刷新。")


def stories(db):
    import studio_data
    import recap
    from memoir import eligible
    items = studio_data.list_items(db)
    attachments = dict(db.execute("SELECT record_id,mime FROM story_media")) if exists(db, "story_media") else {}
    for item in items:
        item["mime"] = attachments.get(item["id"], "")
        item["inBook"] = not item["hidden"] and not item["quiz"] and eligible(item["draft"] or item["text"], item["kind"])
    return recap.enrich(items)


def selection(db, req):
    """Re-resolve the checked selection at export. Never ship unselected evidence."""
    import family_book
    lang = get_language(db)
    ids = req.get("ids")
    if (not isinstance(ids, list) or not ids or any(type(i) is not int for i in ids)
            or len(set(ids)) != len(ids)):
        raise ValueError("请先选择要导出的故事。")
    rows = {r["id"]: r for r in stories(db)["items"] if not r["hidden"] and not r["quiz"]}
    if any(key not in rows for key in ids):
        raise ValueError("内容有变化，请重新选择。")
    chosen = [rows[key] for key in ids]
    title = core.checked_text(req.get("title"), "title", 48)
    style = req.get("style", "原话")
    redact = req.get("redact") is not False
    media = {}
    if req.get("media") is True:
        total = 0
        for item in chosen:
            if item["mime"]:
                entry = get_media(db, item["id"])
                total += len(entry["data"])
                if total > 64 * 1024 * 1024:
                    raise ValueError("附件过多，请将内容拆成几本小书。")
                media[item["id"]] = entry
    stamp = hashlib.sha256(json.dumps([lang, title, style, redact, chosen, media],
                                     ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if req["op"] == "scan":
        return dict(family_book.scan(chosen, title=title, lang=lang), stamp=stamp, mediaCount=len(media),
                    preview=family_book.checked_copy(chosen, title, redact, style, lang=lang))
    if req.get("stamp") != stamp:
        raise ValueError("内容已更新，请重新检查导出副本。")
    return {"html": family_book.render(chosen, title=title, redact=redact, media=media, style=style, lang=lang)}


def dispatch(db, req):
    import studio_data
    from memoir import cover_info
    op = req["op"]
    if op in personal.READ_OPS + personal.WRITE_OPS:
        return personal.dispatch(db, req)
    if op == "language":
        return set_language(db, req.get("language"))
    if op == "state":
        from quiz import read_limit
        result = stories(db)
        title, author = cover_info(db)
        today = date.today().isoformat()
        letters = []
        if exists(db, "studio_letters"):
            letters = [dict(row) for row in db.execute("""SELECT id,due,
              CASE WHEN due<=? THEN body ELSE '' END AS body FROM studio_letters ORDER BY due,id""", (today,))]
        result.update(language=get_language(db), languagePreference=preference(db),
                      title=title, author=author, enabled=core.capture_enabled(db), today=today,
                      daily=read_limit(db), letters=letters)
        result.update(studio_data.action(db, {"op": "batches"}))
        return result
    if op == "openQuiz":
        from quiz import read_limit
        if core.capture_enabled(db) and read_limit(db):
            entry = db.execute("SELECT snapshot FROM quiz_offers WHERE day=? AND state='open'",
                              (date.today().isoformat(),)).fetchone()
            if entry:
                question = json.loads(entry[0])
                question.pop("_lang", None)
                return {"question": question}
        return {}
    if op == "getMedia":
        return get_media(db, req["id"])
    if op == "sample":
        from memoir import organize
        entries = req.get("texts")
        if not isinstance(entries, list) or not 1 <= len(entries) <= 150:
            raise ValueError("请选择要试读的文字。")
        notes = [studio_data._body({"text": text}) for text in entries]
        book = organize([{"statement": text, "kind": "note", "status": "active"} for text in notes if text])
        if not book:
            return {"chapter": "", "section": "", "page": ""}
        section = book[0].sections[0]
        return {"chapter": book[0].title, "section": section.title,
                "page": "\n\n".join(section.paragraphs)[:1050]}
    if op == "preview":
        from import_files import parse_file
        if not core.capture_enabled(db):
            raise ValueError("请先恢复记录再选择文件。")
        parsed = parse_file(req["name"], decode(req["data"]))
        kept = studio_data.preview(db, parsed["items"])
        kept["skipped"] += parsed["skipped"]
        return kept
    if op in ("scan", "export"):
        return selection(db, req)
    if op == "letter":
        due = date.fromisoformat(req["due"])
        if due <= date.today():
            raise ValueError("请选择未来的日期。")
        body = core.checked_text(req["text"], "note", 20000)
        db.execute("CREATE TABLE IF NOT EXISTS studio_letters (id INTEGER PRIMARY KEY AUTOINCREMENT, due TEXT, body TEXT)")
        db.execute("INSERT INTO studio_letters(due,body) VALUES(?,?)", (due.isoformat(), body))
        return {"saved": True}
    if op == "removeLetter":
        db.execute("DELETE FROM studio_letters WHERE id=?", (req["id"],))
        return {"removed": True}
    if op in MUTATIONS:
        payload = dict(req)
        attachment = payload.pop("attachment", None)
        result = studio_data.action(db, payload)
        if op in ("save", "edit") and "attachment" in req and not result.get("duplicate"):
            media_update(db, req.get("id") if op == "edit" else result["id"], attachment)
        return result
    raise ValueError("请更新本机程序后重试。")


def run(req):
    if not isinstance(req, dict) or not isinstance(req.get("op"), str):
        raise ValueError("请求无效。")
    home = installed_home()
    if home is None:
        raise ValueError("请先双击 Install.command 完成安装。")
    args = ["--home", str(home)]
    op = req["op"]
    if op in ("pause", "resume", "card", "review"):
        return core.run(args + [op])
    if op == "cover":
        return core.run(args + ["cover"], io.BytesIO((req["title"] + "\n" + req["author"] + "\n").encode()))
    if op in ("confirm", "dismiss"):
        return core.run(args + [op, str(int(req["id"]))])
    if op == "daily":
        n = int(req["n"])
        if n not in (0, 1, 2):
            raise ValueError("请选择每天 0、1 或 2 题。")
        return core.run(args + ["quiz-settings", "--daily", str(n)])
    if op == "offer":
        # Reopen today's unanswered question without counting a new offer.
        opened = core.run(args + ["status"], studio_request={"op": "openQuiz"})
        if opened:
            return opened
        return core.run(args + ["quiz-offer"])
    if op in ("answer", "skip"):
        task = ["quiz-" + op, core.identifier(req["id"])]
        if op == "answer":
            task.append("--text=" + req["text"])
            if req.get("reason"):
                task.append("--reason=" + req["reason"])
        return core.run(args + task)
    return core.run(args + ["status"], studio_request=req)


def main():
    os.umask(0o077)
    sys.addaudithook(deny_network)
    try:
        if len(sys.argv) > 1:
            raise ValueError("请使用 Studio.command。")
        raw = sys.stdin.buffer.read(64 * 1024 * 1024 + 1)
        if len(raw) > 64 * 1024 * 1024:
            raise ValueError("资料过多，请分批处理。")
        result = run(json.loads(raw.decode("utf-8")))
    except Exception as exc:
        msg = str(exc)
        if "Database changes were committed" in msg:
            msg = "档案已更新，旧书页或底稿仍可能显示旧内容。请处理同名文件冲突后重新整理。"
        elif "FileVault" in msg:
            msg = "本机未通过 FileVault 检查。"
        elif "paused" in msg:
            msg = "已暂停记录。请恢复后再操作。"
        elif (not isinstance(exc, ValueError) or not any("\u4e00" <= c <= "\u9fff" for c in msg)
                or len(msg) > 130):
            msg = "操作未完成。请检查输入和本机档案权限，再刷新重试。"
        result = {"error": msg}
    sys.stdout.buffer.write(json.dumps(result, ensure_ascii=False).encode("utf-8"))


if __name__ == "__main__":
    main()
