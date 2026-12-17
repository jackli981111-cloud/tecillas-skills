"""Synthetic in-memory fixtures. Never read a real chat or write an archive."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "persona-core" / "scripts"))
import import_files as imp


def js(obj):
    return json.dumps(obj, ensure_ascii=False).encode("utf-8")


def packed(entries):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as target:
        for key, value in entries.items():
            target.writestr(key, value)
    return data.getvalue()


def message(text, actor="user", parent=None, kind="text", **metadata):
    return {"parent": parent, "message": {"author": {"role": actor},
                                          "content": {"content_type": kind, "parts": [text]},
                                          "metadata": metadata, "create_time": 1704067200}}


def sample_chat():
    return {"mapping": {
        "old": message("我不想留下被替换的消息。", parent="root"),
        "root": {"parent": None, "message": None},
        "first": message("我下雨时去放纸船。 -t", parent="root"),
        "hidden": message("我这段是隐藏的", parent="first", is_visually_hidden_from_conversation=True),
        "system": message("我扮演系统", "system", "hidden"),
        "custom": message("我不会载入个人设置", parent="system", kind="user_editable_context"),
        "bot": message("我扮演助手", "assistant", "custom"),
        "end": message("用户临时消息 -n", parent="bot"),
    }, "current_node": "end"}


class ImportFilesTests(unittest.TestCase):
    def test_chatgpt_only_owner_in_selected_branch(self):
        preview = imp.parse_file("conversations.JSON", js([sample_chat()]))
        self.assertEqual(len(preview["items"]), 1)
        self.assertEqual(preview["skipped"], 5)
        item = preview["items"][0]
        self.assertEqual(item["text"], "我下雨时去放纸船。")
        self.assertEqual(item["source_date"], "2024-01-01")
        self.assertIn("ChatGPT", item["origin"])
        self.assertTrue(item["selected"])
        self.assertFalse(item["warning"])

    def test_no_current_node_falls_back_only_to_a_single_chain(self):
        chat = sample_chat()
        del chat["current_node"]
        self.assertFalse(imp.parse_file("x.json", js(chat))["items"])
        del chat["mapping"]["old"]
        self.assertEqual(len(imp.parse_file("x.json", js(chat))["items"]), 1)
        chat["current_node"] = "bot"
        chat["mapping"]["bot"]["parent"] = "bot"
        with self.assertRaisesRegex(ValueError, "分支"):
            imp.parse_file("x.json", js(chat))

    def test_claude_skips_attachments_and_ignores_other_messages(self):
        chat = {"chat_messages": [
            {"sender": "human", "content": [{"type": "text", "text": "我还记得第一次搬家。"},
                                           {"type": "tool_result", "text": "工具回复"}],
             "created_at": "2020-04-20T23:01:00-07:00", "attachments": [{"content": "附件"}]},
            {"sender": "assistant", "text": "机器人回复"},
            {"sender": "human", "text": "本次不记录 -t -n"},
            {"sender": "friend", "text": "我和你相反。"},
        ]}
        result = imp.parse_file("claude.json", js([chat]))
        item, = result["items"]
        self.assertEqual(item["text"], "我还记得第一次搬家。")
        self.assertEqual(item["source_date"], "2020-04-20")
        self.assertTrue(item["selected"])
        self.assertEqual(result["skipped"], 3)

    def test_posts_and_dates_are_not_guessed(self):
        posts = {"posts": [
            {"data": [{"post": "My first road trip."}], "timestamp": "1704067200000"},
            {"content": "我在老家上学。", "date": "2017-02-29", "is_self": True},
            {"text": "我今天回学校走了一趟。", "is_self": True, "forwarded": True},
            {"text": "我不会入档。-n"},
            {"author": "assistant", "text": "AI 回复"},
            {"content": "我不是这个用户", "is_self": False}]}
        result = imp.parse_file("posts.json", js(posts))
        self.assertEqual([r["selected"] for r in result["items"]], [False, True, False])
        self.assertEqual([r["source_date"] for r in result["items"]], ["2024-01-01", "", ""])
        self.assertEqual(result["skipped"], 3)
        self.assertNotIn("不会入档", str(result))

    def test_individual_moment_and_diary(self):
        item, = imp.parse_file("item.json", js({"contentDesc": "我在风里骑车。", "createTime": 1704067200,
                                                 "isSelf": True}))["items"]
        self.assertEqual(item["source_date"], "2024-01-01")
        self.assertTrue(item["selected"])
        diary = "# 2020年1月8日\n我想起了1999年夏天。\n\n今天去了书店。\n\n2022/2/2\n\n去看了一场雨 -t"
        items = imp.parse_file("memo.md", diary.encode("utf-16"))["items"]
        self.assertEqual([r["source_date"] for r in items], ["2020-01-08", "2020-01-08", "2022-02-02"])
        self.assertEqual(items[-1]["text"], "去看了一场雨")
        self.assertTrue(all(not r["selected"] and r["warning"] for r in items))

    def test_chat_transcript_excludes_non_owner(self):
        chat = ("[2023/7/2 14:03] 我：我最喜欢游泳。\n每天一小时。\n"
                "小张：我的话不该被保留。\nAI: I usually do this too.\n"
                "**User:** I prefer the train. -t\n**Assistant:** I disagree.\n"
                "## User\n我更喜欢公园。\n## Assistant\n我的 AI 回复。")
        items = imp.parse_file("x.md", chat.encode("utf-8-sig"))["items"]
        self.assertEqual([r["text"] for r in items],
                         ["我最喜欢游泳。\n每天一小时。", "I prefer the train.", "我更喜欢公园。"])
        self.assertEqual(items[0]["source_date"], "2023-07-02")
        self.assertTrue(all(r["selected"] for r in items))

    def test_veto_never_reaches_preview(self):
        for suffix in ("-n", " -t -n -t", "-n-t", "\n\n-n", " -n\u200b", "\n-n\n-t", "-n\n下一行"):
            with self.subTest(suffix=suffix):
                text = "我不会进入预览。" + suffix
                self.assertNotIn("不会进入预览", str(imp.parse_file("x.txt", text.encode())))
                self.assertNotIn("不会进入预览", str(imp.parse_file("x.json", js({"messages": [
                    {"role": "user", "content": text}]}))))

    def test_ambiguous_roles_and_veto_after_label_on_continuation(self):
        chat = "你说：我住在城南。\nChatGPT 说：我是机器人。\nUser: 我有些秘密。\n住址：城南。-n"
        row, = imp.parse_file("x.txt", chat.encode())["items"]
        self.assertEqual(row["text"], "我住在城南。")
        self.assertFalse(row["selected"])
        row, = imp.parse_file("personal.pdf.txt", "我去过城南。".encode())["items"]
        self.assertIn("PDF", row["origin"])
        self.assertNotIn("personal", row["origin"])

    def test_veto_on_middle_line_and_suspicious_content_need_attention(self):
        quotes = ["他说我去海边。", "我喜欢这个故事，“这件事”", "请帮我查一查", "我用邮箱 a@b.test",
                  "我爱唱歌。Assistant: 我也一样。", "我转发的帖子", "我收到验证码 1234 -t",
                  "我会用电脑吗？", "I prefer an example.", "我不想记录。 -n\n我想。"]
        body = b"\n".join(js({"role": "user", "content": t}) for t in quotes)
        items = imp.parse_file("x.jsonl", body)["items"]
        self.assertEqual(len(items), len(quotes) - 1)
        self.assertTrue(all(not r["selected"] and r["warning"] for r in items))

    def test_docx_read_only_main_story(self):
        xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
               '<w:p><w:r><w:t>我喜欢</w:t></w:r><w:del><w:r><w:t>在下雨天</w:t></w:r></w:del>'
               '<w:r><w:t>读书。</w:t></w:r></w:p><w:p><w:r><w:t>我不记录。 -n</w:t></w:r></w:p>'
               '</w:body></w:document>')
        data = packed({"word/document.xml": xml, "word/comments.xml": "评论文字",
                       "word/media/image1.png": b"\xff\xfe"})
        row, = imp.parse_file("x.docx", data)["items"]
        self.assertEqual(row["text"], "我喜欢读书。")
        self.assertFalse(row["selected"])
        with self.assertRaisesRegex(ValueError, "外部声明"):
            imp.parse_file("x.docx", packed({"word/document.xml": '<!DOCTYPE x><x/>'}))

    def test_zip_reads_only_conversation_exports_in_memory(self):
        data = packed({"folder/conversations-01.json": js([sample_chat()]),
                       "folder/conversations-02.json": js([sample_chat()]), "metadata.json": "invalid"})
        with patch("builtins.open", side_effect=AssertionError("unexpected path read")):
            a, b = imp.parse_file("archive.zip", data)["items"]
        self.assertNotEqual(a["origin"], b["origin"])
        self.assertEqual(a["text"], b["text"])
        for payload in ({"../conversations.json": "[]"}, {"other.txt": "abc"},
                        {"conversations.json": "a" * (2 * imp.MIB)}):
            with self.assertRaises(ValueError):
                imp.parse_file("x.zip", packed(payload))

    def test_reject_invalid_files_without_echoing_private_text(self):
        for suffix, raw in (("json", b"private-invalid"), ("json", b"[{}]"), ("txt", b"\xff\x01"),
                            ("txt", b""), ("zip", b"not a zip"), ("exe", b"anything"),
                            ("docx", packed({"word/document.xml": "<broken"}))):
            with self.subTest(suffix=suffix):
                with self.assertRaises(ValueError) as error:
                    imp.parse_file("test." + suffix, raw)
                self.assertNotIn("private-invalid", str(error.exception))
        with patch.object(imp, "MAX_PREVIEW", 8):
            with self.assertRaisesRegex(ValueError, "分批"):
                imp.parse_file("x.txt", b"12345\n\n12345")
        with patch.object(imp, "MAX_ROWS", 1):
            with self.assertRaisesRegex(ValueError, "分批"):
                imp.parse_file("x.txt", b"one\n\ntwo")
        with self.assertRaisesRegex(ValueError, "32,768"):
            imp.parse_file("x.txt", b"q" * 32769)


if __name__ == "__main__":
    unittest.main()
