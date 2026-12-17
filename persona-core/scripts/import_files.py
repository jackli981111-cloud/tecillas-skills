"""Offline, in-memory preview of a file deliberately picked by the owner.

Only literal text and source dates leave this module. Nothing is persisted here.
A source date labels the message or post, never the event in the story.
"""

from datetime import date, datetime, timezone
import io
import json
import re
import struct
import xml.etree.ElementTree as ET
import zipfile
import zlib

from daily_hook import INDIRECT, PRIVATE, capture_request
from memoir import TASK, TECH, VOICE

MIB = 1024 * 1024
MAX_FILE = 32 * MIB
MAX_PREVIEW = 4 * MIB
MAX_ROWS = 5000
MAX_TEXT = 32768
OWN = frozenset(("user", "human", "owner", "self", "me", "我", "本人", "用户"))
AMBIGUOUS = frozenset(("you", "你"))
OTHER = frozenset(("assistant", "ai", "bot", "system", "tool", "model", "developer", "chatgpt",
                   "claude", "gemini", "gpt", "deepseek", "grok", "qwen", "muse", "kimi",
                   "other", "助手", "助理", "机器人", "豆包", "系统", "对方", "朋友", "他人",
                   "其他人", "模型", "客服"))
LABELS = OWN | AMBIGUOUS | OTHER
DAY = r"(\d{4})[-/.年](\d{1,2})[-/.月](\d{1,2})日?"
STAMP = re.compile(r"^\[?" + DAY + r"(?:[ T]\d\d?:\d\d(?::\d\d)?)?\]?(?:\s*(?:-\s*)?|$)")
LABEL = re.compile(r"^(?:#{1,6}\s+)?(?:\*\*)?([^:\n：*]{1,48}?)(?:\*\*)?\s*[:：](?:\*\*)?\s*(.*)$")
ROLE_HEADING = re.compile(r"^(?:#{1,6}\s+|\*\*)([^*]{1,28}?)(?:\*\*)?$")
QUOTE = re.compile(r"(?:\b(?:rt|via|from)\s*[@:]|//@|^(?:--|>{1,3})|"
                   r"(?:[他她您你]|朋友|同事|老板|父亲|母亲|爸|妈|对方)(?:当时|曾经|曾)?说|"
                   r"\b(?:he|she|they|someone)\s+(?:says?|said|wrote|told)\b)", re.I | re.M)
POST_FIELDS = ("text", "post", "full_text", "content", "body", "caption", "message",
               "description", "contentDesc", "content_desc", "正文")
DATE_FIELDS = ("create_time", "created_at", "timestamp", "creation_timestamp", "date",
               "posted_at", "createTime", "createdAt", "发布时间")
LARGE = "待核对的内容较多，请拆成较小的文件分批导入。"


def _date(value):
    """Keep the recorded offset's day; only epoch values are interpreted in UTC."""
    try:
        if isinstance(value, str):
            match = re.match(DAY + r"(?=$|[ T])", value.strip())
            if match:
                return date(*map(int, match.groups())).isoformat()
            if not re.fullmatch(r"\d{10}(?:\d{3})?", value):
                return ""
            value = int(value)
        if type(value) in (int, float) and value > 0:
            if value > 10**11:
                value /= 1000
            return datetime.fromtimestamp(value, timezone.utc).date().isoformat()
    except (ValueError, OSError, OverflowError):
        pass
    return ""


def _decode(data):
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    text = data.decode(encoding)
    if "\x00" in text:
        raise ValueError("文件不像普通文本，请另存为 UTF-8。")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _warning(text, owned, suspect):
    # Limit long unbroken runs passed to existing regular expressions.
    if any(PRIVATE.search(text[i:i+640]) for i in range(0, len(text), 512)):
        return "可能含有私人信息，请先核对。"
    if (suspect or INDIRECT.search(text) or QUOTE.search(text)
            or any(_label(line)[0] for line in text.splitlines() if ":" in line or "：" in line)):
        return "可能是引用、转述或示例，请核对。"
    if not owned:
        return "作者不确定，请确认是自己写的。"
    if TASK.search(text) or TECH.search(text) or "?" in text or "？" in text or not VOICE.search(text):
        return "可能是临时任务或非自述，请核对。"
    return ""


def _veto(text):
    return "-n" in text and any(
        "-n" in line and capture_request(line)[0] == "skip" for line in text.splitlines())


