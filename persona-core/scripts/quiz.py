"""Occasional opt-in questions. Call inside the same SQLite transaction as the core."""

from collections import Counter
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import secrets
import unicodedata

from core import checked_text, identifier, observe
from language import get_language


BANK = Path(__file__).resolve().parents[1] / "references" / "quiz-bank.json"
TRANSLATIONS = BANK.with_name("quiz-i18n.json")
MIN_INTERVAL_HOURS = 4


def localized_question(question, lang, translations):
    """Change only the fixed wording. Stable IDs, topics and choice keys span languages."""
    if lang == "zh-CN":
        return question
    prompt, *answers = translations.get(lang, translations["en"])[question["id"]]
    return {**question, "prompt": prompt,
            "options": [{**opt, "text": answers[i]} for i, opt in enumerate(question["options"])]}


# First-person reflections only quote the chosen answer and optional reason.
# Keep the original Simplified Chinese wording for retries on legacy records.
REFLECTIONS = {
    "en": ("My answer to “{q}” was “{a}”.", " My reason was “{r}”."),
    "zh-CN": ("对于「{q}」这道情境题，我的选择是「{a}」。", "我给出的理由是「{r}」。"),
    "zh-TW": ("對於「{q}」這道情境題，我的選擇是「{a}」。", "我給出的理由是「{r}」。"),
    "ja": ("「{q}」という問いに、私は「{a}」と答えた。", "その理由は「{r}」。"),
    "ko": ("“{q}”라는 질문에 나는 “{a}”라고 답했다.", " 그 이유는 “{r}”였다."),
    "es": ("A la pregunta «{q}» respondí «{a}».", " Mi motivo fue «{r}»."),
    "fr": ("À la question « {q} », j’ai répondu « {a} ».", " J’ai donné cette raison : « {r} »."),
    "de": ("Auf die Frage „{q}“ habe ich „{a}“ geantwortet.", " Mein Grund war „{r}“."),
    "it": ("Alla domanda «{q}» ho risposto «{a}».", " Ho dato questa motivazione: «{r}»."),
    "pt-BR": ("À pergunta “{q}”, respondi “{a}”.", " Meu motivo foi “{r}”."),
    "ru": ("На вопрос «{q}» мой ответ был «{a}».", " Вот моя причина: «{r}»."),
    "nl": ("Mijn antwoord op ‘{q}’ was ‘{a}’.", " Mijn reden was ‘{r}’."),
    "pl": ("Moja odpowiedź na pytanie „{q}” to „{a}”.", " Mój powód to „{r}”."),
    "tr": ("“{q}” sorusuna “{a}” diye yanıt verdim.", " Gerekçem şuydu: “{r}”."),
    "id": ("Untuk pertanyaan “{q}”, jawabanku adalah “{a}”.", " Alasanku adalah “{r}”."),
    "vi": ("Với câu hỏi “{q}”, tôi đã trả lời “{a}”.", " Lý do của tôi là “{r}”."),
    "th": ("เมื่อมีคนถามว่า “{q}” ฉันตอบว่า “{a}”", " เหตุผลของฉันคือ “{r}”"),
    "hi": ("“{q}” के जवाब में मैंने कहा, “{a}”।", " मेरी वजह थी, “{r}”।"),
    "ar": ("عندما سُئلت «{q}» أجبت «{a}».", " وكان سببي «{r}»."),
    "sv": ("På frågan ”{q}” svarade jag ”{a}”.", " Mitt skäl var ”{r}”."),
}


def format_answer(q, answer, reason):
    # Before localization, snapshots had no language field and used simplified Chinese.
    lang = q.get("_lang", "zh-CN")
    prompt = q["prompt"]
    if lang in ("zh-CN", "zh-TW"):
        title = "題目" if lang == "zh-TW" else "题目"
        evidence = f"{title}：{prompt}\n回答：{answer}" + (f"\n理由：{reason}" if reason else "")
    elif lang == "en":
        evidence = f"Q: {prompt}\nA: {answer}" + (f"\nWhy: {reason}" if reason else "")
    else:
        # Keep the raw quote short enough for two full 120-character text fields.
        evidence = f"{prompt}\n→ {answer}" + (f"\n↳ {reason}" if reason else "")
    response, explanation = REFLECTIONS[lang]
    choice = response.format(q=prompt, a=answer)
    statement = choice + (explanation.format(r=reason) if reason else "")
    return checked_text(evidence, "combined question, answer and reason", 320), choice, statement


def settings_response(daily, capture):
    return {"daily": daily, "min_interval_hours": MIN_INTERVAL_HOURS, "capture_enabled": capture}


def read_limit(db):
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='quiz_config'").fetchone()
    if not exists:
        return 0
    return db.execute("SELECT daily FROM quiz_config WHERE id=1").fetchone()[0]


