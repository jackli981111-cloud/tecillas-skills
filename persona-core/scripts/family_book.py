"""Create a standalone reading copy from an explicit selection. No profile or file access."""

import base64
import binascii
from datetime import date
from html import escape
import re

from book_design import BRAND, CSS, river, scene
from memoir import CHAPTERS
from book_languages import CHAPTERS as TITLES, EDITION_ERRORS, LABELS, RISKS, count, html_open, locale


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


def scan(items, title="", lang="en"):
    """Check only visible text. The front cover uses id 0. Media require manual review."""
    rows = _selection(items)
    rules = _rules(rows)
    names = RISKS[locale(lang)]
    issues = []
    total = 0
    for record_id, text in [(0, title)] + [(r["id"], _copy(r)) for r in rows]:
        for start, end, kind in _spans(text, rules):
            total += 1
            if len(issues) < MAX_ISSUES:
                issues.append({"id": record_id, "kind": names[kind], "value": text[start:end][:100]})
    return {"issues": issues, "total": total}


def _mask(text, rules, lang):
    if not rules:
        return text
    parts, cursor = [], 0
    for start, end, kind in _spans(text, rules):
        parts.extend((text[cursor:start], LABELS[lang].hidden))
        cursor = end
    return "".join(parts) + text[cursor:]


def checked_copy(items, title, redact, style, lang="en"):
    """The owner sees the same wording, order and event dates that will leave the archive."""
    lang = locale(lang)
    rows = _selection(items)
    if style == "按时间讲":
        rows.sort(key=lambda row: _event(row)[0] or "9999-99-99")
    rules = _rules(rows) if redact else ()
    return {"title": _mask(title.strip() or LABELS[lang].story, rules, lang),
            "items": [{"id": row["id"], "text": _mask(_copy(row), rules, lang),
                       "date": _event(row, lang)[1]} for row in rows]}


def _event(row, lang="en"):
    """Dates only come from the confirmed event field, never ingestion or source dates."""
    value = row.get("when") or ""
    if not re.fullmatch(r"\d{4}(?:-\d{2}(?:-\d{2})?)?", value, re.ASCII):
        return "", ""
    tokens = list(map(int, value.split("-")))
    try:
        date(*(tokens + [1] * (3 - len(tokens))))
    except ValueError:
        return "", ""
    if lang.startswith("zh") or lang == "ja":
        return value, "".join(f"{number}{unit}" for number, unit in zip(tokens, "年月日"))
    if lang == "ko":
        return value, " ".join(f"{number}{unit}" for number, unit in zip(tokens, "년월일"))
    if lang == "en" and len(tokens) > 1:
        month = "January February March April May June July August September October November December".split()[tokens[1]-1]
        return value, f"{month} {tokens[2]}, {tokens[0]}" if len(tokens) == 3 else f"{month} {tokens[0]}"
    # ISO form retains exactly the date precision the user approved.
    return value, value


def _attachment(media, ui, lang):
    """Only embed the explicitly provided bytes, never resolve a URL or path."""
    if not media:
        return ""
    mime = media.get("mime", "")
    data = media.get("data", "")
    if mime not in ("image/jpeg", "audio/mp4", "audio/m4a", "audio/x-m4a", "audio/mpeg",
                    "audio/mp3", "audio/wav", "audio/x-wav") or not isinstance(data, str):
        raise ValueError(EDITION_ERRORS[lang].media)
    try:
        raw = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error):
        raise ValueError(EDITION_ERRORS[lang].incomplete) from None
    if not raw or len(raw) > 32 * 1024 * 1024:
        raise ValueError(EDITION_ERRORS[lang].size)
    url = f"data:{mime};base64,{data}"
    if mime == "image/jpeg":
        if not raw.startswith(b"\xff\xd8\xff"):
            raise ValueError(EDITION_ERRORS[lang].jpeg)
        return f'<img class="photo" alt="{ui.photo}" src="{url}">'
    return (f'<div class="voice"><span>{ui.audio}</span>'
            f'<audio controls preload="none" src="{url}"></audio></div>')


EDITION_CSS = """
.photo{display:block;width:100%;max-height:440px;object-fit:contain;margin:8px 0 22px}
.voice{margin:18px 0;display:flex;align-items:center;gap:12px;font:14px var(--sans);color:var(--gold)}
audio{min-width:0;flex:1 1 auto;max-width:100%}
.entry{padding-block:18px}.entry+.entry{border-top:1px solid var(--rule)}
.entry h3{margin:0 0 14px;font-size:17px;letter-spacing:.04em}
.entry .prose{text-align:start}.contents .toc small{white-space:nowrap}
.cover .byline{font:15px var(--sans);letter-spacing:2px}
@media print{.voice{display:none}.photo{max-height:86mm;break-inside:avoid}
.cover{background:#fff;color:var(--ink)}.cover .brand,.cover .tag,.cover .byline{color:var(--ink)}
.cover .river{background:#153f3d}.prose{font-size:12pt}.entry{padding-block:10px}}
"""


