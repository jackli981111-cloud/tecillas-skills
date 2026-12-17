"""Offline, single-column résumé exports. Only read fields in the owner's selection.

HTML and Word use the same ordered paragraphs. Nothing in this module needs
an archive, a model, a remote font, an image or a user-specific template.
"""
from html import escape
from io import BytesIO
import re
from typing import NamedTuple
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


# Export labels are never applied to any profile value.
_LABEL_KEYS = ('summary', 'skills', 'experience', 'projects', 'education', 'extras', 'title', 'year', 'years', 'interests', 'looking', 'contact')
_CAPTIONS = {
    "en": ('Summary', 'Skills', 'Experience', 'Projects', 'Education', 'Additional Information', 'Resume', 'year', 'years', 'Interests', 'Looking for', 'Contact'),
    "zh-CN": ('个人简介', '专业技能', '工作经历', '项目经历', '教育经历', '补充信息', '个人简历', '年', '年', '兴趣', '想认识', '联系我'),
    "zh-TW": ('個人簡介', '專業技能', '工作經歷', '專案經歷', '學歷', '補充資料', '履歷', '年', '年', '興趣', '想認識', '聯絡我'),
    "ja": ('自己紹介', 'スキル', '職歴', 'プロジェクト', '学歴', 'その他', '履歴書', '年', '年', '趣味', '出会いたい人', '連絡先'),
    "ko": ('자기소개', '보유 기술', '경력', '프로젝트', '학력', '추가 정보', '이력서', '년', '년', '관심사', '만나고 싶은 사람', '연락처'),
    "es": ('Perfil profesional', 'Competencias', 'Experiencia laboral', 'Proyectos', 'Formación', 'Información adicional', 'Currículum', 'año', 'años', 'Intereses', 'Me gustaría conocer a', 'Contacto'),
    "fr": ('Profil', 'Compétences', 'Expérience professionnelle', 'Projets', 'Formation', 'Informations complémentaires', 'CV', 'an', 'ans', 'Centres d’intérêt', 'J’aimerais rencontrer', 'Contact'),
    "de": ('Kurzprofil', 'Kenntnisse', 'Berufserfahrung', 'Projekte', 'Ausbildung', 'Weitere Angaben', 'Lebenslauf', 'Jahr', 'Jahre', 'Interessen', 'Ich möchte kennenlernen', 'Kontakt'),
    "it": ('Profilo', 'Competenze', 'Esperienza lavorativa', 'Progetti', 'Formazione', 'Altre informazioni', 'Curriculum', 'anno', 'anni', 'Interessi', 'Vorrei conoscere', 'Contatti'),
    "pt-BR": ('Resumo profissional', 'Habilidades', 'Experiência profissional', 'Projetos', 'Formação acadêmica', 'Informações adicionais', 'Currículo', 'ano', 'anos', 'Interesses', 'Quero conhecer', 'Contato'),
    "ru": ('Обо мне', 'Навыки', 'Опыт работы', 'Проекты', 'Образование', 'Дополнительная информация', 'Резюме', 'год', 'лет', 'Интересы', 'Хочу познакомиться', 'Контакты'),
    "nl": ('Profiel', 'Vaardigheden', 'Werkervaring', 'Projecten', 'Opleiding', 'Aanvullende informatie', 'Cv', 'jaar', 'jaar', 'Interesses', 'Ik wil graag ontmoeten', 'Contact'),
    "pl": ('Profil zawodowy', 'Umiejętności', 'Doświadczenie zawodowe', 'Projekty', 'Wykształcenie', 'Dodatkowe informacje', 'CV', 'rok', 'lat', 'Zainteresowania', 'Chcę poznać', 'Kontakt'),
    "tr": ('Özet', 'Beceriler', 'İş deneyimi', 'Projeler', 'Eğitim', 'Ek bilgiler', 'Özgeçmiş', 'yıl', 'yıl', 'İlgi alanları', 'Tanışmak istediğim kişiler', 'İletişim'),
    "id": ('Profil', 'Keahlian', 'Pengalaman kerja', 'Proyek', 'Pendidikan', 'Informasi tambahan', 'Daftar riwayat hidup', 'tahun', 'tahun', 'Minat', 'Ingin bertemu', 'Kontak'),
    "vi": ('Giới thiệu', 'Kỹ năng', 'Kinh nghiệm làm việc', 'Dự án', 'Học vấn', 'Thông tin bổ sung', 'CV', 'năm', 'năm', 'Sở thích', 'Muốn gặp', 'Liên hệ'),
    "th": ('ประวัติย่อ', 'ทักษะ', 'ประสบการณ์ทำงาน', 'โครงการ', 'การศึกษา', 'ข้อมูลเพิ่มเติม', 'ประวัติการทำงาน', 'ปี', 'ปี', 'ความสนใจ', 'อยากรู้จัก', 'ติดต่อ'),
    "hi": ('परिचय', 'कौशल', 'कार्य अनुभव', 'परियोजनाएँ', 'शिक्षा', 'अतिरिक्त जानकारी', 'बायोडाटा', 'वर्ष', 'वर्ष', 'रुचियाँ', 'इनसे मिलना है', 'संपर्क'),
    "ar": ('نبذة عني', 'المهارات', 'الخبرة العملية', 'المشاريع', 'التعليم', 'معلومات إضافية', 'السيرة الذاتية', 'سنة', 'سنوات', 'الاهتمامات', 'أودّ أن ألتقي', 'للتواصل'),
    "sv": ('Profil', 'Kompetenser', 'Arbetslivserfarenhet', 'Projekt', 'Utbildning', 'Övriga uppgifter', 'CV', 'år', 'år', 'Intressen', 'Jag vill träffa', 'Kontakt'),
}
_LABELS = {code: dict(zip(_LABEL_KEYS, words)) for code, words in _CAPTIONS.items()}
_LABELS["zh"] = _LABELS["zh-CN"]  # Original renderer code, accepted by existing callers.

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