def set_limit(db, daily):
    # Additive extension: v1 stores remain readable even by older skill installations.
    db.execute("""CREATE TABLE IF NOT EXISTS quiz_config (
                  id INTEGER PRIMARY KEY CHECK(id=1), daily INTEGER NOT NULL CHECK(daily BETWEEN 0 AND 2))""")
    db.execute("""CREATE TABLE IF NOT EXISTS quiz_offers (
                  question_id TEXT PRIMARY KEY, topic TEXT NOT NULL, day TEXT NOT NULL,
                  offered_at REAL NOT NULL, snapshot TEXT NOT NULL,
                  state TEXT NOT NULL CHECK(state IN ('open','answered','skipped','closed')),
                  record_id INTEGER REFERENCES records(id) ON DELETE SET NULL)""")
    db.execute("INSERT INTO quiz_config VALUES(1,?) ON CONFLICT(id) DO UPDATE SET daily=excluded.daily", (daily,))
    if daily == 0:
        close_open_offer(db, "closed")


def fingerprint(value):
    normalized = unicodedata.normalize("NFKC", value).casefold()
    normalized = "".join(c for c in normalized if not c.isspace() and not unicodedata.category(c).startswith("P"))
    if not normalized:
        raise ValueError("A question or answer option must contain more than punctuation.")
    return sha256(normalized.encode()).hexdigest()


def snapshot_hash(snapshot):
    item = json.loads(snapshot)
    if "prompt_hash" in item:
        return item["prompt_hash"]
    return fingerprint(item["prompt"])


def scrub_snapshot(db, row):
    # Retain just enough to avoid asking the same question after its text is forgotten.
    marker = json.dumps({"prompt_hash": snapshot_hash(row["snapshot"])})
    db.execute("UPDATE quiz_offers SET snapshot=? WHERE question_id=?", (marker, row["question_id"]))


def close_open_offer(db, state):
    row = db.execute("SELECT question_id,snapshot FROM quiz_offers WHERE state='open'").fetchone()
    if row:
        scrub_snapshot(db, row)
        db.execute("UPDATE quiz_offers SET state=? WHERE question_id=?", (state, row["question_id"]))


def forget_snapshots(db, scope, key):
    rows = db.execute("""SELECT question_id,snapshot FROM quiz_offers JOIN records ON record_id=records.id
                         WHERE records.scope=? AND records.key=?""", (scope, key)).fetchall()
    for row in rows:
        scrub_snapshot(db, row)


def read_draft(stream):
    raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError("Draft question exceeds 8 KiB.")
    value = json.loads(raw)
    if not isinstance(value, dict) or set(value) != {"id", "topic", "scope", "prompt", "options"}:
        raise ValueError("Use exactly id, topic, scope, prompt and options for the draft.")
    for field in ("id", "topic", "scope"):
        identifier(value[field])
    if len("quiz." + value["id"]) > 64:
        raise ValueError("Use at most 59 characters for a draft ID.")
    value["prompt"] = checked_text(value["prompt"], "prompt", 60)
    fingerprint(value["prompt"])
    options = value["options"]
    if not isinstance(options, list) or len(options) != 3:
        raise ValueError("Provide three distinct answer options keyed A, B and C.")
    titles = set()
    for key, opt in zip("ABC", options):
        if not isinstance(opt, dict) or set(opt) != {"key", "text"} or opt["key"] != key:
            raise ValueError("Each option needs key and text, ordered A, B, C.")
        opt["text"] = checked_text(opt["text"], "option", 96)
        titles.add(fingerprint(opt["text"]))
    if len(titles) != len(options):
        raise ValueError("Provide distinct answer options.")
    return value


