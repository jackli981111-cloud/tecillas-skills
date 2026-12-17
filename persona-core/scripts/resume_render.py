"""Offline, single-column résumé exports. Only read fields in the owner's selection.

HTML and Word use the same ordered paragraphs. Nothing in this module needs
an archive, a model, a remote font, an image or a user-specific template.
"""
from html import escape
from io import BytesIO
import re
from typing import NamedTuple
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


_LABELS = {
    "zh": dict(summary="个人简介", skills="专业技能", experience="工作经历",
               projects="项目经历", education="教育经历", extras="补充信息", title="个人简历"),
    "en": dict(summary="Summary", skills="Skills", experience="Experience",
               projects="Projects", education="Education", extras="Additional Information", title="Resume"),
}
_INVALID = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
_BULLET = re.compile(r"^(?:(?:[•●◦▪‣·]\s*|[-*+–—]\s+|\d{1,3}[.)、]\s+))+")
_SEP = "  ·  "


class _Line(NamedTuple):
    # Studio preview and the native PDF bridge share this _asdict() contract.
    # Keep keys and style labels in sync with both consumers.
    style: str
    text: str
    meta: str = ""
    date: str = ""


def _get(row, key):
    text = row.get(key)
    return _INVALID.sub("", text).strip() if isinstance(text, str) else ""


def _one(row, key):
    return " ".join(_get(row, key).split())


def _rows(data, key):
    value = data.get(key)
    if isinstance(value, list):
        yield from (row for row in value if isinstance(row, dict))


def _lines(row, key, bullets=False):
    for raw in _get(row, key).splitlines():
        line = " ".join(raw.split())
        if bullets:
            line = _BULLET.sub("", line).strip()
        if line:
            yield line


def _skills(data, lang):
    names = []
    for row in _rows(data, "skills"):
        name, level, years = (_one(row, k) for k in ("name", "level", "years"))
        if re.fullmatch(r"\d+(?:\.\d+)?\+?", years):
            years += " 年" if lang == "zh" else (" year" if years == "1" else " years")
        proof = _one(row, "proof")
        items = [v for v in (name, level, years) if v]
        if name and len(items) == 1 and not proof:
            names.append(name)
            continue
        if names:
            yield _Line("Body", _SEP.join(names))
            names = []
        if items:
            lead = items.pop(0)
            yield _Line("Skill", lead, _SEP.join(items + ([proof] if proof else [])))
        elif proof:
            yield _Line("Body", proof)
    if names:
        yield _Line("Body", _SEP.join(names))


def _entries(data, key):
    for row in _rows(data, key):
        title, org, period = (_one(row, k) for k in ("title", "org", "period"))
        if title or org or period:
            yield _Line("Entry", title or org or period, org if title else "", period if title or org else "")
        for detail in _lines(row, "detail", bullets=True):
            yield _Line("Bullet", detail)


def _layout(data):
    """Shared preview, PDF, HTML and Word layout: (lang, ordered list of _Line)."""
    lang = "en" if data.get("lang") == "en" else "zh"
    body = []
    for style, key in (("Title", "name"), ("Role", "role")):
        if _one(data, key):
            body.append(_Line(style, _one(data, key)))
    contacts = [_one(data, key) for key in ("city", "email", "phone", "site")]
    if any(contacts):
        body.append(_Line("Contact", _SEP.join(filter(None, contacts))))
    for key in ("summary", "skills", "experience", "projects", "education", "extras"):
        if key == "skills":
            items = list(_skills(data, lang))
        elif key in ("summary", "extras"):
            items = [_Line("Body", item) for item in _lines(data, key)]
        else:
            items = list(_entries(data, key))
        if items:
            body.append(_Line("Heading1", _LABELS[lang][key]))
            body.extend(items)
    if not body:
        raise ValueError("请至少选一项简历内容。")
    return lang, body


