"""Only fictional selections. Verify exports without reading any local archive."""
import copy
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "persona-core/scripts"))
import resume_render as resume

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def profile():
    return dict(name="Lin 林", role="Researcher", email="my.resume@example.org", city="Hangzhou",
                site="https://work.example.org/portfolio", phone="+1 202-555-0177",
                summary="I conduct transit studies.\n涉及公共交通。", extras="中文、English",
                skills=[dict(name="SQL", years="3", level="Advanced", proof="一份月度分析"),
                        dict(name="Python"), dict(name="R")],
                experience=[dict(title="Research Lead", org="Example Inc", period="2023 – Present",
                                 detail="•   - Tracked delays.\n  -  访谈公交乘客\n\n2. 配合调研")],
                projects=[dict(title="Study 1", detail="Improved signage.")],
                education=[dict(title="BA", org="Example University", period="2020")])


def contents(data):
    with ZipFile(BytesIO(resume.docx(data))) as z:
        if z.testzip() is not None:
            raise AssertionError("Broken DOCX")
        return {p: ET.fromstring(z.read(p)) for p in z.namelist()}


def paragraphs(parts):
    return ["".join(t.text or "" for t in p.iter(W + "t"))
            for p in parts["word/document.xml"].iter(W + "p")]


class SafeHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.text = []
        self.attrs = []

    def handle_data(self, text):
        self.text.append(text)

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        self.attrs.extend(attrs)


class ResumeRenderTests(unittest.TestCase):
    def test_localized_headings_preserve_content(self):
        self.assertEqual(len(resume._CAPTIONS), 20)
        for lang in resume._CAPTIONS:
            with self.subTest(lang=lang):
                data = dict(profile(), lang=lang)
                doc = paragraphs(contents(data))
                self.assertIn(resume._LABELS[lang]['skills'], doc)
                self.assertIn(data["name"], doc)
                self.assertIn(f'lang="{lang}"', resume.html(data))

    def test_two_languages_and_shared_order(self):
        for lang, labels, years, width in [
            ("zh", ["个人简介", "专业技能", "工作经历", "项目经历", "教育经历", "补充信息"], "3 年", "11906"),
            ("en", ["Summary", "Skills", "Experience", "Projects", "Education", "Additional Information"],
             "3 years", "12240")
        ]:
            selection = dict(profile(), lang=lang)
            page = resume.html(selection)
            parts = contents(selection)
            document = parts["word/document.xml"]
            self.assertEqual(document.find(".//" + W + "pgSz").get(W + "w"), width)
            for text in (page, "\n".join(paragraphs(parts))):
                positions = [text.index(word) for word in labels]
                self.assertEqual(positions, sorted(positions))
                for phrase in ("Lin 林", "Example Inc", "2023 – Present", "BA", "一份月度分析",
                               "202-555-0177", "涉及公共交通。", years):
                    self.assertIn(phrase, text)

    def test_only_selected_fields_and_no_xml_or_html_injection(self):
        data = {"name": 'Lin & <script>unsafe()</script> "Test"\x00', "letter": "IGNORED_PRIVATE",
                "photo": "IGNORED_PRIVATE", "secret": "IGNORED_PRIVATE",
                "skills": [{"name": "Excel", "source": "IGNORED_PRIVATE"}],
                "experience": [{"title": "QA", "detail": '<img src="//example.org"/>', "raw": "IGNORED_PRIVATE"}]}
        before = copy.deepcopy(data)
        page = resume.html(data)
        parsed = SafeHTML()
        parsed.feed(page)
        self.assertNotIn("IGNORED_PRIVATE", page)
        self.assertIn('default-src \'none\'', page)
        self.assertFalse(set(parsed.tags).intersection(("script", "img", "link", "iframe", "a", "object", "form")))
        self.assertFalse({"src", "href"}.intersection(k for k, v in parsed.attrs))
        self.assertIn('Lin & <script>unsafe()</script> "Test"', "".join(parsed.text))
        parts = contents(data)
        for name, doc in parts.items():
            self.assertNotIn("IGNORED_PRIVATE", ET.tostring(doc, encoding="unicode"))
            if name.endswith(".rels"):
                self.assertTrue(all(x.get("TargetMode") is None and "://" not in x.get("Target") for x in doc))
        self.assertIn('Lin & <script>unsafe()</script> "Test"', paragraphs(parts))
        self.assertEqual(data, before)

    def test_empty_sections_omitted_and_intentional_units_preserved(self):
        data = {"lang": "en", "summary": "  ", "name": "\t", "education": [{}], "projects": [None],
                "skills": [{"name":"Research", "years":"1"}, {"name":"Design", "years":"18 months"}],
                "experience": [{"org":"Studio", "period":"2023"}], "extras": 1337}
        page = resume.html(data)
        paragraphs_text = paragraphs(contents(data))
        for text in (page, "\n".join(paragraphs_text)):
            self.assertNotIn("Summary", text)
            self.assertNotIn("Education", text)
            self.assertNotIn("Additional Information", text)
            self.assertNotIn("Projects", text)
            self.assertNotIn("1 years", text)
            self.assertIn("1 year", text)
            self.assertNotIn("months years", text)
            self.assertIn("18 months", text)
            self.assertEqual(text.count("Studio"), 1)
        for fn in (resume.docx, resume.html):
            with self.assertRaises(ValueError):
                fn({"skills": [None], "hidden": "private"})

    def test_standard_package_heading_styles_pagination_and_editable_bullets(self):
        data = profile()
        self.assertEqual(resume.docx(data), resume.docx(data))
        parts = contents(data)
        self.assertEqual(set(parts), {"word/document.xml", "word/styles.xml", "word/numbering.xml",
                                     "word/_rels/document.xml.rels", "[Content_Types].xml", "_rels/.rels"})
        document = parts["word/document.xml"]
        self.assertEqual(len(list(document.iter(W + "tbl"))), 0)
        self.assertEqual(len(list(document.iter(W + "numPr"))), 4)
        self.assertEqual(len(list(document.iter(W + "keepNext"))), 10)
        styles = {s.get(W + "styleId"):s for s in parts["word/styles.xml"].iter(W + "style")}
        self.assertIsNotNone(styles["Heading1"].find(".//" + W + "keepNext"))
        self.assertIsNotNone(styles["Bullet"].find(".//" + W + "keepLines"))
        self.assertIsNone(styles["Title"].find(".//" + W + "pBdr"))
        self.assertIn("Tracked delays.", paragraphs(parts))
        self.assertIn("访谈公交乘客", paragraphs(parts))
        self.assertIn("配合调研", paragraphs(parts))
        self.assertEqual(resume.html(data).count('class="mark"'), 4)

    @unittest.skipUnless(sys.platform == "darwin", "Uses the macOS Word document importer")
    def test_native_word_importer_extracts_selectable_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "求职简历.docx"
            p.write_bytes(resume.docx(profile()))
            raw = subprocess.run(["/usr/bin/textutil", "-convert", "txt", "-stdout", p],
                                 check=True, timeout=15, capture_output=True).stdout.decode("utf-8")
            actual = re.sub(r"\s+", " ", raw)
            for value in ("Lin 林", "my.resume@example.org", "Research Lead", "2023 – Present", "访谈公交乘客"):
                self.assertIn(value, actual)
