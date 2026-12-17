"""Create a standalone reading copy from an explicit selection. No profile or file access."""

import base64
import binascii
from datetime import date
from html import escape
import re

from book_design import BRAND, CSS, river, scene
from memoir import CHAPTERS


STYLES = ("原话", "按时间讲", "写给家人", "回头看变化")
CHAPTER_KEYS = {title: key for key, title in CHAPTERS}
MAX_ISSUES = 100

# Heuristics for a final human review, not a guarantee of anonymity. Keep runs
# bounded where a pattern needs context on both sides of an otherwise free word.
CHECKS = tuple((kind, re.compile(pattern, re.I)) for kind, pattern in (
    ("链接", r"(?:https?://|ftp://|www\.)[^\s，。！？；、<>「」“”]+"),
    ("文件路径", r"(?:file:/+|[a-z]:\\|/(?:Users|home|private|var|tmp|Volumes|mnt)/|~/)[^\n，。！？；、<>「」“”]+"),
    ("邮箱", r"[a-z0-9._%+-]{1,128}@[a-z0-9.-]{1,253}\.[a-z]{2,63}"),
    ("证件号码", r"(?<!\d)(?:\d{17}[\dx]|\d{15}|\d{3}-\d{2}-\d{4})(?!\d)"),
    ("电话号码", r"(?<!\d)(?:(?:\+?86[- .]?)?1[3-9]\d[- .]?\d{4}[- .]?\d{4}"
     r"|(?:\+?1[- .]?)?\(?\d{3}\)?[- .]?\d{3}[- .]?\d{4}|0\d{2,3}[- ]\d{7,8})(?!\d)"),
    ("长号码", r"(?<!\d)(?:\d[ \t-]?){8,}\d[xX]?"),
    ("住址", r"(?:住址|家庭地址|收件地址|地址|住在|住址为|address\b)[ \t：:]*[^\n，。！？；、<>]{3,110}"
     r"|[\u4e00-\u9fff]{2,20}(?:路|街|巷|大道|胡同)\d{1,6}号[^\n，。！？；、<>]{0,32}"
     r"|\b\d{1,6} [a-z0-9.' -]{2,55} (?:street|st|road|rd|ave|avenue|drive|dr|boulevard|blvd|lane|ln|way)\b"),
    ("姓名", r"(?:姓名[：: ]+|我叫|我的名字是|我名叫)[\u4e00-\u9fff·]{2,8}"
     r"|(?:my name is |name[：: ]+)[a-z' -]{2,48}"),
    ("私密字段", r"(?:身份证(?:号)?|护照(?:号)?|银行卡(?:号)?|口令|密钥|验证码|密码|"
     r"password\b|passcode\b|api[_ -]?key\b|token\b|passport\b)[为是 :：=]*[a-z0-9_+/=.-]{3,160}"),
))
# The everyday label “爸爸” is useful in a family book. Personal names that
# appear in a people tag, however, should be checked throughout the selection.
RELATIONS = set("我 爸爸 父亲 老爸 妈妈 母亲 老妈 爸 妈 爷爷 奶奶 外公 外婆 姥姥 姥爷 "
                "哥哥 姐姐 弟弟 妹妹 家人 父母 孩子 儿子 女儿 朋友 同事 伴侣 爱人 老师".split())


def _selection(items):
    return [r for r in items if not r.get("hidden") and r.get("status", "active") == "active"]


def _copy(row):
    # Whitespace in an edited version must not accidentally expose the original.
    return row.get("draft") or row.get("text") or ""


def _rules(rows):
    names = {name.strip() for row in rows for key in ("people", "persons")
             for name in (row.get(key) or []) if isinstance(name, str) and name.strip()}
    names.difference_update(RELATIONS)
    if not names:
        return CHECKS
    pattern = "|".join(re.escape(n) for n in sorted(names, key=lambda n: (-len(n), n)))
    return CHECKS + (("人物称呼", re.compile(pattern, re.I)),)