class _Preview:
    def __init__(self):
        self.items = []
        self.skipped = self.size = 0

    def add(self, text, origin, day="", *, owned=False, suspect=False):
        if not isinstance(text, str):
            self.skipped += 1
            return
        text = text.strip().replace("\r\n", "\n").replace("\r", "\n")
        if not text or _veto(text):
            self.skipped += 1
            return
        if len(text) > MAX_TEXT:
            raise ValueError("有一条文字超过 32,768 个字符，请分段后再试。")
        mode, text = capture_request(text)
        if mode == "skip" or any(ord(c) < 32 and c not in "\n\t" for c in text):
            self.skipped += 1
            return
        self.size += len(text.encode("utf-8"))
        if len(self.items) >= MAX_ROWS or self.size > MAX_PREVIEW:
            raise ValueError(LARGE)
        warning = _warning(text, owned, suspect)
        self.items.append({"text": text, "source_date": day, "origin": origin,
                           "selected": not warning, "warning": warning})


def _label(line):
    """Return a speaker, not a person's identity inferred from a first-person sentence."""
    line = line.strip()
    stamp = STAMP.match(line)
    if stamp:
        line = line[stamp.end():]
    match = LABEL.fullmatch(line) or ROLE_HEADING.fullmatch(line)
    if match:
        speaker = re.sub(r"(?:\s+said|\s*(?:说|回答))$", "", match[1].casefold().strip())
        body = match[2] if len(match.groups()) > 1 else ""
        return speaker, body, _date("-".join(stamp.groups())) if stamp else ""
    return "", "", ""


def _plain(text, preview, kind):
    # An unlabelled document is never treated as proof of authorship.
    if text.count("\n") > 200000:
        raise ValueError(LARGE)
    # In an exported multi-paragraph message a stand-alone veto follows a
    # blank line. Keep it on the preceding paragraph before splitting.
    text = re.sub(r"\n(?:[ \t]*\n)+", "\n\n", text)
    text = re.sub(r"\n\n(?=[ \t]*-[nt](?:\s|-[nt]|$))", "\n", text)
    lines = text.split("\n")
    chat = any(_label(line)[0] in LABELS for line in lines)
    if not chat:
        day = ""
        for index, p in enumerate(re.split(r"\n[ \t]*\n+", text), 1):
            if not p.strip():
                continue
            first, _, rest = p.strip().partition("\n")
            match = re.fullmatch(r"(?:#{1,6}\s+)?" + DAY, first.strip())
            if match:
                day = _date("-".join(match.groups()))
                if not rest:
                    continue
                p = rest
            preview.add(p, f"{kind} · 段落 {index}", day)
        return

    speaker, day, body = "", "", []

    def emit():
        if not any(s.strip() for s in body):
            return
        if speaker not in OWN and speaker not in AMBIGUOUS:
            preview.skipped += 1
        else:
            # An unknown label can be another speaker or a continuation of this
            # turn. Apply the veto to the whole turn before dropping that tail.
            if any(_veto(line) for line in body):
                preview.skipped += 1
                return
            end = next((i for i in range(1, len(body)) if _label(body[i])[0]), len(body))
            if end < len(body):
                preview.skipped += 1
            preview.add("\n".join(body[:end]), f"聊天 · 第 {start} 行", day, owned=speaker in OWN)

    start = 1
    for number, line in enumerate(lines, 1):
        tag, content, stamp = _label(line)
        if tag in LABELS:
            emit()
            start, speaker, day, body = number, tag, stamp, [content]
        else:
            body.append(line)
    emit()


def _text(obj, fields):
    for field in fields:
        value = obj.get(field)
        if isinstance(value, str) and value.strip():
            return value
        if isinstance(value, dict):
            if value.get("content_type") not in ("text", "multimodal_text"):
                continue
            value = value.get("parts")
        if isinstance(value, list):
            parts = []
            for part in value:
                if isinstance(part, str):
                    parts.append(part)
                elif (isinstance(part, dict) and part.get("type") in ("text", "input_text")
                      and isinstance(part.get("text"), str)):
                    parts.append(part["text"])
            if parts:
                return "\n".join(parts)
    return ""


