#!/usr/bin/env python3
"""Manage your offline mylifebook archive. Commands return JSON."""

import argparse
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import sys


VERSION = 1
APPLICATION_ID = 0x54454350
KINDS = ("preference", "value", "decision", "boundary", "communication", "experience", "note")
MAX_HOOK_BYTES = 16 * 1024 * 1024
UNTRACKED_NOTE = "note:no-turn-id"
FIELDS = {"scope", "key", "kind", "statement", "event", "basis", "evidence"}
SLUG = re.compile(r"[a-z0-9][a-z0-9._-]{0,63}\Z")


def identifier(value):
    if not isinstance(value, str) or not SLUG.fullmatch(value):
        raise ValueError("Use a lowercase ASCII identifier (1–64 letters, digits, periods, underscores or hyphens).")
    return value


def checked_text(value, field, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{field} must contain 1–{limit} characters.")
    if any(ord(c) < 32 and c not in "\n\t" for c in value):
        raise ValueError(f"{field} contains an unsupported control character.")
    return value.strip()


def observation_input(stream=None):
    source = sys.stdin.buffer if stream is None else stream
    # The hook may forward a long explicit note. Normal observations retain
    # the original 16 KiB envelope and short per-field limits.
    limit = 16384 if stream is None else MAX_HOOK_BYTES + 512
    raw = source.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Observation exceeds its size limit.")
    body = json.loads(raw)
    if not isinstance(body, dict) or set(body) != FIELDS:
        raise ValueError("Required observation fields: " + ", ".join(sorted(FIELDS)))
    for field in ("scope", "key"):
        identifier(body[field])
    if body["kind"] not in KINDS or body["basis"] not in ("explicit", "observed"):
        raise ValueError("Unsupported kind or basis.")
    if body["kind"] == "note":
        if body["scope"] != "self.manual" or body["basis"] != "explicit" or body["evidence"] != "":
            raise ValueError("A manual note must be explicit and use its own text as evidence.")
        # Validate but preserve indentation and paragraph breaks in the original.
        checked_text(body["statement"], "statement", MAX_HOOK_BYTES)
    else:
        if len(raw) > 16384:
            raise ValueError("Observation exceeds 16 KiB.")
        body["statement"] = checked_text(body["statement"], "statement", 500)
        body["evidence"] = checked_text(body["evidence"], "evidence", 320)
    body["event"] = checked_text(body["event"], "event", 128)
    if any(c.isspace() for c in body["event"]):
        raise ValueError("event must be a stable session/turn identifier without spaces.")
    return body


def database_path(home):
    from local_volume import require_local_volume
    from profile_location import installed_home
    root = Path(home).expanduser() if home else (installed_home() or Path.home() / ".tecillas" / "persona-core")
    if not root.is_absolute():
        raise ValueError("--home requires an absolute directory path.")
    # Verify the unmodified path for reads as well as writes. Resolving a symlink
    # first would silently accept a redirect into a synced or network location.
    require_local_volume(root)
    root = root.resolve()
    if root == Path(root.anchor) or root == Path.home().resolve():
        raise ValueError("Choose a dedicated directory for the private profile.")
    if os.name == "posix":
        for parent in root.parents:
            try:
                info = parent.stat()
            except FileNotFoundError:
                continue
            if (info.st_uid not in (0, os.geteuid())
                    or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX)):
                raise ValueError("Keep the private profile under directories controlled by this account or the OS.")
    if any((parent / ".git").exists() for parent in (root, *root.parents)):
        raise ValueError("Keep the private profile outside version-controlled directories.")
    package = Path(__file__).resolve().parents[1]
    source_tree = package.parent if package.parent.name == "Tecillas-Persona-Skill" else package
    if root == source_tree or source_tree in root.parents:
        raise ValueError("Keep the private data directory outside the skill's source tree.")
    return root / "core.sqlite3"