def _spans(text, rules):
    """Merge overlapping hits so a card/phone prefix never exposes its suffix."""
    hits = sorted((m.start(), -m.end(), kind) for kind, rule in rules for m in rule.finditer(text))
    result = []
    for start, negative_end, kind in hits:
        end = -negative_end
        if result and start < result[-1][1]:
            old_start, old_end, old_kind = result[-1]
            result[-1] = old_start, max(end, old_end), old_kind
        else:
            result.append((start, end, kind))
    return result


def scan(items, title=""):
    """Check only visible text. The front cover uses id 0. Media require manual review."""
    rows = _selection(items)
    rules = _rules(rows)
    issues = []
    total = 0
    for record_id, text in [(0, title)] + [(r["id"], _copy(r)) for r in rows]:
        for start, end, kind in _spans(text, rules):
            total += 1
            if len(issues) < MAX_ISSUES:
                issues.append({"id": record_id, "kind": kind, "value": text[start:end][:100]})
    return {"issues": issues, "total": total}


def _mask(text, rules):
    if not rules:
        return text
    parts, cursor = [], 0
    for start, end, kind in _spans(text, rules):
        parts.extend((text[cursor:start], "〔已隐去〕"))
        cursor = end
    return "".join(parts) + text[cursor:]


def checked_copy(items, title, redact, style):
    """The owner sees the same wording, order and event dates that will leave the archive."""
    rows = _selection(items)
    if style == "按时间讲":
        rows.sort(key=lambda row: _event(row)[0] or "9999-99-99")
    rules = _rules(rows) if redact else ()
    return {"title": _mask(title.strip() or "我的故事", rules),
            "items": [{"id": row["id"], "text": _mask(_copy(row), rules),
                       "date": _event(row)[1]} for row in rows]}


def _event(row):
    """Dates only come from the confirmed event field, never ingestion or source dates."""
    value = row.get("when") or ""
    if not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", value, re.ASCII):
        return "", ""
    tokens = list(map(int, value.split("-")))
    try:
        date(*(tokens + [1] * (3 - len(tokens))))
    except ValueError:
        return "", ""
    return value, "".join(f"{number}{unit}" for number, unit in zip(tokens, "年月日"))


def _attachment(media):
    """Only embed the explicitly provided bytes, never resolve a URL or path."""
    if not media:
        return ""
    mime = media.get("mime", "")
    data = media.get("data", "")
    if mime not in ("image/jpeg", "audio/mp4", "audio/m4a", "audio/x-m4a", "audio/mpeg",
                    "audio/mp3", "audio/wav", "audio/x-wav") or not isinstance(data, str):
        raise ValueError("请使用 JPEG 照片或 M4A、MP3、WAV 录音。")
    try:
        raw = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError("附件内容不完整，请重新选择。") from None
    if not raw or len(raw) > 32 * 1024 * 1024:
        raise ValueError("附件不能为空，且不能超过 32 MiB。")
    url = f"data:{mime};base64,{data}"
    if mime == "image/jpeg":
        if not raw.startswith(b"\xff\xd8\xff"):
            raise ValueError("该照片不是有效的 JPEG 文件。")
        return f'<img class="photo" alt="随文照片" src="{url}">'
    return ('<div class="voice"><span>听原声</span>'
            f'<audio controls preload="none" src="{url}"></audio></div>')


EDITION_CSS = """
.photo{display:block;width:100%;max-height:440px;object-fit:contain;margin:8px 0 22px}
.voice{margin:18px 0;display:flex;align-items:center;gap:12px;font:14px var(--sans);color:var(--gold)}
audio{min-width:0;flex:1 1 auto;max-width:100%}
.entry{padding-block:18px}.entry+.entry{border-top:1px solid var(--rule)}
.entry h3{margin:0 0 14px;font-size:17px;letter-spacing:.04em}
.entry .prose{text-align:left}.contents .toc small{white-space:nowrap}
.cover .byline{font:15px var(--sans);letter-spacing:2px}
@media print{.voice{display:none}.photo{max-height:86mm;break-inside:avoid}
.cover{background:#fff;color:var(--ink)}.cover .brand,.cover .tag,.cover .byline{color:var(--ink)}
.cover .river{background:#153f3d}.prose{font-size:12pt}.entry{padding-block:10px}}
"""