def _record(obj, preview, origin, chat):
    if not isinstance(obj, dict):
        preview.skipped += 1
        return
    meta = obj.get("metadata")
    if isinstance(meta, dict) and (meta.get("is_visually_hidden_from_conversation") or
                                   meta.get("is_user_system_message")):
        preview.skipped += 1
        return
    roles = []
    for key in ("role", "sender", "author", "from", "sender_name"):
        field = obj.get(key)
        if isinstance(field, dict):
            field = field.get("role")
        if isinstance(field, str):
            roles.append(field.casefold().strip())
    flags = [obj.get(k) for k in ("is_self", "is_me", "from_me", "mine", "isSelf", "isMine")]
    owner = any(flag is True for flag in flags) or bool(roles and all(r in OWN for r in roles))
    if (any(flag is False for flag in flags) or any(r in OTHER for r in roles)
            or (chat and not owner and not any(r in OWN or r in AMBIGUOUS for r in roles))):
        preview.skipped += 1
        return
    suspect = any(obj.get(k) for k in ("quoted_status", "is_quote_status", "retweeted_status",
                                       "is_retweet", "forwarded", "repost", "quoted_text",
                                       "shared_post", "isRepost", "isForward", "retweeted"))
    day = next((_date(obj[k]) for k in DATE_FIELDS if obj.get(k)), "")
    text = _text(obj, ("text", "content", "message") if chat else POST_FIELDS)
    if not chat and not text and isinstance(obj.get("data"), list):
        text = "\n".join(d["post"] for d in obj["data"] if isinstance(d, dict)
                         and isinstance(d.get("post"), str))
    preview.add(text, origin, day, owned=owner, suspect=suspect)


def _lineage(conversation):
    mapping = conversation["mapping"]
    if not isinstance(mapping, dict):
        raise ValueError("这个 ChatGPT 会话的消息结构不完整。")
    current = conversation.get("current_node")
    if not current:
        # A unique leaf is safe only if the graph really is one chain.
        parents = {node.get("parent") for node in mapping.values()
                   if isinstance(node, dict) and isinstance(node.get("parent"), str)}
        leaves = set(mapping) - parents
        if len(leaves) != 1:
            return []
        current, = leaves
    seen, records = set(), []
    while current is not None:
        if not isinstance(current, str) or current in seen or not isinstance(mapping.get(current), dict):
            raise ValueError("无法核实 ChatGPT 会话的当前分支，请重新导出。")
        seen.add(current)
        node = mapping[current]
        if node.get("message"):
            records.append(node["message"])
        current = node.get("parent")
    if not conversation.get("current_node") and len(seen) != len(mapping):
        return []
    records.reverse()
    return records


