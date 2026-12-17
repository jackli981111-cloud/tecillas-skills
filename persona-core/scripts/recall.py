"""Two local lookups: token -> record, then record -> approved evidence.

The index is disposable. It shares the record's SQLite transaction, contains no
second copy of the text and records neither searches nor conversation identifiers.
"""
from collections import defaultdict
from hashlib import blake2b
import math
import re
import unicodedata

PAGE = 2048
MAX_QUERY = 256
PREVIEW = 176
HAN = r"\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002ffff"
WORD = r"[^\W_" + HAN + r"]+"
TOKENS = re.compile(r"([" + HAN + r"]+)|" + WORD + r"(?:[-_‑–－]" + WORD + r")*")
SEPARATORS = re.compile(r"[-_‑–－]")
# Small, explicit equivalence groups. A full literal match outranks an expansion.
GROUPS = (
    ("爸爸", "父亲", "老爸", "dad", "father"),
    ("妈妈", "母亲", "老妈", "mom", "mum", "mother"),
    ("童年", "小时", "儿时", "childhood"),
    ("飞机", "航班", "flight", "flights", "plane"),
    ("火车", "列车", "train", "trains"),
    ("旅行", "旅游", "travel"),
    ("出行", "出门"), ("相册", "影集", "album"),
    ("照片", "相片", "photo", "photos"),
    ("靠窗", "窗边", "window"), ("走道", "过道", "aisle"),
    ("眼罩", "mask"), ("纸船", "纸舟"), ("咖啡", "coffee"),
    ("理由", "原因"), ("项目", "project"),
)
ALIASES = {term: group for group in GROUPS for term in group}
FILLER = re.compile(
    r"能不能|我之前|我当时|我以前|记不记得|还记得|记得|请问|告诉我|帮我|查一下|回忆一下|回顾一下|"
    r"我想找|我想查|我想回忆|我想回顾|我想知道|那时候|那个时候|那天|是谁|多少|我们|原话|"
    r"为什么|是什么|什么时候|怎么|什么|哪[个些里次种天边儿]|如何|关于|有关|提到过|说过|以前|"
    r"之前|当时|曾经|上次|平时|通常|一般|习惯|更喜欢|喜欢|选择|还是|我的|这件事|的事|"
    r"[我的了呢吗]"
)
STOP = set("i me my we a an the of to at in on for from with was were if when where is are "
           "have had has do does did why how what which who would you remember tell about that "
           "and or it used say said usually prefer like".split())


def fingerprint(term):
    # Hashing removes literal words from the index. It is not encryption.
    return blake2b(term.encode("utf-8"), digest_size=16, person=b"tc-recall-v1").digest()


def tokens(text, query=False):
    """Keep code-point offsets into the original, even when case-folding changes length."""
    for match in TOKENS.finditer(text):
        raw = match[0]
        start = match.start()
        if match[1]:
            width = 1 if query and len(raw) == 1 else 2
            for pos in range(len(raw) - width + 1):
                yield raw[pos:pos + width], start + pos
            if not query:
                for pos, ch in enumerate(raw):
                    yield ch, start + pos
        else:
            term = unicodedata.normalize("NFKC", raw).casefold()
            term = SEPARATORS.sub("-", term)
            if len(term) <= 128:
                yield term, start
            if "-" in term:
                for part in term.split("-"):
                    if len(part) <= 128:
                        yield part, start


def indexed(db):
    return db.execute("""SELECT count(*) FROM sqlite_master WHERE type='table'
                         AND name IN ('recall_terms','recall_sources')""").fetchone()[0] == 2


