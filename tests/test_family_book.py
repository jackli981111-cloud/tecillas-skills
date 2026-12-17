"""Synthetic selections only; these tests do not initialize or open an archive."""
import base64
import copy
from html.parser import HTMLParser
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "persona-core/scripts"))
import family_book


class Inspect(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.elements = []
        self.feed(markup)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


def entry(record_id, text, **extra):
    return dict(id=record_id, text=text, **extra)


class FamilyBookTests(unittest.TestCase):
    def test_never_export_original_of_an_edit_other_fields_hidden_or_pending(self):
        records = [
            entry(892674, "私密原话", draft="我喜欢在院子里吃饭。", when="1997-12-08",
                  chapter="日常生活", reason="未选的备注", why="未选的推测",
                  dateLabel="未确定日期", source_date="2025-08-03", added="2026-04-18",
                  origin="/Users/owner/Documents/secret", batch="batch-08"),
            entry(6, "待核对的故事", status="pending"),
            entry(5, "不想入书的原话", hidden=True, draft="不想入书的副本"),
            entry(4, "不再有效", status="superseded"),
        ]
        original = copy.deepcopy(records)
        for style in family_book.STYLES:
            text = family_book.render(records, style=style, redact=False, lang="zh-CN")
            self.assertIn("我喜欢在院子里吃饭。", text)
            self.assertIn("1997年12月8日", text)
            for private in ("892674", "私密原话", "未选", "未确定", "2025-08-03",
                            "2026-04-18", "secret", "batch-08", "待核对", "不想入书", "不再有效"):
                self.assertNotIn(private, text)
        self.assertEqual(records, original)

    def test_visible_text_only_masks_full_values_including_overlapping_identifiers(self):
        fields = ["(310) 555-0123", "+86 139 1234 5678", "11010119900307685X", "5303 1000 2201 3312",
                  "alice+2@example.invalid", "张三", "https://test.invalid/a?q=2",
                  "上海市长宁区幸福路55号", "342 South Palm Ave", "/Users/example/私人日记.md"]
        original = "记录一下，" + "，".join(fields) + "。"
        records = [entry(1, "hidden@example.invalid", draft=original, people=["爸爸", "张三"]),
                   entry(2, "我和张三一起搭过纸船。"), entry(3, "13977779999", hidden=True)]
        findings = family_book.scan(records, title="我和张三")
        self.assertEqual(findings["issues"][0]["id"], 0)
        self.assertEqual({hit["id"] for hit in findings["issues"]}, {0, 1, 2})
        self.assertNotIn("hidden@", str(findings))
        self.assertNotIn("13977779999", str(findings))
        document = family_book.render(records, title="我和张三", lang="zh-CN")
        for value in fields:
            self.assertNotIn(value, document)
        self.assertEqual(document.count("〔已隐去〕"), len(fields) + 3)
        self.assertIn("一起搭过纸船。", document)
        self.assertIn(original, family_book.render(records, redact=False))

    def test_privacy_scan_is_bounded_but_entire_copy_is_filtered(self):
        rows = [entry(1, "请联系 demo@example.com。" * 201)]
        findings = family_book.scan(rows)
        self.assertEqual(findings["total"], 201)
        self.assertEqual(len(findings["issues"]), 100)
        self.assertNotIn("demo@example.com", family_book.render(rows))

    def test_user_text_cannot_add_scripts_network_requests_or_forged_navigation(self):
        markup = '<script src="https://example.invalid/h.js"></script><a href="javascript:1">私密</a>'
        text = family_book.render([entry(1, markup, chapter=markup, when=markup)], title=markup[:44], redact=False)
        page = Inspect(text)
        tags = {tag for tag, _ in page.elements}
        self.assertFalse(tags & {"script", "iframe", "form", "object", "embed", "audio", "img", "link"})
        self.assertIn("default-src 'none'", text)
        self.assertIn("&lt;script", text)
        self.assertIn("size:A5", text)
        anchors = {attrs["id"] for _, attrs in page.elements if "id" in attrs}
        for _, attrs in page.elements:
            if "href" in attrs:
                self.assertTrue(attrs["href"].startswith("#"))
                self.assertIn(attrs["href"][1:], anchors)
            self.assertFalse(any(k.startswith("on") for k in attrs))

    def test_styles_use_confirmed_dates_and_stable_selection_order(self):
        records = [entry(9, "后来去了海边", when="2011"), entry(7, "日期未定", when="2002-02-31"),
                   entry(3, "我在山里", when="1998-03"), entry(2, "另一段日记", when="1998-03")]
        book = family_book.render(records)
        self.assertLess(book.index("后来去了海边"), book.index("日期未定"))
        chronological = family_book.render(records, style="按时间讲")
        self.assertLess(chronological.index("我在山里"), chronological.index("另一段日记"))
        self.assertLess(chronological.index("另一段日记"), chronological.index("后来去了海边"))
        self.assertLess(chronological.index("后来去了海边"), chronological.index("日期未定"))
        self.assertNotIn("2002", chronological)
        self.assertIn("亲爱的家人", family_book.render(records, style="写给家人", lang="zh-CN"))
        paired = family_book.render(records, style="回头看变化")
        self.assertEqual(paired.count("<article "), 2)
        self.assertEqual(paired.count('class="entry"'), 4)

    def test_media_are_explicit_inlined_and_limited_to_selected_entries(self):
        photo = base64.b64encode(b"\xff\xd8\xffsynthetic\xff\xd9").decode()
        voice = base64.b64encode(b"ID3 synthetic audio").decode()
        media = {1: {"mime": "image/jpeg", "data": photo},
                 2: {"mime": "audio/mpeg", "data": voice},
                 3: {"mime": "audio/mpeg", "data": "not-used"}}
        rows = [entry(1, "图"), entry(2, "声音"), entry(3, "不公开", hidden=True)]
        text = family_book.render(rows, media=media)
        self.assertIn("data:image/jpeg;base64," + photo, text)
        self.assertIn("data:audio/mpeg;base64," + voice, text)
        self.assertNotIn("not-used", text)
        self.assertNotIn(photo, family_book.render(rows))
        for mime, data in (("audio/mpeg", '"><script>'), ("image/jpeg", voice), ("image/svg+xml", photo)):
            with self.assertRaises(ValueError):
                family_book.render(rows, media={1: {"mime": mime, "data": data}})

    def test_invalid_selection(self):
        for rows in ([], [entry(1, "文字", hidden=True)], [entry(1, "不应出现", draft="    ")]):
            with self.assertRaises(ValueError):
                family_book.render(rows)
        with self.assertRaises(ValueError):
            family_book.render([entry(1, "文字")], style="<bad>")


if __name__ == "__main__":
    unittest.main()