def _json(text, preview, *, lines=False, chat_only=False):
    if not text.strip():
        raise ValueError("文件中没有 JSON 记录。")
    # Bound expansion of compact JSON structures before allocating the tree.
    if (text.count("{") + text.count("[") > 500000 or text.count(",") > 2000000
            or (lines and text.count("\n") > 200000)):
        raise ValueError(LARGE)
    try:
        data = [json.loads(line) for line in text.splitlines() if line.strip()] if lines else json.loads(text)
    except (ValueError, RecursionError, OverflowError):
        raise ValueError("JSON 内容不完整或层级过深，请检查导出文件。") from None
    if isinstance(data, dict):
        for key in ("conversations", "posts", "statuses", "tweets", "moments", "朋友圈"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            data = [data]
    if not isinstance(data, list):
        raise ValueError("无法识别这个 JSON 文件，请选择聊天记录或个人帖子。")
    recognized = False
    for i, obj in enumerate(data, 1):
        if not isinstance(obj, dict):
            preview.skipped += 1
            continue
        if "mapping" in obj:
            messages, label = _lineage(obj), "ChatGPT"
        elif isinstance(obj.get("chat_messages"), list):
            messages, label = obj["chat_messages"], "Claude"
        elif isinstance(obj.get("messages"), list):
            messages, label = obj["messages"], "聊天"
        elif "role" in obj or ("sender" in obj and not any(
                f in obj for f in ("isSelf", "is_self", "contentDesc"))):
            messages, label = [obj], "聊天"
        else:
            if chat_only:
                preview.skipped += 1
                continue
            if isinstance(obj.get("tweet"), dict):
                obj = obj["tweet"]
            if not any(f in obj for f in POST_FIELDS + ("data",)):
                preview.skipped += 1
                continue
            _record(obj, preview, f"帖子 · 第 {i} 条", False)
            recognized = True
            continue
        recognized = True
        if not messages:
            preview.skipped += 1
        for j, message in enumerate(messages, 1):
            _record(message, preview, f"{label} · 会话 {i} · 第 {j} 条", True)
    if not recognized and data:
        raise ValueError("未找到支持的对话或帖子格式，请检查导出文件。")


def _document(data):
    # Only read the main document, never relationships, links, comments or embedded files.
    xml = _decode(data)
    if "<!DOCTYPE" in xml or "<!ENTITY" in xml:
        raise ValueError("不能导入带有外部声明的文档。")
    parts, lines, deleted = [], [], 0
    for event, element in ET.iterparse(io.StringIO(xml), events=("start", "end")):
        local = element.tag.rpartition("}")[2]
        if event == "start":
            if local in ("del", "moveFrom"):
                deleted += 1
            continue
        if local in ("del", "moveFrom"):
            deleted -= 1
        elif not deleted:
            if local == "t":
                parts.append(element.text or "")
            elif local in ("br", "cr", "tab"):
                parts.append("\t" if local == "tab" else "\n")
            elif local == "p":
                lines.append("".join(parts))
                parts = []
        element.clear()
    return "\n\n".join(lines)


def _archive(data, preview, docx):
    # Inspect only the known payload(s) in memory. Do not unpack directory entries.
    if data.count(b"PK\x01\x02") > 10000:
        raise ValueError("压缩包内文件过多，请单独选择 conversations.json。")
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        selected = []
        total = 0
        for entry in archive.infolist():
            name = entry.filename
            if docx:
                if name != "word/document.xml":
                    continue
            elif not re.fullmatch(r"conversations(?:[-_]\d+)?\.json", name.split("/")[-1], re.I):
                continue
            if (name.startswith("/") or ".." in name.split("/") or "\\" in name
                    or entry.flag_bits & 1 or (entry.external_attr >> 16) & 0o170000 == 0o120000
                    or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
                raise ValueError("压缩包内的记录需为普通未加密的文件。")
            total += entry.file_size
            if total > MAX_FILE or entry.file_size > max(MIB, 250 * entry.compress_size):
                raise ValueError("解压后的内容过大，请分批选择文件。")
            selected.append(entry)
        if docx and len(selected) != 1:
            raise ValueError("没有找到唯一的 Word 正文。")
        if not selected:
            raise ValueError("请选择包含 conversations.json 的聊天导出包。")
        if len(selected) > 128 or len(set(e.filename for e in selected)) != len(selected):
            raise ValueError("压缩包中的分卷过多或重名，请分别选择对话文件。")
        for i, entry in enumerate(sorted(selected, key=lambda e: e.filename), 1):
            with archive.open(entry) as stream:
                raw = stream.read(entry.file_size + 1)
            if len(raw) != entry.file_size:
                raise ValueError("压缩包中的文件长度不正确。")
            if docx:
                _plain(_document(raw), preview, "Word")
            else:
                first = len(preview.items)
                _json(_decode(raw), preview, chat_only=True)
                if len(selected) > 1:
                    for item in preview.items[first:]:
                        item["origin"] = f"分卷 {i} · " + item["origin"]


def parse_file(name: str, data: bytes) -> dict:
    """Parse one explicitly chosen file to a memory-only review list.

    Accept UTF-8 or BOM-marked UTF-16 TXT/Markdown, DOCX, JSON/JSONL chats,
    posts (including arrays of text/content messages) and ZIP chat exports.
    Unknown authors are never preselected; unrecognized files fail closed.
    """
    if not isinstance(name, str) or not isinstance(data, bytes) or not data:
        raise ValueError("请选择有内容的文件。")
    if len(data) > MAX_FILE:
        raise ValueError("单个文件最大 32 MiB，请分批导入。")
    ext = name.rpartition(".")[2].casefold()
    result = _Preview()
    try:
        if ext in ("txt", "md", "markdown"):
            kind = "文本" if ext == "txt" else "Markdown"
            _plain(_decode(data), result, "PDF" if name.casefold().endswith(".pdf.txt") else kind)
        elif ext in ("json", "jsonl"):
            _json(_decode(data), result, lines=ext == "jsonl")
        elif ext in ("docx", "zip"):
            _archive(data, result, docx=ext == "docx")
        else:
            raise ValueError("请选择 TXT、Markdown、DOCX、JSON、JSONL 或聊天导出 ZIP。")
    except UnicodeError:
        raise ValueError("文本编码不受支持，请另存为 UTF-8 后再试。") from None
    except (zipfile.BadZipFile, zlib.error, struct.error, EOFError, NotImplementedError,
            ET.ParseError, RuntimeError, LookupError, OSError):
        raise ValueError("文档或压缩包无法读取，请检查文件格式和完整性。") from None
    return {"items": result.items, "skipped": result.skipped}