def prepare(db):
    """Idempotent migration. No reading of old conversations or handwritten Markdown."""
    ready = indexed(db)
    db.execute("""CREATE TABLE IF NOT EXISTS recall_sources(
        record_id INTEGER PRIMARY KEY REFERENCES records(id) ON DELETE CASCADE,
        evidence_id INTEGER NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
        total INTEGER NOT NULL CHECK(total>0))""")
    db.execute("""CREATE TABLE IF NOT EXISTS recall_terms(
        token BLOB NOT NULL, record_id INTEGER NOT NULL REFERENCES recall_sources(record_id) ON DELETE CASCADE,
        anchor INTEGER NOT NULL, PRIMARY KEY(token,record_id,anchor)) WITHOUT ROWID""")
    db.execute("CREATE INDEX IF NOT EXISTS recall_by_record ON recall_terms(record_id)")
    db.execute("""CREATE TRIGGER IF NOT EXISTS recall_retire AFTER UPDATE OF status,statement ON records
                  WHEN NEW.status!='active' OR NEW.statement!=OLD.statement
                  BEGIN DELETE FROM recall_sources WHERE record_id=OLD.id; END""")
    if not ready:
        # Incomplete secondary indexes can always be recreated from the retained text.
        db.execute("DELETE FROM recall_terms")
        db.execute("DELETE FROM recall_sources")
    db.execute("""DELETE FROM recall_sources WHERE NOT EXISTS(
                  SELECT 1 FROM records WHERE id=record_id AND status='active')""")
    # An older client may have added evidence or confirmed a record since installation.
    missing = db.execute("""SELECT r.id FROM records r LEFT JOIN recall_sources s ON r.id=s.record_id
        WHERE r.status='active' AND (s.record_id IS NULL OR s.evidence_id !=
        (SELECT max(id) FROM evidence WHERE record_id=r.id))""").fetchall()
    for row in missing:
        refresh(db, row[0])


def postings(record, text, summary):
    # One anchor per term per page. A later, more specific passage can outrank
    # the introduction of a long note even when both use the same words.
    for content, is_summary in ((text, False), (summary, True)):
        if not content:
            continue
        for base in range(0, len(content), PAGE):
            seen = set()
            section = content[base:base + PAGE + 128]
            for term, pos in tokens(section):
                if pos >= PAGE or term in seen:
                    continue
                seen.add(term)
                yield fingerprint(term), record, (-1 if is_summary else base + pos)


def refresh(db, record):
    row = db.execute("""SELECT r.statement,e.id,e.quote FROM records r JOIN evidence e ON e.record_id=r.id
                        WHERE r.id=? AND r.status='active' ORDER BY e.id DESC LIMIT 1""", (record,)).fetchone()
    if not row:
        return
    statement, evidence, quote = row
    text = quote or statement
    db.execute("DELETE FROM recall_sources WHERE record_id=?", (record,))
    db.execute("INSERT INTO recall_sources VALUES(?,?,?)", (record, evidence, len(text)))
    db.executemany("INSERT OR IGNORE INTO recall_terms VALUES(?,?,?)",
                   postings(record, text, statement if statement != text else None))


def interpret(query):
    """Extract useful clues; keep compound identifiers intact for precise lookups."""
    raw = unicodedata.normalize("NFKC", query).strip().casefold()
    groups = []
    for word in TOKENS.finditer(raw):
        if word[1]:
            for phrase in FILLER.split(word[0]):
                if len(phrase) >= 2 or (len(phrase) == 1 and len(raw) == 1):
                    groups.append(set(t for t, _ in tokens(phrase, query=True)))
        else:
            term = SEPARATORS.sub("-", word[0])
            if term not in STOP and len(term) <= 128:
                groups.append({term})
    return groups