def _duration(raw, lang):
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?\+?", raw):
        return raw
    n = raw.rstrip("+")
    unit = _LABELS[lang]["year" if n == "1" else "years"]
    if lang in ("ru", "pl") and n.isdigit():
        last = int(n[-2:])
        if 2 <= last % 10 <= 4 and not 12 <= last <= 14:
            unit = "года" if lang == "ru" else "lata"
        elif lang == "ru" and last % 10 == 1 and last != 11:
            unit = "год"
    elif lang == "ar" and n.isdigit() and not 3 <= int(n[-2:]) <= 10:
        unit = "سنة"
    return raw + " " + unit


def _skills(data, lang):
    names = []
    for row in _rows(data, "skills"):
        name, level, years = (_one(row, k) for k in ("name", "level", "years"))
        years = _duration(years, lang)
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
    lang = data.get("lang", "en")
    if not isinstance(lang, str) or lang not in _LABELS:
        raise ValueError("Unsupported résumé language.")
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
        raise ValueError("Select at least one résumé field.")
    return lang, body


_CSS = """
*{box-sizing:border-box}html{background:#efe6d4;color:#322c29;font:11pt/1.42 Arial,"PingFang SC","Microsoft YaHei",sans-serif}
body{margin:0}main{background:#fff9ed;max-width:210mm;margin:20px auto;padding:16mm 18mm;box-shadow:0 2px 22px #0001}
h1,h2,p{margin:0;overflow-wrap:anywhere;orphans:2;widows:2}
h1{position:relative;padding-right:52pt;color:#503726;font:700 24pt/1.22 Georgia,"Songti SC",serif}
h1::before,h1::after{position:absolute;content:"";pointer-events:none;color:#ae5635}
h1::before{box-sizing:border-box;right:0;top:-7pt;width:36pt;height:36pt;border:3pt double currentColor;border-radius:50%}
h1::after{right:7pt;top:2pt;width:22pt;height:19pt;background:currentColor;
clip-path:polygon(0 42%,100% 0,68% 100%,45% 68%,82% 21%,32% 58%)}
.Role{font-size:13pt;font-weight:bold;color:#914226;margin-top:3pt}
.Contact,.meta,.period{font-size:10.5pt;color:#624e43}
.Contact{margin-top:3pt}
h2{display:flex;align-items:center;font-size:12pt;letter-spacing:.8pt;color:#914226;
text-transform:uppercase;margin:15pt 0 6pt}
h2::after{content:"";margin-left:10pt;flex:1;border-top:.7pt dashed #bf8254}
.Entry{margin:6pt 0 2pt;display:flex;justify-content:space-between;gap:0 10pt;flex-wrap:wrap}
.Entry span{min-width:0}.period{font-variant-numeric:tabular-nums}
.Body,.Skill,.Bullet{margin:2pt 0}.Bullet{padding-left:13pt;text-indent:-13pt}
.mark{color:#914226;display:inline-block;width:13pt;text-indent:0}
[dir=rtl] h1{padding-left:52pt;padding-right:0}
[dir=rtl] h1::before{left:0;right:auto}
[dir=rtl] h1::after{left:7pt;right:auto}
[dir=rtl] h2{letter-spacing:normal}
[dir=rtl] h2::after{margin:0 10pt 0 0}
[dir=rtl] .Bullet{padding-right:13pt;padding-left:0}
h1,h2,.Role,.Entry.keep{page-break-after:avoid;break-after:avoid}
.Entry,.Skill,.Bullet{page-break-inside:avoid;break-inside:avoid}
@media screen and (max-width:690px){main{margin:0;padding:24px 20px}.Entry{display:block}.period{display:block}h1{font-size:21pt}}
@media screen and (max-width:270px){h1{padding-right:0}h1::before,h1::after{display:none}}
@media print{html,main{background:white}h1::after{print-color-adjust:exact;-webkit-print-color-adjust:exact}main{padding:0;margin:0;max-width:none;box-shadow:none}}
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
        '<!doctype html><html lang="' + ("zh-CN" if lang == "zh" else lang) + '" translate="no">',
        '<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
        '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'; '
        'base-uri \'none\'; form-action \'none\'">',
        '<meta name="referrer" content="no-referrer"><meta name="format-detection" content="telephone=no">',
        '<title>' + escape(title) + '</title><style>@page{size:' + sheet + ';margin:16mm 18mm}' + _CSS,
        '</style></head><body><main dir="rtl">' if lang == "ar" else '</style></head><body><main dir="ltr">'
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
<w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="Arial"/><w:color w:val="914226"/></w:rPr>
</w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>"""


