"""Synthetic tests for the offline, read-only story and decision views."""

from copy import deepcopy
from datetime import date
import json
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "persona-core" / "scripts"))
import recap


def story(key, text, **kwargs):
    return {"id": key, "text": text, **kwargs}


def view(*rows):
    return recap.enrich(rows, today="2026-12-17")


class RecapTests(unittest.TestCase):
    def test_three_dates_do_not_collapse_into_one(self):
        page = view(
            story(1, "2008年12月17日，我从小镇搬到了城里。", source_date="2024-12-17", added="2026-12-17"),
            story(2, "我七岁时在海边捡贝壳。", source_date="2009-12-17", added="2026-12-11"),
            story(3, "小时候，我常和妹妹下棋。", added="2026-12-10"),
            story(4, "我常在海边散步。", source_date="1991-03-02", added="2026-12-18"),
            story(5, "那年我进了高中。", when="2008", added="2010-05-21"))
        self.assertEqual(page["anniversary"], [1])
        self.assertEqual(page["week"], [1, 2])
        self.assertEqual(page["years"], {"2008": [5, 1]})
        self.assertEqual([r["dateLabel"] for r in page["items"]], ["2008-12-17", "七岁", "小时候", "", "2008"])
        self.assertEqual(page["items"][0]["source_date"], "2024-12-17")

    def test_owner_can_override_the_year_without_inventing_month_or_day(self):
        page = view(story(1, "2015年12月17日，我又去了山城。", when="2013"),
                    story(2, "2012年12月17日，我回到了海边。", when="2013-07"),
                    story(3, "那次雨下得特别大。", when="2013-12-17"),
                    story(4, "2026-12-17 我第一次见到雪。"),
                    story(5, "In 2021, I played golf with my dad."))
        self.assertEqual(page["anniversary"], [3])
        self.assertEqual(list(page["years"]), ["2026", "2021", "2013"])
        self.assertEqual(page["years"]["2013"], [1, 2, 3])
        self.assertEqual(page["items"][4]["persons"], ["爸爸"])

    def test_no_guessed_year_from_plans_or_conflicts(self):
        page = view(story(1, "2008年和2015年，我先后去过两次。"),
                    story(2, "我希望在2030年回老家。"),
                    story(3, "2025年2月29日，我在操场跑步。"),
                    story(4, "In 2007 I went to sea. I came back in 2009."),
                    story(5, "NH-2048-12"), story(6, "我儿子七岁时，我们去了河边。"))
        self.assertFalse(page["years"])
        self.assertFalse(page["anniversary"])
        self.assertTrue(all(not r["dateLabel"] for r in page["items"]))

    def test_roles_are_mentions_and_explicit_names_override_the_guess(self):
        rows = view(story(1, "父亲告诉我，爸爸也会害怕。", people=["阿青", "阿青"]),
                    story(2, "我和父亲、妈妈去给爸爸买鞋。"),
                    story(3, "我和外祖父去公园下棋。"), story(4, "我爸妈住在路对面。"),
                    story(5, "我第一次见朋友的爸爸。"), story(6, "I met her mom."),
                    story(7, "采访小李的爸爸。"))["items"]
        self.assertEqual([r["persons"] for r in rows],
                         [["阿青"], ["爸爸", "妈妈"], ["外公"], ["父母"], [], [], []])

    def test_subject_and_time_of_wishes_are_not_ambiguous(self):
        line = "为了多陪家人，我不再出差。"
        rows = view(story(1, "妈妈因为我上大学，非常高兴。"), story(2, line),
                    story(3, "我爸爸说他不吃茶叶蛋，因为我不喜欢。"),
                    story(4, "2024年，我希望有更多的假期。"))["items"]
        self.assertEqual([r["why"] for r in rows], ["", line, "", ""])
        self.assertEqual(rows[-1]["year"], "2024")

    def test_reasons_are_literal_and_draft_is_not_a_source(self):
        text = "我喜欢坐火车，因为一路能看见河。"
        rows = view(story(1, text, draft="我坐飞机，因为能省时间。"),
                    story(2, text, reason="当时车站离家近。"),
                    story(3, "我决定改坐飞机。那天特别冷。"),
                    story(4, "我妈说，因为太晚了，她不想出门。"),
                    story(5, "爸爸说：“我坐船，因为很近。”"),
                    story(6, "I chose to walk because I had time."))["items"]
        self.assertEqual([r["why"] for r in rows],
                         [text, "当时车站离家近。", "", "", "", "I chose to walk because I had time."])

    def test_only_topics_with_shared_clues_create_pairs(self):
        rows = [story(1, "我更愿意坐火车，因为途中能看书。", when="2025"),
                story(2, "我出差坐飞机。", when="2013"),
                story(3, "我当时坐地铁上班。", when="2015"),
                story(4, "我后来在海边租房。"),
                story(5, "我每个周末读一点书。"),
                story(6, "我每天看一遍菜谱。")]
        page = view(*rows)
        self.assertEqual(len(page["pairs"]), 1)
        pair = page["pairs"][0]
        self.assertEqual((pair["left"], pair["right"]), (2, 1))
        self.assertIn("？", pair["question"])
        self.assertFalse(view(story(1, "我每天坐火车。"), story(2, "我每天坐火车"))["pairs"])

    def test_no_hidden_answers_or_quiz_wording_in_recommendations(self):
        page = view(story(1, "我和妈妈去买菜。", when="2004"),
                    story(2, "我和妈妈坐船。", when="2018-12-17", added="2026-12-17", hidden=True),
                    story(3, "如果你和妈妈去旅行，选哪里？", quiz=True, added="2026-12-17"),
                    story(4, "我当时和妈妈一起去的。", related=[1]))
        self.assertEqual(page["years"], {"2004": [1]})
        self.assertFalse(page["pairs"] or page["week"] or page["anniversary"])
        self.assertEqual(page["items"][2]["persons"], [])
        self.assertEqual(page["items"][3]["persons"], [])

    def test_personal_prompts_and_stable_json_without_modifying_sources(self):
        data = [story(1, "我和爸爸放纸船。"), story(2, "我和爸爸去挑西瓜。"),
                story(3, "我在公司辞职了。"), story(4, "我最喜欢坐火车。")]
        snapshot = deepcopy(data)
        page = recap.enrich(data, date(2026, 12, 17))
        self.assertEqual(page, json.loads(json.dumps(view(*data))))
        self.assertEqual(snapshot, data)
        self.assertEqual(page["pairs"][0]["topic"], "爸爸")
        self.assertIn("纸船", page["items"][0]["prompt"])
        self.assertIn("爸爸", page["items"][1]["prompt"])
        for row in page["items"]:
            self.assertEqual(len(set(row["options"])), 3)
            self.assertTrue(row["chapter"] and row["topic"])
        self.assertEqual(view(), dict(items=[], week=[], years={}, anniversary=[], pairs=[]))
