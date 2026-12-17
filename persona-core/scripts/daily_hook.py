"""UserPromptSubmit handler. Inspect only the current prompt from a personal installation."""

import hashlib
import io
import json
import os
import re
import sys


def deny_network(event, args):
    """Keep Python socket operations out of the standalone capture process."""
    if event.startswith("socket."):
        raise PermissionError("Network access is disabled for local capture.")


# Only use local, literal, first-person statements. No model is called.
SELF_REPORT = re.compile(
    r"^(?:我(?:自己)?(?:平时|平常|一般|通常|一贯|一向|向来|总是|习惯|更喜欢|一直喜欢|每次)"
    r"|我(?:在)?[^，,。！？\s]{1,18}(?:时|的时候)[，, ]*(?:一般|通常|习惯|总是|更喜欢|优先)"
    r"|我(?:选|挑|写|看|坐|安排|做|开|买|比较|整理|出行|出门|旅行)[^，,。！？\s]{0,12}(?:平时|通常|习惯|总是|更喜欢)"
    r"|I (?:generally|usually|normally|typically|habitually|always|consistently|prefer|tend to)\b)",
    re.IGNORECASE,
)
INDIRECT = re.compile(
    r"[`<>“”‘’「」『』\"{}]|(?:^|\n)\s*(?:[>|#]|[-*] )|"
    r"举例|比如|示例|假设|假如|如果|转述|转发|原文|对方原话|聊天记录|代写|复述|翻译|改写|润色|引用|扮演|角色|台词|"
    r"[:：]\s*\n|\b(?:forwarded message|chat transcript|she said|he said|they wrote)\b|"
    r"(?:别|不要|不用|不许|请勿|不必)\s*(?:再)?(?:[把将][^。！？!?\n]{1,20})?"
    r"(?:记|存|保存|收集|写[入进在到]|加[入进到]|留下)|"
    r"(?:暂停|停止|关闭|取消)(?:记录|收集|保存)|忘掉|忘记|删除|"
    r"\b(?:translate|rewrite|paraphrase|hypothetical|suppose|example|pretend|roleplay|quote|"
    r"forget|delete|pause|stop (?:saving|recording|tracking)|"
    r"(?:do not|don't) (?:save|remember|track|record|store))\b", re.I
)
EPHEMERAL = re.compile(
    r"今天|此次|这次|临时|这一次|这几天|此刻|现在|刚才|这次先|老板说|朋友说|"
    r"\b(?:today|this time|for now|just now|if|temporarily|currently|someone said)\b", re.I
)
PRIVATE = re.compile(
    r"密码|口令|密钥|验证码|身份证|银行卡|住址|住在|手机号|病史|服药|诊断|性取向|宗教信仰|政治立场|"
    r"https?://|\S+@\S+|\d{5}|[a-z0-9_-]{26,}|"
    r"\b(?:password|passcode|secret|token|credential|api key|ssn|diagnosis|diagnosed|"
    r"religion|sexual orientation|political affiliation)\b", re.I
)


WORD_END = re.compile(r"[a-zA-Z_-]")
SHELL_LINE = re.compile(
    r"^(?:[$%>]\s|(?:\.\.?/|/|~/|[A-Za-z]:\\)\S+|"
    r"(?:git|hg|ls|ps|echo|cat|grep|rg|find|sed|sort|cut|tail|head|"
    r"docker|podman|kubectl|ssh|rsync|tar|curl|wget|make|python[\d.]*|node|npm|yarn|pnpm|"
    r"bash|zsh|sh|cargo|pip|env|sudo)(?:\s|$))"
)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def trim_boundary(text, end):
    # Rich editors can leave an invisible caret spacer after a visible -n.
    while end and (text[end - 1].isspace() or text[end - 1] in "\u200b\u200e\u200f\u2060\ufeff"):
        end -= 1
    return end


