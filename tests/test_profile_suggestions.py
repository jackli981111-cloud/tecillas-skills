"""Only hand-written examples. Profile clues never need a user's real archive."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "persona-core" / "scripts"))
from profile_suggestions import suggest


def item(text, key=1, **kwargs):
    return dict(id=key, text=text, **kwargs)


class SuggestionTests(unittest.TestCase):

    def test_explicit_owner_work_examples_and_interests(self):
        rows = [item("我用 Python 写了一个排班工具。", 1),
                item("我在公司负责 PCB 设计和电气集成。", 2),
                item("我喜欢徒步和摄影。", 3), item("我最喜欢的运动是高尔夫。", 4)]
        saved = deepcopy(rows)
        self.assertEqual(suggest(rows), [
            dict(kind="interest", name="高尔夫", source=4),
            dict(kind="interest", name="徒步", source=3),
            dict(kind="interest", name="摄影", source=3),
            dict(kind="skill", name="PCB设计", source=2),
            dict(kind="skill", name="电气集成", source=2),
            dict(kind="skill", name="Python", source=1)])
        self.assertEqual(rows, saved)

    def test_english_and_bilingual_tool_labels(self):
        rows = [item("I built a sales dashboard using Python and SQL.", 1),
                item("I enjoy hiking, playing golf and cycling.", 2),
                item("I’m proficient in C++, C# and Node.js.", 3),
                item("我常用 Excel 和 SQL 做数据分析。", 4)]
        self.assertEqual([(v["kind"], v["name"], v["source"]) for v in suggest(rows)], [
            ("skill", "Excel", 4), ("skill", "SQL", 4),
            ("skill", "C++", 3), ("skill", "C#", 3), ("skill", "Node.js", 3),
            ("interest", "Hiking", 2), ("interest", "Golf", 2),
            ("interest", "Cycling", 2), ("skill", "Python", 1)])

    def test_reject_tasks_hopes_question_negation_and_other_speakers(self):
        for statement in (
            "我想学 Python。", "我会 Python 吗？", "我希望能用 Excel 写脚本。", "我不会写 SQL。",
            "我的朋友擅长摄影。", "我哥哥说，我喜欢徒步。", "我在学吉他。", "帮我写一份简历，我擅长编程。",
            "请用 Python 写一个排班工具。", "假设我擅长团队管理。", "我喜欢朋友拍的照片。", "我喜欢徒步攻略。",
            "我会用 Python，但我并不擅长。", "我喜欢阅读 -n", "我会用 Python 处理数据，怎么写脚本？",
            "If I use SQL, would that work?", "I hope to learn Python.", "I'm learning SQL.",
            "My friend uses Photoshop.", "She said, I enjoy cooking.", 'I said "I know SQL."',
            "Can I use Python to generate slides?", "I don't enjoy cycling.", "I know Excel but not SQL.",
            "I love hiking videos.", "I used to love golf.", "Photography and music.",
        ):
            with self.subTest(statement=statement):
                self.assertEqual(suggest([item(statement)]), [])

    def test_private_record_skips_whole_source_not_just_sensitive_clause(self):
        for extra in ("我叫张三", "邮箱 name@example.com", "电话 310-555-0100", "住在我家",
                      "我的收入和工资", "病历", "机密项目", "地址为海棠路16号", "密码是秘密",
                      "private note", "secret", "https://example.com", "my salary", "medical treatment"):
            with self.subTest(extra=extra):
                self.assertEqual(suggest([item("我喜欢跑步。" + extra)]), [])

    def test_scope_change_and_deletion_take_effect_on_next_read(self):
        self.assertEqual(suggest([item("我喜欢跑步。", k, **flag) for k, flag in enumerate((
            {"hidden": True}, {"related": [8]}, {"quiz": True}, {"status": "pending"},
            {"draft": "我喜欢羽毛球。"}, {"draft": "我不喜欢跑步。"}
        ), 1)]), [])
        self.assertEqual(suggest([item("我喜欢摄影。", draft="我喜欢摄影和游泳。")]),
                         [{"kind": "interest", "name": "摄影", "source": 1}])
        self.assertEqual(suggest([item("我喜欢阅读。", 8, reason="我会用 Python。", people=["SQL"])]),
                         [{"kind": "interest", "name": "阅读", "source": 8}])
        self.assertFalse(suggest([]))

    def test_deduplicate_by_latest_id_and_never_return_body_or_grades(self):
        rows = [item("我是设计师。", 12), item("我精通 PYTHON，已工作 3 年。", 8),
                item("I use Python at work.", 2), item("我会用 Python。", 19, hidden=True)]
        self.assertEqual(suggest(rows), [dict(kind="skill", name="Python", source=8)])
        self.assertEqual(suggest(rows[:1] + rows[2:]), [dict(kind="skill", name="Python", source=2)])

    def test_two_independent_caps_and_invalid_input(self):
        tool_names = "Python SQL C++ C# Java Git React Vue Excel Figma TypeScript JavaScript Photoshop Docker Rust Linux Word AWS MATLAB CSS HTML Blender".split()
        hobbies = "滑雪 阅读 徒步 跑步 摄影 围棋 瑜伽 钓鱼 桌游 唱歌 吉他 写作 攀岩 旅行 滑板 美食 烘焙 电影 看书 画画 游泳 露营".split()
        rows = [item("我会" + tool + "。", i + 1) for i, tool in enumerate(tool_names)]
        rows += [item("我喜欢" + h + "。", i + 23) for i, h in enumerate(hobbies)]
        labels = suggest(rows)
        self.assertEqual(len(labels), 40)
        self.assertEqual([x["name"] for x in labels if x["kind"] == "interest"], hobbies[::-1][:20])
        self.assertEqual([x["name"] for x in labels if x["kind"] == "skill"], tool_names[::-1][:20])
        self.assertEqual(suggest([None, {}, item(None), item("我喜欢滑雪。", True), item("我喜欢跑步。" * 1000)]), [])
