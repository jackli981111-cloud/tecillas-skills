"""Resolve the local display language. Never infer a language from a user's writing."""
import re

LANGUAGES = ("en", "zh-CN", "zh-TW", "ja", "ko", "es", "fr", "de", "it", "pt-BR",
             "ru", "nl", "pl", "tr", "id", "vi", "th", "hi", "ar", "sv")
DEFAULT = "en"


def normalize(tag):
    """Match ordinary language, script and region tags. Persist only an allowlisted code."""
    if not isinstance(tag, str) or len(tag) > 64:
        return None
    tag = tag.strip().replace("_", "-").lower()
    if not re.fullmatch(r"[a-z]{2,3}(?:-[a-z0-9]{1,8})*", tag, re.ASCII):
        return None
    primary, *parts = tag.split("-")
    if primary == "zh":
        traditional = "hant" in parts or ("hans" not in parts and any(x in parts for x in ("tw", "mo", "hk")))
        return "zh-TW" if traditional else "zh-CN"
    code = {"pt": "pt-BR", "in": "id"}.get(primary, primary)
    return code if code in LANGUAGES else None


def _read(db, slot):
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='book_language'").fetchone():
        row = db.execute("SELECT code FROM book_language WHERE id=?", (slot,)).fetchone()
        if row and row[0] in LANGUAGES:
            return row[0]
    return None


def _write(db, slot, code):
    # One local preference and one current AI language. No history, host identity or prompt.
    db.execute("CREATE TABLE IF NOT EXISTS book_language (id INTEGER PRIMARY KEY CHECK(id IN (1,2)), code TEXT NOT NULL)")
    db.execute("INSERT OR REPLACE INTO book_language(id,code) VALUES(?,?)", (slot, code))


def preference(db):
    return _read(db, 1) or "auto"


def get_language(db):
    return _read(db, 1) or _read(db, 2) or DEFAULT


def update_ai_language(db, tag):
    """Return whether the effective language changed. Ignore unusable host metadata."""
    code = normalize(tag)
    if not code or code == _read(db, 2):
        return False
    before = get_language(db)
    _write(db, 2, code)
    return get_language(db) != before


def set_language(db, code):
    if code == "auto":
        if _read(db, 1):
            db.execute("DELETE FROM book_language WHERE id=1")
    elif isinstance(code, str) and code in LANGUAGES:
        _write(db, 1, code)
    else:
        raise ValueError("Unsupported display language.")
    return {"language": get_language(db), "languagePreference": preference(db)}