def render(items, title="", redact=True, media=None, style="原话", lang="en"):
    """Return an offline edition. Nothing here modifies or reads the original archive."""
    lang = locale(lang)
    ui = LABELS[lang]
    arrow = "←" if lang == "ar" else "→"
    if style not in STYLES:
        raise ValueError(EDITION_ERRORS[lang].style)
    if type(redact) is not bool:
        raise ValueError(EDITION_ERRORS[lang].redact)
    rows = _selection(items)
    if not rows:
        raise ValueError(EDITION_ERRORS[lang].missing)
    if not isinstance(title, str) or len(title.strip()) > 60:
        raise ValueError(EDITION_ERRORS[lang].title)
    if any(not _copy(row).strip() for row in rows):
        raise ValueError(EDITION_ERRORS[lang].blank)
    rules = _rules(rows) if redact else ()
    label = escape(_mask(title.strip() or LABELS[lang].story, rules, lang))
    if style == "按时间讲":
        rows.sort(key=lambda row: _event(row)[0] or "9999-99-99")
    step = 2 if style == "回头看变化" else 1
    groups = [rows[i:i + step] for i in range(0, len(rows), step)]
    dedication = {"写给家人": ui.family, "回头看变化": ui.comparison,
                  "按时间讲": ui.timeline, "原话": ui.collection}[style]
    size = ' class="long"' if len(label) > 7 else ""
    output = [html_open(lang), """
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta name="format-detection" content="telephone=no,address=no,email=no">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; media-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>""" + label + " · Tecillas mylifebook</title><style>", CSS, EDITION_CSS, "</style></head><body><main>",
              '<div class="spread opening" id="cover"><header class="cover">', BRAND,
              f'<p class="tag">{dedication}</p><h1{size}>{label}</h1>',
              f'<p class="byline">{count(lang, "memories", len(rows))}</p>', river(),
              f'</header><nav id="contents" class="contents" aria-label="{ui.contents}">',
              f'<div class="running">{BRAND}<span>{dedication}</span></div><h2>{ui.contents}</h2><ol>']
    body = []
    for n, group in enumerate(groups, 1):
        item = group[0]
        key = CHAPTER_KEYS.get(item.get("chapter"), "pages")
        chapter = TITLES[lang][key]
        heading = chapter
        stamp = _event(item, lang)[1]
        if style == "按时间讲":
            heading, stamp = stamp or ui.undated, chapter
        elif len(group) == 2:
            heading, stamp = ui.pair, ""
        elif style == "写给家人":
            heading = ui.letter.format(n)
            stamp = chapter
        output.append(f'<li><a class="toc" href="#story{n}"><span class="num">{n:02}</span>'
                      f'<strong>{heading}</strong><small>{stamp}</small></a></li>')
        body.extend((f'<article id="story{n}" class="spread chapter">',
                     f'<header class="front"><div class="front-inner"><p class="chapter-no">{ui.entry.format(n)}</p>'
                     f'<h2>{heading}</h2>{scene(key)}</div></header>',
                     f'<div class="leaf"><div class="running">{BRAND}<span class="pageno">{n:02}</span></div>',
                     '<div class="body">'))
        for index, entry in enumerate(group, 1):
            date_text = _event(entry, lang)[1]
            chapter_text = TITLES[lang][CHAPTER_KEYS.get(entry.get("chapter"), "pages")]
            caption = date_text
            if style == "按时间讲":
                caption = chapter_text
            elif style == "写给家人":
                caption = ui.dear + (f"　·　{date_text}" if date_text else "")
            elif len(group) == 2:
                caption = (date_text or ui.part.format(index)) + "　·　" + chapter_text
            body.append('<section class="entry">')
            if caption:
                body.append(f"<h3>{caption}</h3>")
            body.append(_attachment((media or {}).get(entry["id"]), ui, lang))
            body.append('<p class="prose">' + escape(_mask(_copy(entry), rules, lang)) + '</p></section>')
        following = (f'<a href="#story{n + 1}">{ui.following}　{arrow}</a>' if n < len(groups)
                     else f'<a href="#cover">{ui.cover}　↑</a>')
        body.append(f'</div><footer class="folio"><a href="#contents">{ui.contents}</a>{following}</footer></div></article>')
    start = {"zh-CN": "从第一篇读起", "zh-TW": "從第一篇讀起"}.get(lang, ui.start)
    output.append(f'</ol><div class="folio"><a href="#story1">{start}　{arrow}</a></div></nav></div>')
    return "\n".join(output + body + ["</main></body></html>"])