def render(items, title="我的故事", redact=True, media=None, style="原话"):
    """Return an offline edition. Nothing here modifies or reads the original archive."""
    if style not in STYLES:
        raise ValueError("请选择可用的排版方式。")
    if type(redact) is not bool:
        raise ValueError("请确认文字遮挡设置。")
    rows = _selection(items)
    if not rows:
        raise ValueError("请至少选择一段可以入书的回忆。")
    if not isinstance(title, str) or len(title.strip()) > 60:
        raise ValueError("书名最多 60 个字符。")
    if any(not _copy(row).strip() for row in rows):
        raise ValueError("有空白的阅读稿，请先修改或取消选择。")
    rules = _rules(rows) if redact else ()
    label = escape(_mask(title.strip() or "我的故事", rules))
    if style == "按时间讲":
        rows.sort(key=lambda row: _event(row)[0] or "9999-99-99")
    step = 2 if style == "回头看变化" else 1
    groups = [rows[i:i + step] for i in range(0, len(rows), step)]
    dedication = {"写给家人": "致我的家人", "回头看变化": "回头看变化",
                  "按时间讲": "按时间讲", "原话": "回忆选集"}[style]
    size = ' class="long"' if len(label) > 7 else ""
    output = ["""<!doctype html>
<html lang="zh-CN" translate="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="format-detection" content="telephone=no,address=no,email=no">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; media-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>""" + label + " · Tecillas mylifebook</title><style>", CSS, EDITION_CSS, "</style></head><body><main>",
              '<div class="spread opening" id="cover"><header class="cover">', BRAND,
              f'<p class="tag">{dedication}</p><h1{size}>{label}</h1>',
              f'<p class="byline">共 {len(rows)} 段回忆</p>', river(),
              '</header><nav id="contents" class="contents" aria-label="本书目录">',
              f'<div class="running">{BRAND}<span>{dedication}</span></div><h2>目录</h2><ol>']
    body = []
    for n, group in enumerate(groups, 1):
        item = group[0]
        chapter = item.get("chapter")
        if chapter not in CHAPTER_KEYS:
            chapter = "其他回忆"
        heading = chapter
        stamp = _event(item)[1]
        if style == "按时间讲":
            heading, stamp = stamp or "时间未定", chapter
        elif len(group) == 2:
            heading, stamp = "两段回忆", ""
        elif style == "写给家人":
            heading = f"第 {n} 封信"
            stamp = chapter
        output.append(f'<li><a class="toc" href="#story{n}"><span class="num">{n:02}</span>'
                      f'<strong>{heading}</strong><small>{stamp}</small></a></li>')
        body.extend((f'<article id="story{n}" class="spread chapter">',
                     f'<header class="front"><div class="front-inner"><p class="chapter-no">第 {n} 篇</p>'
                     f'<h2>{heading}</h2>{scene(CHAPTER_KEYS[chapter])}</div></header>',
                     f'<div class="leaf"><div class="running">{BRAND}<span class="pageno">{n:02}</span></div>',
                     '<div class="body">'))
        for index, entry in enumerate(group, 1):
            date_text = _event(entry)[1]
            chapter_text = entry.get("chapter")
            chapter_text = chapter_text if chapter_text in CHAPTER_KEYS else "其他回忆"
            caption = date_text
            if style == "按时间讲":
                caption = chapter_text
            elif style == "写给家人":
                caption = "亲爱的家人" + (f"　·　{date_text}" if date_text else "")
            elif len(group) == 2:
                caption = (date_text or f"片段 {index}") + "　·　" + chapter_text
            body.append('<section class="entry">')
            if caption:
                body.append(f"<h3>{caption}</h3>")
            body.append(_attachment((media or {}).get(entry["id"])))
            body.append('<p class="prose">' + escape(_mask(_copy(entry), rules)) + '</p></section>')
        following = (f'<a href="#story{n + 1}">下一篇　→</a>' if n < len(groups)
                     else '<a href="#cover">回到封面　↑</a>')
        body.append(f'</div><footer class="folio"><a href="#contents">目录</a>{following}</footer></div></article>')
    output.append('</ol><div class="folio"><a href="#story1">从第一篇读起　→</a></div></nav></div>')
    return "\n".join(output + body + ["</main></body></html>"])