def protect_file(path):
    """Repair POSIX owner-only mode on a regular, singly linked, owned file."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("Private profile files must be regular files without links.")
    if os.name == "posix":
        if info.st_uid != os.geteuid():
            raise ValueError("The current account must own its private profile files.")
        if stat.S_IMODE(info.st_mode) & 0o077:
            with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "rb") as handle:
                if not os.path.samestat(info, os.fstat(handle.fileno())):
                    raise ValueError("Private file changed while verifying permissions.")
                os.fchmod(handle.fileno(), 0o600)


def initialize_schema(db):
    db.execute("CREATE TABLE settings (id INTEGER PRIMARY KEY CHECK(id=1), capture INTEGER NOT NULL CHECK(capture IN (0,1)))")
    db.execute("INSERT INTO settings VALUES(1, 1)")
    db.execute("""CREATE TABLE records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        scope TEXT NOT NULL,
        key TEXT NOT NULL,
        kind TEXT NOT NULL,
        statement TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('pending','active','dismissed','superseded'))
    )""")
    db.execute("CREATE UNIQUE INDEX one_active ON records(scope,key) WHERE status='active'")
    db.execute("""CREATE INDEX by_rule ON records(scope,key,status)""")
    db.execute("""CREATE TABLE evidence (
        id INTEGER PRIMARY KEY,
        record_id INTEGER NOT NULL REFERENCES records(id) ON DELETE CASCADE,
        scope TEXT NOT NULL,
        key TEXT NOT NULL,
        event TEXT NOT NULL,
        basis TEXT NOT NULL,
        quote TEXT NOT NULL,
        captured_at TEXT,
        UNIQUE(scope,key,event)
    )""")
    db.execute("CREATE INDEX evidence_for_record ON evidence(record_id)")
    db.execute(f"PRAGMA application_id={APPLICATION_ID}")
    db.execute(f"PRAGMA user_version={VERSION}")


def check_schema(db, allow_init):
    app = db.execute("PRAGMA application_id").fetchone()[0]
    version = db.execute("PRAGMA user_version").fetchone()[0]
    if (app, version) == (APPLICATION_ID, VERSION):
        return
    if allow_init and app == version == 0 and not db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
        initialize_schema(db)
        return
    raise ValueError("This file is not an initialized Persona Core v1 database.")


def detail(db, record, limit=None):
    item = dict(record)
    item["evidence_count"] = db.execute("SELECT COUNT(*) FROM evidence WHERE record_id=?", (item["id"],)).fetchone()[0]
    rows = db.execute(
        "SELECT * FROM evidence WHERE record_id=? ORDER BY id DESC LIMIT ?",
        (item["id"], -1 if limit is None else limit),
    )
    # Some v1 stores predate capture timestamps. Preserve their unknown dates.
    item["evidence"] = [
        {"event": row["event"], "basis": row["basis"], "quote": row["quote"] or item["statement"],
         "captured_at": row["captured_at"] if "captured_at" in row.keys() else None}
        for row in rows
    ]
    return item


def observe(db, body, *, new_candidate=False, offline_capture=False):
    scope, key, event = (body[k] for k in ("scope", "key", "event"))
    record = db.execute("""SELECT r.* FROM records r JOIN evidence e ON e.record_id=r.id
                           WHERE e.scope=? AND e.key=? AND e.event=?""", (scope, key, event)).fetchone()
    if record is not None:
        if new_candidate:
            raise ValueError("This event identifier is already in use by another observation.")
        return {"id": record["id"], "status": record["status"], "duplicate": True}

    if not new_candidate:
        record = db.execute("""SELECT id,status FROM records WHERE scope=? AND key=? AND kind=?
                               AND statement=? AND status IN ('active','pending') ORDER BY id DESC LIMIT 1""",
                            (scope, key, body["kind"], body["statement"])).fetchone()
    automatic_quote = offline_capture and scope == "self.reported" and key.startswith("quote-")
    if record is not None and (automatic_quote or body["kind"] == "note"):
        # A repeated self-report adds no information. This also covers 0.3 cards
        # whose event IDs differed for each conversation.
        return {"id": record["id"], "status": record["status"], "duplicate": True}
    if record is None:
        new = db.execute("""INSERT INTO records(scope,key,kind,statement,status)
                            VALUES(?,?,?,?,'pending')""", (scope, key, body["kind"], body["statement"]))
        record_id, status = new.lastrowid, "pending"
    else:
        record_id, status = record["id"], record["status"]
    if not any(col["name"] == "captured_at" for col in db.execute("PRAGMA table_info(evidence)")):
        db.execute("ALTER TABLE evidence ADD COLUMN captured_at TEXT")
    quote = "" if automatic_quote and body["statement"] == body["evidence"] else body["evidence"]
    db.execute("""INSERT INTO evidence(record_id,scope,key,event,basis,quote,captured_at)
                  VALUES(?,?,?,?,?,?,CASE WHEN ? THEN NULL ELSE strftime('%Y-%m-%dT%H:%M:%fZ','now') END)""",
               (record_id, scope, key, event, body["basis"], quote, offline_capture))
    return {"id": record_id, "status": status, "duplicate": False}


def decide(db, record_id, approve):
    record = db.execute("SELECT scope,key,status FROM records WHERE id=?", (record_id,)).fetchone()
    if record is None:
        raise ValueError("Unknown candidate ID.")
    status = "active" if approve else "dismissed"
    if record["status"] == status:
        return {"id": record_id, "status": status}
    if record["status"] != "pending":
        raise ValueError("Only pending candidates can change approval status.")
    if approve:
        db.execute("""UPDATE records SET status='superseded' WHERE scope=? AND key=? AND status='active'""",
                   (record["scope"], record["key"]))
    db.execute("UPDATE records SET status=? WHERE id=?", (status, record_id))
    return {"id": record_id, "status": status}


def event_digest(scope, key, event):
    # Preserve replay protection after erasure without retaining the text or source ID.
    value = json.dumps([scope, key, event], ensure_ascii=False, separators=(",", ":"))
    return sha256(value.encode("utf-8")).hexdigest()


def context_rules(db, scope):
    # A period marks a parent scope. Hyphens and underscores are ordinary characters.
    ancestors = ["general"] + [scope[:i] for i, ch in enumerate(scope) if ch == "."] + [scope]
    precedence = {name: level for level, name in enumerate(ancestors)}
    params = ",".join("?" for _ in precedence)
    rows = db.execute(f"""SELECT key,scope,kind,statement FROM records
                          WHERE status='active' AND scope IN ({params})""", tuple(precedence))
    rules = {}
    for row in rows:
        old = rules.get(row["key"])
        if old is None or precedence[row["scope"]] > precedence[old["scope"]]:
            rules[row["key"]] = dict(row)
    return [rules[key] for key in sorted(rules)]


def execute(db, args, observation, legacy_event=None):
    command = args.command
    if command == "cover":
        from memoir import set_cover
        return set_cover(db, observation)
    if command in ("recall", "source"):
        import recall
        if command == "source":
            return recall.source(db, args.id, args.offset)
        return recall.search(db, observation, args.limit)
    if command.startswith("quiz-"):
        from quiz import execute_quiz
        return execute_quiz(db, args, capture_enabled(db), observation)
    if command in ("init", "status", "pause", "resume"):
        if command in ("pause", "resume"):
            db.execute("UPDATE settings SET capture=? WHERE id=1", (int(command == "resume"),))
            if command == "pause" and db.execute("SELECT 1 FROM sqlite_master WHERE name='quiz_offers'").fetchone():
                from quiz import close_open_offer
                close_open_offer(db, "closed")
        return {"initialized": True, "enabled": capture_enabled(db)}
    if command in ("observe", "capture"):
        require_capture(db)
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='forgotten_events'").fetchone():
            for event in (observation["event"], legacy_event):
                if event is not None:
                    digest = event_digest(observation["scope"], observation["key"], event)
                    if db.execute("SELECT 1 FROM forgotten_events WHERE digest=?", (digest,)).fetchone():
                        return {"id": None, "status": "forgotten", "duplicate": True}
        result = observe(db, observation, offline_capture=command == "capture")
        if (command == "capture" and observation["basis"] == "explicit"
                and result["status"] == "pending" and not result["duplicate"]):
            result.update(decide(db, result["id"], True))
        return result
    if command in ("confirm", "dismiss"):
        return decide(db, args.id, command == "confirm")
    if command == "topics":
        rows = db.execute("""SELECT scope,key,status,count(*) AS total FROM records
                             WHERE (? IS NULL OR key=?) GROUP BY scope,key,status
                             ORDER BY scope,key,status""", (args.key, args.key))
        topics = {}
        for row in rows:
            name = (row["scope"], row["key"])
            topic = topics.setdefault(name, {"scope": row["scope"], "key": row["key"], "statuses": {}})
            topic["statuses"][row["status"]] = row["total"]
        return {"topics": list(topics.values())}
    if command == "review":
        if args.scope:
            rows = db.execute("SELECT * FROM records WHERE status='pending' AND scope=? ORDER BY id", (args.scope,))
        else:
            rows = db.execute("SELECT * FROM records WHERE status='pending' ORDER BY id")
        return {"candidates": [detail(db, row, 3) for row in rows]}
    if command == "explain":
        rows = db.execute("SELECT * FROM records WHERE scope=? AND key=? ORDER BY id", (args.scope, args.key))
        return {"scope": args.scope, "key": args.key, "records": [detail(db, row) for row in rows]}
    if command == "context":
        return {"scope": args.scope, "rules": context_rules(db, args.scope)}
    if command == "forget":
        from studio_data import mark_erased
        mark_erased(db, args.scope, args.key)
        db.execute("CREATE TABLE IF NOT EXISTS forgotten_events (digest TEXT PRIMARY KEY)")
        # With no per-message ID we cannot distinguish replay from a new
        # explicit save. Do not permanently block the owner's next -t.
        events = db.execute("""SELECT e.event FROM evidence e JOIN records r ON r.id=e.record_id
                              WHERE e.scope=? AND e.key=? AND NOT (r.kind='note' AND e.event=?)""",
                            (args.scope, args.key, UNTRACKED_NOTE))
        db.executemany("INSERT OR IGNORE INTO forgotten_events(digest) VALUES(?)",
                       ((event_digest(args.scope, args.key, row["event"]),) for row in events))
        if args.scope == "self.reported" and re.fullmatch(r"quote-[0-9a-f]{24}", args.key):
            stable = event_digest(args.scope, args.key, "prompt:" + args.key[6:])
            db.execute("INSERT OR IGNORE INTO forgotten_events(digest) VALUES(?)", (stable,))
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='quiz_offers'").fetchone():
            from quiz import forget_snapshots
            forget_snapshots(db, args.scope, args.key)
        deleted = db.execute("DELETE FROM records WHERE scope=? AND key=?", (args.scope, args.key))
        return {"scope": args.scope, "key": args.key, "forgotten": deleted.rowcount}
    raise ValueError("Unknown command.")


def capture_enabled(db):
    return bool(db.execute("SELECT capture FROM settings WHERE id=1").fetchone()[0])


def require_capture(db):
    if not capture_enabled(db):
        raise ValueError("Capture is paused. The owner can resume it.")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--home", help="Absolute private data directory (default ~/.tecillas/persona-core)")
    cmds = parser.add_subparsers(dest="command", required=True)
    init = cmds.add_parser("init", help="Enable this local store after the owner opts in")
    init.add_argument("--ai-language", help="Preferred reply language provided by the AI host, e.g. es-MX")
    sync = cmds.add_parser("ai-language", help="Update the AI language without overriding a manual choice")
    sync.add_argument("ai_language", metavar="TAG", help="AI language tag, e.g. zh-Hant or es-MX")
    cmds.add_parser("status", help="Report opt-in and capture state without creating a data directory")
    cmds.add_parser("pause", help="Pause recording new observations")
    cmds.add_parser("resume", help="Resume recording at the owner's request")
    cmds.add_parser("observe", help="Read one observation JSON object from standard input")
    cmds.add_parser("capture", help="Save an explicit statement or queue an inferred pattern for review")
    cmds.add_parser("card", help="Refresh mylifebook.html and the private Markdown manuscript")
    cover_help = ("Enter the book title (up to 24 characters) and pen name (up to 14) on separate lines. "
                  "Leave a line blank to use the default title or stay anonymous.")
    cmds.add_parser("cover", help="Set the book title and pen name", description=cover_help)
    cmds.add_parser("recall", help="Find saved memories using a UTF-8 query on standard input").add_argument(
        "--limit", type=int, choices=range(1, 11), default=5)
    page = cmds.add_parser("source", help="Inspect the retained source for an active memory on this device")
    page.add_argument("id", type=int)
    page.add_argument("--offset", type=int, default=0)
    cmds.add_parser("topics", help="List scopes, keys and status counts without revealing saved text").add_argument("--key", type=identifier)
    cmds.add_parser("review", help="List unconfirmed candidates, with up to three recent observations each").add_argument("--scope", type=identifier)
    for name, help_text in (("confirm", "Approve a pending memory"), ("dismiss", "Dismiss a pending memory")):
        cmds.add_parser(name, help=help_text, description=help_text).add_argument("id", type=int)
    for name, help_text in (("context", "Show the active rules for a scope"),
                            ("explain", "Show saved statements and evidence for a key"),
                            ("forget", "Delete all records for a key in a scope")):
        cmd = cmds.add_parser(name, help=help_text, description=help_text)
        cmd.add_argument("--scope", required=True, type=identifier)
        if name != "context":
            cmd.add_argument("--key", required=True, type=identifier)
    settings = cmds.add_parser("quiz-settings", help="Read quiz settings, or set the local-date offer limit after opt-in")
    settings.add_argument("--daily", type=int, choices=(0, 1, 2), help="0 turns quizzes off")
    offer = cmds.add_parser("quiz-offer", help="Reserve an unseen question only when due")
    offer.add_argument("--topic", type=identifier, help="Only consider questions in this topic")
    offer.add_argument("--draft-stdin", action="store_true", help="Offer a new question JSON from stdin after the packaged bank is exhausted")
    answer = cmds.add_parser("quiz-answer", help="Save an answer as a reviewable candidate")
    answer.add_argument("question_id", type=identifier)
    choice = answer.add_mutually_exclusive_group(required=True)
    choice.add_argument("--choice", help="An option key from the offered question")
    choice.add_argument("--text", help="The owner's own alternative to the listed options")
    answer.add_argument("--reason", help="Optional owner's reason to include in the reviewable statement")
    cmds.add_parser("quiz-skip", help="Close the offered question without saving an answer").add_argument("question_id", type=identifier)
    return parser.parse_args(argv)


def run(argv=None, observation_stream=None, *, legacy_event=None, studio_request=None, ai_language=None):
    args = parse_args(argv)
    path = database_path(args.home)
    adding = args.command in ("init", "ai-language", "cover", "observe", "capture", "confirm", "resume", "quiz-offer",
                              "quiz-answer") or (args.command == "quiz-settings" and args.daily)
    # Only in-process calls from the private local reader. No extra hook, MCP,
    # browser extension or public command can request this API.
    if studio_request is not None:
        if args.command != "status":
            raise ValueError("Invalid internal call")
        from studio import MUTATIONS, dispatch
        studio_op = studio_request["op"]
        adding = studio_op in MUTATIONS - {"delete", "undo", "removeLetter", "profileClear"}
    if adding:
        from local_volume import require_filevault
        from profile_location import requires_filevault
        if requires_filevault(path.parent):
            require_filevault(path.parent)
    if args.command == "init":
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if path.parent.exists():
        info = path.parent.stat()
        if not stat.S_ISDIR(info.st_mode) or (os.name == "posix" and
                (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) & 0o077)):
            raise ValueError("Choose a dedicated profile directory accessible only to its owner (mode 0700 on POSIX).")
    if args.command == "init":
        # SQLite's creation mode depends on the caller's umask, including when
        # imported by a host process. Allocate the file privately from byte one.
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        except FileExistsError:
            pass
    elif not path.exists() and not path.is_symlink():
        if args.command in ("recall", "source"):
            return {"error": "unavailable"}
        if args.command == "status":
            return {"initialized": False, "enabled": False}
        if args.command == "quiz-offer":
            return {"question": None, "reason": "not_initialized"}
        if args.command == "quiz-settings" and args.daily is None:
            from quiz import settings_response
            return settings_response(0, False)
        raise ValueError("Store is not initialized. Ask the owner before running init.")
    for suffix in ("", "-journal", "-wal", "-shm"):
        protect_file(path.with_name(path.name + suffix))
    refresh_card = args.command in ("init", "capture", "observe", "confirm", "dismiss", "forget", "quiz-answer", "card", "cover")
    writing = refresh_card or args.command in ("pause", "resume", "ai-language")
    if args.command in ("quiz-offer", "quiz-answer", "quiz-skip") or (args.command == "quiz-settings" and args.daily is not None):
        writing = True
    if studio_request is not None:
        writing = studio_op in MUTATIONS
        refresh_card = studio_op in {"save", "edit", "delete", "import", "undo"}
    mode = "rwc" if args.command == "init" else ("rw" if writing else "ro")
    with closing(sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        db.execute("PRAGMA temp_store=MEMORY")
        observation = None
        if args.command == "cover":
            stream = sys.stdin.buffer if observation_stream is None else observation_stream
            observation = []
            for label in ("Book title (up to 24 characters, blank for the default title)",
                          "Pen name (up to 14 characters, blank to stay anonymous)"):
                if observation_stream is None and sys.stdin.isatty():
                    print(label + "  ", end="", file=sys.stderr, flush=True)
                line = stream.readline(512)
                if not line or len(line) == 512:
                    raise ValueError("Enter the book title and pen name on separate lines.")
                observation.append(line.decode("utf-8").strip())
        if args.command == "recall":
            # No command-line query, database write, or lookup history.
            stream = sys.stdin.buffer if observation_stream is None else observation_stream
            raw = stream.read(1029)
            try:
                if len(raw) > 1028:
                    return {"error": "invalid"}
                observation = raw.decode("utf-8")
            except UnicodeError:
                return {"error": "invalid"}
        if args.command in ("recall", "source"):
            db.execute("PRAGMA query_only=ON")
        if args.command in ("observe", "capture"):
            # Don't wait for stdin when paused, or hold a write lock while reading it.
            check_schema(db, allow_init=False)
            require_capture(db)
            observation = observation_input(observation_stream)
        elif args.command == "quiz-offer" and args.draft_stdin:
            from quiz import read_draft, read_limit
            check_schema(db, allow_init=False)
            if capture_enabled(db) and read_limit(db):
                source = sys.stdin.buffer if observation_stream is None else observation_stream
                observation = read_draft(source)
        with db:
            db.execute("BEGIN IMMEDIATE" if writing else "BEGIN")
            check_schema(db, allow_init=args.command == "init")
            if args.command == "ai-language":
                from language import normalize, update_ai_language
                if not normalize(args.ai_language):
                    raise ValueError("Unsupported AI language tag.")
                if update_ai_language(db, args.ai_language):
                    from memoir import publish
                    publish(db, path.parent)
                # Never expose the user's preference or any archive data to the caller.
                return {"ok": True}
            if args.command == "init" and args.ai_language:
                from language import update_ai_language
                update_ai_language(db, args.ai_language)
            if studio_request is not None:
                if adding and studio_op != "language":
                    require_capture(db)
                result = dispatch(db, studio_request)
                if studio_op == "language":
                    # Only the reading copy changes. Leave capture, evidence,
                    # search indexes and the editable private notes untouched.
                    from memoir import publish
                    publish(db, path.parent)
                if refresh_card:
                    from recall import prepare
                    prepare(db)
            else:
                result = {} if args.command == "card" else execute(db, args, observation, legacy_event)
            if args.command == "capture" and result.get("status") == "active" and ai_language:
                from language import update_ai_language
                update_ai_language(db, ai_language)
            if args.command == "init":
                import recall
                recall.prepare(db)
            elif (args.command in ("capture", "confirm", "observe")
                  and result.get("status") == "active" and not result.get("duplicate")):
                import recall
                if args.command in ("capture", "confirm"):
                    from studio_data import record_day
                    record_day(db, result["id"])
                if recall.indexed(db):
                    recall.refresh(db, result["id"])
                else:
                    recall.prepare(db)
        if refresh_card:
            # Publish committed data only. Re-read under a fresh lock, so a concurrent
            # write in between transactions is also reflected in the offline copy.
            from card import write_card
            from memoir import publish
            try:
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    # Refresh independently: a conflict in the user's editable
                    # notes must not leave a forgotten passage in the other view.
                    failures = []
                    try:
                        card = write_card(db, path.parent)
                    except (OSError, ValueError, sqlite3.Error) as exc:
                        failures.append(str(exc))
                    try:
                        reading_path = publish(db, path.parent)
                    except (OSError, ValueError, sqlite3.Error) as exc:
                        failures.append(str(exc))
                    if failures:
                        raise ValueError(" ".join(failures))
                    card["book"] = reading_path
            except (OSError, ValueError, sqlite3.Error) as exc:
                raise ValueError(f"Offline card update failed. Database changes were committed. "
                                 f"Resolve the file problem and retry card. {exc}") from exc
            if args.command == "card":
                return card
        if (args.command == "forget" or (studio_request is not None and studio_op in {"delete", "undo", "removeLetter", "profileClear", "profilePut"})) and db.execute("PRAGMA journal_mode").fetchone()[0] == "wal":
            # Existing archives may have been opened in WAL mode by the owner.
            # Remove older frames after publishing the deletion to the card.
            busy = db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone()[0]
            if busy:
                raise ValueError("The entry was removed. Close other archive readers and retry forget to clear the SQLite write-ahead log.")
        if args.command == "status" and studio_request is None:
            from profile_location import installed_home
            result["personal_install"] = installed_home() == path.parent
        return result


if __name__ == "__main__":
    os.umask(0o077)
    if sys.flags.isolated:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
    if any(word in sys.argv[1:] for word in ("recall", "source", "cover", "card", "ai-language")):
        from daily_hook import deny_network
        sys.addaudithook(deny_network)
    try:
        print(json.dumps({"version": VERSION, **run()}, ensure_ascii=False))
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