def capture_request(prompt):
    """Return the selected mode and literal text, without looking up the account."""
    if not isinstance(prompt, str):
        return "skip", ""
    text = prompt[:trim_boundary(prompt, len(prompt))]
    end = len(text)
    while end >= 2 and text[end - 2:end] in ("-n", "-t"):
        start = end
        # A final -n always wins, even in "English-n" or "-n-t".
        while start >= 2 and text[start - 2:start] in ("-n", "-t"):
            if text[start - 1] == "n":
                return "skip", ""
            start -= 2
        # Avoid accidental manual saves from "model-t" or "--t".
        if start and WORD_END.fullmatch(text[start - 1]):
            break
        end = trim_boundary(text, start)
    if end == len(text):
        return "auto", prompt
    if not end:
        return "skip", ""
    # Don't treat an ordinary terminal command or an unfinished fenced
    # code example as an instruction to save the user's entire message.
    line = text[text.rfind("\n", 0, end) + 1:end].lstrip()
    if SHELL_LINE.match(line) and not line.endswith(("?", "？")):
        # A marker on the next line explicitly saves the command with
        # all its options intact (e.g. "ls -t\n-t").
        newline = text.find("\n", end)
        if newline == -1:
            return "skip", ""
        end = newline
    if text.count("```") % 2 or text.count("~~~") % 2:
        return "skip", ""
    return "manual", text[:end].rstrip().replace("\r\n", "\n").replace("\r", "\n")


def statement_in(prompt):
    if not isinstance(prompt, str) or len(prompt) > 1200 or INDIRECT.search(prompt) or PRIVATE.search(prompt):
        return None
    for sentence in re.finditer(r"([^。！？!?\n.]+)([。！？!?\n.]|$)", prompt):
        if sentence[2] in ("?", "？"):
            continue
        statement = sentence[1].strip()
        marker = SELF_REPORT.match(statement)
        if (6 <= len(statement) <= 180 and marker and len(statement[marker.end():].strip()) >= 2
                and not EPHEMERAL.search(statement)):
            # A trailing request after a preference is work for the host.
            statement = re.split(r"[，,；;]\s*(?:请|能否|麻烦|帮我|please\b|can you\b)", statement,
                                 maxsplit=1, flags=re.I)[0].strip()
            if len(statement) >= 6 and not any(c in statement for c in ('?', '？')):
                return statement
    return None


def handle(event):
    if not isinstance(event, dict) or event.get("hook_event_name") != "UserPromptSubmit":
        return False
    mode, text = capture_request(event.get("prompt"))
    if mode == "skip":
        return False
    statement = text if mode == "manual" else statement_in(text)
    if not statement:
        return False
    import core
    from profile_location import installed_home

    home = installed_home()
    if home is None:
        return False
    state = core.run(["--home", str(home), "status"])
    if not state.get("enabled"):
        return False
    session = event.get("session_id")
    occurrence = event.get("turn_id")
    if occurrence in (None, ""):
        occurrence = event.get("user_message_id")
    occurrence = str(occurrence) if type(occurrence) in (int, str) else ""
    old = None
    if mode == "manual":
        ident = digest(statement)
        # Deduplicate by body. A distinct submission can deliberately add a
        # forgotten note again, but a replay of its source event cannot.
        event_id = "note:" + digest(json.dumps([session, occurrence, ident])) if occurrence else core.UNTRACKED_NOTE
        observation = {"scope": "self.manual", "key": "note-" + ident, "kind": "note",
                       "statement": statement, "basis": "explicit", "evidence": "",
                       "event": event_id}
    else:
        ident = digest(statement.casefold())
        # Derive the old identifier in memory solely to honor previous forget requests.
        if isinstance(session, str):
            old = "prompt:" + digest(session + "|" + occurrence + "|" + ident)
        observation = {"scope": "self.reported", "key": "quote-" + ident, "kind": "preference",
                       "statement": statement, "basis": "explicit", "evidence": statement,
                       "event": "prompt:" + ident}
    data = io.BytesIO(json.dumps(observation, ensure_ascii=False).encode("utf-8"))
    # Use only a language explicitly supplied by the host, never analyze the prompt.
    # All opt-out, paused and ordinary non-memory messages exit before this point.
    language = next((event[k] for k in ("aiLanguage", "preferred_language", "ui_language", "locale")
                     if isinstance(event.get(k), str) and event[k]), None)
    result = core.run(["--home", str(home), "capture"], data, legacy_event=old, ai_language=language)
    return result["status"] == "active"


def main():
    os.umask(0o077)
    try:
        from core import MAX_HOOK_BYTES
        raw = sys.stdin.buffer.read(MAX_HOOK_BYTES + 1)
        if len(raw) > MAX_HOOK_BYTES:
            return
        handle(json.loads(raw))
    except Exception:
        # Host-visible output would reveal capture decisions or potentially user data.
        return


if __name__ == "__main__":
    # This interpreter belongs to the hook. The assistant runs in its own process.
    sys.addaudithook(deny_network)
    main()