def locate(db, groups, limit):
    """Only visit matching postings. No scan or deserialization of the archive's text."""
    total = db.execute("SELECT count(*) FROM recall_sources").fetchone()[0]
    matches = defaultdict(dict)
    terms = set().union(*groups)
    for term in sorted(terms):
        variants = {fingerprint(t): (1.0 if t == term else 0.72) for t in ALIASES.get(term, (term,))}
        sql = "SELECT record_id,anchor,token FROM recall_terms WHERE token IN (" + ",".join("?" * len(variants)) + ")"
        rows = db.execute(sql, tuple(variants)).fetchall()
        weight = 1.0 + math.log((total + 1) / (len({r[0] for r in rows}) + 1))
        if any(c.isdigit() for c in term):
            weight *= 2
        for record, position, token in rows:
            score = weight * variants[token]
            found = matches[record]
            if term not in found:
                found[term] = [score, []]
            found[term][0] = max(score, found[term][0])
            if position >= 0:
                found[term][1].append((position, score))
    ranked = []
    ids = {term for term in terms if any(ch.isdigit() for ch in term)}
    for record, found in matches.items():
        if not ids.issubset(found):
            continue
        # "北海 灯塔" should not also return every record containing only "北海".
        if len(groups) > 1 and any(not group.intersection(found) for group in groups):
            continue
        score = sum(hit[0] for hit in found.values())
        anchors = sorted(hit for _, locations in found.values() for hit in locations)
        if anchors:
            # Linear sliding window over offsets. Do not load the full note to
            # choose the fragment with the most nearby matching clues.
            left = 0
            best = current = 0
            anchor = anchors[0][0]
            for pos, value in anchors:
                current += value
                while pos - anchors[left][0] > PREVIEW // 2:
                    current -= anchors[left][1]
                    left += 1
                if current > best + 1e-9:
                    best = current
                    anchor = anchors[left][0]
            score += best * 0.2
        else:
            anchor = -1
        ranked.append((score, record, anchor))
    if not ranked:
        return []
    # Don't fill an otherwise short list with weak incidental matches.
    floor = max(x[0] for x in ranked) * 0.45
    return sorted((item for item in ranked if item[0] >= floor), reverse=True)[:limit]


# Resolve pointers inside the same read transaction as candidate selection.
# Always recheck active status, evidence ownership and source identity on expansion.
LINK = """ FROM recall_sources s
           JOIN records r ON r.id=s.record_id AND r.status='active'
           JOIN evidence e ON e.id=s.evidence_id AND e.record_id=r.id
           WHERE s.record_id=?"""
TEXT = "CASE WHEN e.quote='' THEN r.statement ELSE e.quote END"


def search(db, query, limit=5):
    if not isinstance(query, str) or len(query.strip()) > MAX_QUERY or not query.strip():
        return {"error": "invalid"}
    if type(limit) is not int or not 1 <= limit <= 10:
        return {"error": "invalid"}
    if not indexed(db):
        return {"error": "unindexed"}
    results = []
    number = re.fullmatch(r"[#＃]([1-9][0-9]{0,17})", query.strip())
    if number:
        selected = [(1, int(number[1]), 0)]
    else:
        groups = interpret(query)
        selected = locate(db, groups, limit) if groups else []
    for _, record, anchor in selected:
        start = max(0, anchor - PREVIEW // 3)
        field = TEXT if anchor >= 0 else "r.statement"
        row = db.execute(f"SELECT r.kind,r.scope,s.total,substr({field},?,?)" + LINK,
                         (start + 1, PREVIEW + 1, record)).fetchone()
        if not row:
            continue
        kind, scope, total, excerpt = row
        origin = {"self.manual": "manual", "self.reported": "automatic"}.get(scope, "confirmed")
        snippet = ("…" if start else "") + excerpt[:PREVIEW] + ("…" if len(excerpt) > PREVIEW else "")
        results.append({"id": record, "kind": kind, "snippet": snippet, "source": origin,
                        "offset": max(0, anchor) // PAGE * PAGE, "total": total})
    return {"results": results}


def source(db, record, offset=0):
    if type(record) is not int or not 1 <= record < 2**63 or type(offset) is not int or not 0 <= offset < 2**31:
        return {"error": "invalid"}
    if not indexed(db):
        return {"error": "unindexed"}
    row = db.execute(f"SELECT s.total,substr({TEXT},?,?)" + LINK, (offset + 1, PAGE, record)).fetchone()
    if not row or offset >= row[0]:
        return {"error": "missing"}
    total, page = row
    end = offset + len(page)
    return {"id": record, "offset": offset, "total": total, "text": page,
            "next_offset": end if end < total else None}