def _rels(*pairs):
    content = "".join(f'<Relationship Id="rId{i}" Type="{_REL}{relation}" Target="{target}"/>'
                      for i, (relation, target) in enumerate(pairs, 1))
    return '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + content + '</Relationships>'


# Name in Word's styles pane, half-points, color, bold, space before/after in twips.
_STYLES = {
    "Normal": ("Normal", 22, "322C29", False, 0, 0),
    "Title": ("Title", 48, "503726", True, 0, 45),
    "Role": ("Target role", 26, "914226", True, 0, 38),
    "Contact": ("Contact information", 21, "624E43", False, 0, 20),
    "Heading1": ("heading 1", 22, "914226", True, 190, 76),
    "Entry": ("Position", 22, "322C29", True, 85, 36),
    "Skill": ("Skill", 22, "322C29", True, 0, 38),
    "Body": ("Resume text", 22, "322C29", False, 0, 40),
    "Bullet": ("Achievement", 22, "322C29", False, 0, 35),
}


_FONTS = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:eastAsia="PingFang SC" w:cs="Arial"/>'
_TITLE_FONTS = '<w:rFonts w:ascii="Georgia" w:hAnsi="Georgia" w:eastAsia="Songti SC" w:cs="Arial"/>'
_BORDER = '<w:pBdr><w:bottom w:val="dashed" w:sz="5" w:space="2" w:color="BF8254"/></w:pBdr>'


def _spacing(style):
    before, after = _STYLES[style][-2:]
    return f'<w:spacing w:before="{before}" w:after="{after}" w:line="264" w:lineRule="auto"/>'


def _styles(lang):
    locale = {"en": "en-US", "zh": "zh-CN"}.get(lang, lang)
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
        parts.append("</w:pPr><w:rPr>" + (_TITLE_FONTS if style == "Title" else _FONTS))
        if bold and style not in ("Entry", "Skill"):
            parts.append('<w:b/>')
        if style == "Heading1":
            parts.append('<w:caps/>')
        parts.append(f'<w:color w:val="{color}"/><w:sz w:val="{size}"/><w:szCs w:val="{size}"/>'
                     f'<w:lang w:val="{locale}" w:eastAsia="{locale}" w:bidi="{locale}"/></w:rPr></w:style>')
    return "".join(parts + ["</w:styles>"])


def _run(text, style):
    # Some mobile and macOS importers only read inline formatting. Keep their
    # text usable while preserving Word paragraph styles for normal editing.
    _, size, color, bold, *_ = _STYLES[style]
    strong = "<w:b/>" if bold else ""
    fonts = _TITLE_FONTS if style == "Title" else _FONTS
    props = (f'<w:rPr>{fonts}{strong}<w:color w:val="{color}"/>'
             f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/></w:rPr>')
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(text, quote=False)}</w:t></w:r>'


def _document(lang, lines):
    width, height = (12240, 15840) if lang == "en" else (11906, 16838)
    result = [f'<w:document xmlns:w="{_W}"><w:background w:color="FFF9ED"/><w:body>']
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
        if lang == "ar":
            result.append("<w:bidi/>")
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