_CSS = """
*{box-sizing:border-box}html{background:#efefeb;color:#212f33;font:11pt/1.42 Arial,"PingFang SC","Microsoft YaHei",sans-serif}
body{margin:0}main{background:white;max-width:210mm;margin:20px auto;padding:16mm 18mm;box-shadow:0 2px 22px #0001}
h1,h2,p{margin:0;overflow-wrap:anywhere;orphans:2;widows:2}
h1{color:#101616;font-size:24pt;line-height:1.12;letter-spacing:-.35pt}
.Role{font-size:13pt;font-weight:bold;color:#14584e;margin-top:3pt}
.Contact,.meta,.period{font-size:10.5pt;color:#405255}
.Contact{margin-top:3pt}
h2{font-size:11pt;letter-spacing:.8pt;color:#14584e;text-transform:uppercase;
border-bottom:.65pt solid #90afa7;padding-bottom:2pt;margin:10pt 0 4pt}
.Entry{margin:6pt 0 2pt;display:flex;justify-content:space-between;gap:0 10pt;flex-wrap:wrap}
.Entry span{min-width:0}.period{font-variant-numeric:tabular-nums}
.Body,.Skill,.Bullet{margin:2pt 0}.Bullet{padding-left:13pt;text-indent:-13pt}
.mark{color:#14584e;display:inline-block;width:13pt;text-indent:0}
h1,h2,.Role,.Entry.keep{page-break-after:avoid;break-after:avoid}
.Entry,.Skill,.Bullet{page-break-inside:avoid;break-inside:avoid}
@media screen and (max-width:690px){main{margin:0;padding:24px 20px}.Entry{display:block}.period{display:block}h1{font-size:21pt}}
@media print{html{background:white}main{padding:0;margin:0;max-width:none;box-shadow:none}}
"""


def _keep(lines, idx):
    here = lines[idx].style
    if idx + 1 >= len(lines):
        return False
    return here in ("Title", "Role", "Heading1") or (
        here == "Entry" and lines[idx + 1].style == "Bullet")


def html(data):
    """Return script-free UTF-8 HTML. Print with the browser's Save as PDF."""
    lang, lines = _layout(data)
    sheet = "letter" if lang == "en" else "A4"
    title = _one(data, "name") or _LABELS[lang]["title"]
    output = [
        '<!doctype html><html lang="' + ("en" if lang == "en" else "zh-CN") + '" translate="no">',
        '<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; '
        'base-uri \'none\'; form-action \'none\'">',
        '<meta name="referrer" content="no-referrer"><meta name="format-detection" content="telephone=no">',
        '<title>' + escape(title) + '</title><style>@page{size:' + sheet + ';margin:16mm 18mm}' + _CSS,
        '</style></head><body><main>'
    ]
    for idx, row in enumerate(lines):
        content = escape(row.text)
        if row.style in ("Entry", "Skill"):
            content = "<strong>" + content + "</strong>"
        if row.meta:
            content += '<span class="meta">' + _SEP + escape(row.meta) + '</span>'
        if row.date:
            content = '<span>' + content + '</span> <span class="period">' + escape(row.date) + '</span>'
        if row.style == "Bullet":
            content = '<span class="mark">•</span>' + content
        tag = {"Title": "h1", "Heading1": "h2"}.get(row.style, "p")
        cls = row.style + (" keep" if _keep(lines, idx) else "")
        output.append(f'<{tag} class="{cls}">{content}</{tag}>')
    return "\n".join(output + ["</main></body></html>"])


_W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
_XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
_CONTENT = """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
</Types>"""
_NUMBERING = f"""<w:numbering xmlns:w="{_W}">
<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="singleLevel"/>
<w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>
<w:pPr><w:tabs><w:tab w:val="num" w:pos="260"/></w:tabs><w:ind w:left="260" w:hanging="260"/></w:pPr>
<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial"/><w:color w:val="14584E"/></w:rPr>
</w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>"""


def _rels(*pairs):
    content = "".join(f'<Relationship Id="rId{i}" Type="{_REL}{relation}" Target="{target}"/>'
                      for i, (relation, target) in enumerate(pairs, 1))
    return '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + content + '</Relationships>'


# Name in Word's styles pane, half-points, color, bold, space before/after in twips.
_STYLES = {
    "Normal": ("Normal", 22, "212F33", False, 0, 0),
    "Title": ("Title", 48, "000000", True, 0, 45),
    "Role": ("Target role", 26, "14584E", True, 0, 38),
    "Contact": ("Contact information", 21, "405255", False, 0, 20),
    "Heading1": ("heading 1", 22, "14584E", True, 190, 76),
    "Entry": ("Position", 22, "212F33", True, 85, 36),
    "Skill": ("Skill", 22, "212F33", True, 0, 38),
    "Body": ("Resume text", 22, "212F33", False, 0, 40),
    "Bullet": ("Achievement", 22, "212F33", False, 0, 35),
}


