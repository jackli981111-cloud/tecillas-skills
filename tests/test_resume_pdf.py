"""Compile the same native renderer as Studio and read its output with PDFKit."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import resume_render

# No GUI or output path. The PDF stays in memory from creation through extraction.
_PROBE = r"""
#import "resume_pdf.h"
#import <PDFKit/PDFKit.h>

int main(void) {
    @autoreleasepool {
        NSData *raw = [NSFileHandle.fileHandleWithStandardInput readDataToEndOfFile];
        NSDictionary *data = [NSJSONSerialization JSONObjectWithData:raw options:0 error:NULL];
        NSData *pdf = TecillasResumePDF(data);
        if (!pdf) return 2;
        PDFDocument *doc = [[PDFDocument alloc] initWithData:pdf];
        if (!doc.pageCount || doc.documentAttributes[PDFDocumentAuthorAttribute]) return 3;
        NSMutableArray *pages = [NSMutableArray array];
        for (NSUInteger i=0; i < doc.pageCount; ++i) {
            PDFPage *page = [doc pageAtIndex:i];
            [pages addObject:page.string ?: @""];
        }
        NSData *out = [NSJSONSerialization dataWithJSONObject:pages options:0 error:NULL];
        [NSFileHandle.fileHandleWithStandardOutput writeData:out];
    }
    return 0;
}
"""


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("clang"), "macOS and clang required")
class ResumePDFTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        cls.env = dict(os.environ, HOME=temp.name, CFFIXED_USER_HOME=temp.name)
        cls.exe = cls.root / "probe"
        source = cls.root / "probe.m"
        source.write_text(_PROBE, encoding="utf-8")
        subprocess.run(["clang", "-fobjc-arc", "-framework", "Cocoa", "-framework", "PDFKit",
                        "-I", str(SCRIPTS), str(source), "-o", str(cls.exe)],
                       cwd=cls.root, env=cls.env, check=True, timeout=90)

    def probe(self, data):
        return subprocess.run([str(self.exe)], input=json.dumps(data).encode(), capture_output=True,
                              cwd=self.root, env=self.env, timeout=30)

    def render(self, **selected):
        lang, rows = resume_render._layout(selected)
        result = self.probe({"lang": lang, "lines": [r._asdict() for r in rows]})
        self.assertEqual(result.returncode, 0, result.stderr)
        pages = json.loads(result.stdout)
        self.assertTrue(all(page.strip() for page in pages))
        return ["".join(unicodedata.normalize("NFKC", page).split()) for page in pages]

    def test_selectable_chinese_and_english_in_order(self):
        for lang in ("zh", "en"):
            with self.subTest(lang=lang):
                pages = self.render(
                    lang=lang, name="李青", role="UX Researcher", city="南京", email="q@example.org",
                    phone="555-0100", site="q.example.org", summary="用户研究",
                    skills=[dict(name="SQL", level="Advanced", years="3", proof="分析留存率")],
                    experience=[dict(title="Researcher", org="Sample Lab", period="2022-2025",
                                     detail="主持访谈\nReviewed results")],
                    projects=[dict(title="Map", detail="测量距离")],
                    education=[dict(title="BA", org="College", period="2018-2022")],
                    extras="Mandarin", excluded="NEVEREXPORT")
                self.assertEqual(len(pages), 1)
                text = pages[0]
                self.assertNotIn("NEVEREXPORT", text)
                self.assertEqual(text.count("•"), 3)
                fields = ["李青", "UXResearcher", "南京", "q@example.org", "555-0100", "q.example.org",
                          "个人简介" if lang == "zh" else "SUMMARY", "用户研究",
                          "专业技能" if lang == "zh" else "SKILLS", "SQL", "Advanced",
                          "3年" if lang == "zh" else "3years", "分析留存率",
                          "工作经历" if lang == "zh" else "EXPERIENCE", "Researcher", "SampleLab",
                          "2022-2025", "主持访谈", "Reviewedresults",
                          "项目经历" if lang == "zh" else "PROJECTS", "Map", "测量距离",
                          "教育经历" if lang == "zh" else "EDUCATION", "BA", "College", "2018-2022",
                          "补充信息" if lang == "zh" else "ADDITIONALINFORMATION", "Mandarin"]
                pos = 0
                for field in fields:
                    self.assertIn(field, text[pos:])
                    pos = text.index(field, pos) + len(field)

    def test_long_unbroken_text_and_multiple_pages(self):
        labels = ["Event%03d" % i for i in range(140)]
        pages = self.render(name="测试", experience=[dict(title="工作", detail="\n".join(labels))],
                            extras="Alpha" + "线" * 6000 + "Omega")
        self.assertGreater(len(pages), 4)
        text = "".join(pages)
        self.assertEqual(re.findall(r"Event\d{3}", text), labels)
        self.assertTrue(text.endswith("Alpha" + "线" * 6000 + "Omega"))
        self.assertFalse(any(page.endswith(("工作经历", "工作", "补充信息")) for page in pages))

    def test_invalid_rows_fail_without_partial_export(self):
        for row in [None, {"style": "Custom", "text": "x"}, {"style": "Entry", "text": ["x"]}]:
            rows = [{"style": "Title", "text": "Test"}, row]
            self.assertEqual(self.probe({"lines": rows}).returncode, 2)
        self.assertEqual(self.probe({"lines": []}).returncode, 2)


if __name__ == "__main__":
    unittest.main()