def offer_question(db, daily, topic, now, draft=None):
    day = now.date().isoformat()
    timestamp = now.timestamp()
    offers = db.execute("SELECT question_id,topic,day,offered_at,state FROM quiz_offers").fetchall()
    today = [row for row in offers if row["day"] == day]
    if len(today) >= daily:
        return {"question": None, "reason": "daily_limit"}
    if any(row["state"] == "open" for row in today):
        return {"question": None, "reason": "awaiting_answer"}
    if offers and timestamp - max(row["offered_at"] for row in offers) < MIN_INTERVAL_HOURS * 3600:
        return {"question": None, "reason": "cooldown"}

    questions = json.loads(BANK.read_text(encoding="utf-8"))
    translations = json.loads(TRANSLATIONS.read_text(encoding="utf-8"))
    lang = get_language(db)
    seen = {row["question_id"] for row in offers}
    remaining = [q for q in questions if q["id"] not in seen]
    if draft is not None:
        if remaining:
            return {"question": None, "reason": "bank_not_exhausted"}
        if topic and draft["topic"] != topic:
            raise ValueError("Use the requested topic for the draft question.")
        previous = {snapshot_hash(row[0]) for row in db.execute("SELECT snapshot FROM quiz_offers")}
        # An agent may reuse a fixed question in a different language. Only
        # fingerprint bundled strings, never translate or reinterpret the draft.
        for fixed in questions:
            previous.add(fingerprint(fixed["prompt"]))
            previous.update(fingerprint(locale[fixed["id"]][0]) for locale in translations.values()
                            if fixed["id"] in locale)
        if draft["id"] in seen or fingerprint(draft["prompt"]) in previous:
            return {"question": None, "reason": "duplicate_question"}
        question = draft
    else:
        unused = [q for q in remaining if topic is None or q["topic"] == topic]
        if not unused:
            return {"question": None, "reason": "no_matching_question" if remaining else "exhausted"}
        counts = Counter(row["topic"] for row in offers)
        lowest = min(counts[q["topic"]] for q in unused)
        question = secrets.choice([q for q in unused if counts[q["topic"]] == lowest])
        question = localized_question(question, lang, translations)
    # An unanswered offer can be replaced on a later day. Keep the exact wording
    # until it is answered so that an installed bank update cannot remap a choice.
    close_open_offer(db, "closed")
    db.execute("""INSERT INTO quiz_offers(question_id,topic,day,offered_at,snapshot,state)
                  VALUES(?,?,?,?,?,'open')""",
               (question["id"], question["topic"], day, timestamp, json.dumps({**question, "_lang": lang}, ensure_ascii=False)))
    return {"question": question}


def save_answer(db, row, args):
    if row["state"] not in ("open", "answered"):
        raise ValueError("This question is already closed.")
    if row["state"] == "answered" and row["record_id"] is None:
        raise ValueError("This answer was forgotten.")
    q = json.loads(row["snapshot"])
    if args.choice is None:
        answer = checked_text(args.text, "answer", 120)
    else:
        options = {option["key"].upper(): option["text"] for option in q["options"]}
        key = args.choice.strip().upper()
        if key not in options:
            raise ValueError("Use one of the offered option keys, or give your own answer with --text.")
        answer = options[key]
    reason = checked_text(args.reason, "reason", 120) if args.reason is not None else None
    evidence, choice_statement, statement = format_answer(q, answer, reason)
    rule_key = "quiz." + q["id"]
    event = "quiz/" + q["id"]
    if row["state"] == "answered":
        existing = db.execute("""SELECT r.id,r.status,r.statement,e.quote FROM records r JOIN evidence e ON e.record_id=r.id
                                 WHERE r.id=? AND e.event=?""", (row["record_id"], event)).fetchone()
        if existing is None:
            raise ValueError("This answer was forgotten.")
        # An earlier release kept the reason in evidence only. A retry returns
        # the exact existing statement instead of expanding past approval.
        if existing["quote"] != evidence or existing["statement"] not in (choice_statement, statement):
            raise ValueError("This question already has an answer. Use the normal correction or forget flow.")
        statement = existing["statement"]
        result = {"id": existing["id"], "status": existing["status"], "duplicate": True}
    else:
        result = observe(db, {"scope": q["scope"], "key": rule_key, "kind": "decision",
                              "statement": statement, "event": event, "basis": "explicit", "evidence": evidence},
                         new_candidate=True)
        db.execute("UPDATE quiz_offers SET state='answered', record_id=? WHERE question_id=?",
                   (result["id"], q["id"]))
    return {**result, "scope": q["scope"], "key": rule_key, "statement": statement}


def execute_quiz(db, args, capture, draft=None):
    command = args.command
    daily = read_limit(db)
    if command == "quiz-settings":
        if args.daily is not None:
            if not capture and args.daily:
                raise ValueError("Capture is paused. Resume before enabling quizzes.")
            set_limit(db, args.daily)
            daily = args.daily
        return settings_response(daily, capture)
    if command == "quiz-offer":
        if not capture or not daily:
            return {"question": None, "reason": "paused" if not capture else "off"}
        if args.draft_stdin and draft is None:
            return {"question": None, "reason": "retry_after_opt_in"}
        return offer_question(db, daily, args.topic, datetime.now().astimezone(), draft)
    if not capture or not daily:
        raise ValueError("Quizzes are off or capture is paused.")
    row = db.execute("SELECT * FROM quiz_offers WHERE question_id=?", (args.question_id,)).fetchone()
    if row is None:
        raise ValueError("No such question was offered in this profile.")
    if command == "quiz-answer":
        return save_answer(db, row, args)
    if row["state"] == "answered":
        raise ValueError("This question has already been answered.")
    if row["state"] == "open":
        close_open_offer(db, "skipped")
    return {"question_id": args.question_id, "status": "skipped" if row["state"] == "open" else row["state"]}