_FONTS = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="PingFang SC" w:cs="Arial"/>'
_BORDER = '<w:pBdr><w:bottom w:val="single" w:sz="5" w:space="2" w:color="90AFA7"/></w:pBdr>'


def _spacing(style):
    before, after = _STYLES[style][-2:]
    return f'<w:spacing w:before="{before}" w:after="{after}" w:line="264" w:lineRule="auto"/>'


def _styles(lang):
    locale = "en-US" if lang == "en" else "zh-CN"
    parts = [f'<w:styles xmlns:w="{_W}">']
    for style, (name, size, color, bold, *_) in _STYLES.items():
        default = ' w:default="1"' if style == "Normal" else ""
        parts.append(f'<w:style w:type="paragraph"{default} w:styleId="{style}"><w:name w:val="{name}"/>')
        if style != "Normal":
            parts.append('<w:basedOn w:val="Normal"/>')
        parts.append('<w:qFormat/><w:pPr>')
        if style in ("Title", "Role", "Heading1"):
            parts.append('<w:keepNext/>')
        if style in ("Heading1", "Entry", "Skill", "Bullet"):
            parts.append('<w:keepLines/>')
        parts.append('<w:widowControl/>')
        if style == "Heading1":
            parts.append(_BORDER)
        parts.append(_spacing(style))
        if style == "Heading1":
            parts.append('<w:outlineLvl w:val="0"/>')
        parts.append("</w:pPr><w:rPr>" + _FONTS)
        if bold and style not in ("Entry", "Skill"):
            parts.append('<w:b/>')
        if style == "Heading1":
            parts.append('<w:caps/>')
        parts.append(f'<w:color w:val="{color}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
                     f'<w:lang w:val="{locale}" w:eastAsia="zh-CN"/></w:rPr></w:style>')
    return "".join(parts + ["</w:styles>"])


def _run(text, style):
    # Some mobile and macOS importers only read inline formatting. Keep their
    # text usable while preserving Word paragraph styles for normal editing.
    _, size, color, bold, *_ = _STYLES[style]
    strong = "<w:b/>" if bold else ""
    props = (f'<w:rPr>{_FONTS}{strong}<w:color w:val="{color}"/>'
             f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>')
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(text, quote=False)}</w:t></w:r>'


def _document(lang, lines):
    width, height = (12240, 15840) if lang == "en" else (11906, 16838)
    result = [f'<w:document xmlns:w="{_W}"><w:body>']
    for idx, row in enumerate(lines):
        result.append(f'<w:p><w:pPr><w:pStyle w:val="{row.style}"/>')
        if _keep(lines, idx):
            result.append('<w:keepNext/>')
        if row.style == "Bullet":
            result.append('<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>')
        if row.style == "Heading1":
            result.append(_BORDER)
        if row.date:
            result.append(f'<w:tabs><w:tab w:val="right" w:pos="{width-2040}"/></w:tabs>')
        result.append(_spacing(row.style) + '</w:pPr>' + _run(row.text, row.style))
        if row.meta:
            result.append(_run(_SEP + row.meta, "Contact"))
        if row.date:
            result.append('<w:r><w:tab/></w:r>' + _run(row.date, "Contact"))
        result.append('</w:p>')
    result.append(f'<w:sectPr><w:pgSz w:w="{width}" w:h="{height}"/>'
                  '<w:pgMar w:top="907" w:right="1020" w:bottom="907" w:left="1020" '
                  'w:header="450" w:footer="450" w:gutter="0"/></w:sectPr></w:body></w:document>')
    return "".join(result)


def docx(data):
    """A deterministic, editable Word package without metadata or external relationships."""
    lang, lines = _layout(data)
    parts = {
        "[Content_Types].xml": _CONTENT,
        "_rels/.rels": _rels(("officeDocument", "word/document.xml")),
        "word/document.xml": _document(lang, lines),
        "word/styles.xml": _styles(lang),
        "word/numbering.xml": _NUMBERING,
        "word/_rels/document.xml.rels": _rels(("styles", "styles.xml"), ("numbering", "numbering.xml")),
    }
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for path, value in parts.items():
            info = ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100600 << 16
            archive.writestr(info, (_XML + value).encode("utf-8"), compress_type=ZIP_DEFLATED)
    return stream.getvalue()
