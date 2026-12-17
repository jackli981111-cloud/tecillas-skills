"""Test the editor and both private views with synthetic memories only."""

from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "persona-core" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import core
import daily_hook
import memoir
import profile_location


def sections(rows):
    return ["".join(section.paragraphs)
            for chapter in memoir.organize(rows) for section in chapter.sections]


def note(text, status="active"):
    return {"status": status, "kind": "note", "statement": text}


class EditorTests(unittest.TestCase):
    def test_scenes_are_distinct_from_utility_notes_and_questionnaires(self):
        scene = "我记得她坐在地板上，替我把松出来的带子慢慢卷回去。"
        rows = [note(s) for s in (scene, "替我找一份童年的照片。", "公司资料编号 ABC",
                                  "对于「出门去哪里」这道情境题，我的选择是「河边」。")]
        self.assertEqual(sections(rows), [scene])

    def test_only_active_first_person_prose_without_repeated_or_invented_details(self):
        line = "我没赶上那班火车，也没想过要追。"
        rows = [note("那年我搬到了湖边。", "pending"), note(line),
                note("我后来在海边开了店。", "dismissed"), note("  " + line.rstrip("。") + "  "),
                note("那年我搬到了山脚。", "superseded"), note("那天我又去坐火车。")]
        self.assertEqual("".join(sections(rows)), line + "那天我又去坐火车。")

    def test_explicit_years_and_ages_sort_within_their_own_theme(self):
        early_year = "2004年，我坐火车去了海边。"
        late_year = "2018年，我坐火车回了山城。"
        young = "我8岁时，在院子里叠了第一只纸船。"
        older = "十二岁时，我把纸船放进小河。"
        grouped = sections([note(s) for s in (late_year, older, early_year, young)])
        self.assertCountEqual(grouped, [early_year + late_year, young + older])

    def test_unstated_dates_are_not_filled_in_and_quotes_keep_their_voice(self):
        first = "我一直记得那只旧收音机。"
        next_line = "我和爸爸一起听过它，也一起修过它！"
        english = "I never did learn to whistle."
        grouped = sections([note(first + "\n\n" + next_line), note(english)])
        self.assertCountEqual(grouped, [first + next_line, english])


class Page(HTMLParser):
    def __init__(self, document):
        super().__init__()
        self.elements = []
        self.words = []
        self.feed(document)
        self.close()

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.words.append(data)


class MemoirTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        home = Path(scratch.name).resolve()
        override = patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home),
                              CODEX_HOME=str(home / ".codex"), CLAUDE_CONFIG_DIR=str(home / ".claude"))
        override.start()
        self.addCleanup(override.stop)
        archive = home / "private"
        profile_location.bind_home(SCRIPTS.parent, archive)
        self.book = archive / "mylifebook.html"
        self.draft = archive / "PERSONA.md"
        core.run(["init"])

    def read(self):
        return self.book.read_text(encoding="utf-8")

    def submit(self, prompt):
        return daily_hook.handle({"hook_event_name": "UserPromptSubmit", "prompt": prompt})

    def capture(self, text, event, basis="explicit"):
        signal = {"scope": "personal", "key": "story", "kind": "experience",
                  "event": event, "statement": text, "basis": basis, "evidence": "私有佐证不进正文"}
        return core.run(["capture"], io.BytesIO(json.dumps(signal).encode()))

    def test_editor_omits_commands_metadata_and_private_annotations(self):
        memory = "我习惯清晨在河边散步"
        self.assertTrue(self.submit(memory + "。帮我看看明天的天气。"))
        self.assertTrue(self.submit(memory + "。-t"))
        self.assertFalse(self.submit("我平时拿着橙色风筝出门。-n"))
        for prompt in ("帮我把童年的记忆翻译成法语。", "我该去哪里买船票？",
                       "我把照片放在 https://example.invalid/album", "我以前用过这个命令。\n```sh\ngit status\n```"):
            self.assertTrue(self.submit(prompt + "\n-t"))
        with self.draft.open("a", encoding="utf-8") as notes:
            notes.write("我把这段手写批注只留在底稿里。\n")
        core.run(["card"])
        page = self.read()
        draft = self.draft.read_text(encoding="utf-8")
        self.assertEqual(page.count(memory), 1)
        for text in ("翻译成法语", "哪里买船票", "example.invalid", "git status", "手写批注"):
            self.assertIn(text, draft)
            self.assertNotIn(text, page)
        for text in ("橙色风筝", "明天的天气", "self.reported", "self.manual"):
            self.assertNotIn(text, page)

    def test_pending_dismissed_and_replaced_memories_follow_owner_decisions(self):
        old = "我小时候住在松林边。"
        new = "我小时候住在竹林边。"
        dismissed = "我小时候住在榕树下。"
        self.capture(old, "original")
        revised = self.capture(new, "revision", "observed")
        self.assertIn(old, self.read())
        self.assertNotIn(new, self.read())
        self.assertIn(new, self.draft.read_text(encoding="utf-8"))
        core.run(["confirm", str(revised["id"])])
        candidate = self.capture(dismissed, "other", "observed")
        core.run(["dismiss", str(candidate["id"])])
        page = self.read()
        self.assertIn(new, page)
        for text in (old, dismissed, "私有佐证", "revision"):
            self.assertNotIn(text, page)

    def test_chapter_and_theme_links_resolve_after_deletion(self):
        self.submit("小时候我折过一只纸船。 -t")
        self.submit("小时候我坐在院子里看星星。 -t")
        self.submit("小时候我爱听收音机。 -t")
        self.submit("我搬到海边之后才学会了游泳。 -t")

        def links():
            page = Page(self.read())
            ids = [a["id"] for _, a in page.elements if "id" in a]
            targets = [a["href"][1:] for t, a in page.elements if t == "a"]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertTrue(set(targets).issubset(ids))
            topics = [a["id"] for t, a in page.elements if t == "section"]
            self.assertTrue(set(topics[:len(topics)-1]).issubset(targets))
            return topics

        initial = links()
        self.assertEqual(len(initial), 4)
        key = "note-" + daily_hook.digest("小时候我折过一只纸船。")
        core.run(["forget", "--scope", "self.manual", "--key", key])
        self.assertEqual(links(), initial[1:])

    def test_cover_is_literal_offline_and_can_be_reset(self):
        self.assertIn("<h1>My Life</h1>", self.read())
        self.assertTrue(self.submit("我和朋友把船取名为 A & B。-t"))
        original = self.read()
        title, author = "河岸</title><script>&", "阿泉<img src=x>"
        core.run(["cover"], io.BytesIO(f"{title}\n{author}\n".encode("utf-8")))
        customized = self.read()
        page = Page(customized)
        for literal in (title, author, "我和朋友把船取名为 A & B。"):
            self.assertIn(literal, "".join(page.words))
        self.assertNotIn(title, customized)
        self.assertNotIn(author, customized)
        for tag, attrs in page.elements:
            self.assertNotIn(tag, ("script", "iframe", "object", "embed", "base", "form"))
            for name, value in attrs.items():
                self.assertFalse(name.startswith("on"), name)
                if name in ("href", "src", "xlink:href", "poster", "action", "srcset"):
                    self.assertTrue(value.startswith(("#", "data:image/")), value)
        self.assertNotRegex(customized, r"(?i)@import\b|url\(\s*['\"]?(?:https?:|//)")
        for invalid in ("一行\n", "题" * 25 + "\n作者\n", "书名\n" + "名" * 15 + "\n", "书名\n无\0效\n"):
            with self.assertRaises(ValueError):
                core.run(["cover"], io.BytesIO(invalid.encode("utf-8")))
            self.assertEqual(self.read(), customized)
        self.book.unlink()
        self.assertEqual(core.run(["card"])["book"], str(self.book))
        self.assertEqual(self.read(), customized)
        core.run(["cover"], io.BytesIO(b"\n\n"))
        self.assertIn("<h1>My Life</h1>", self.read())
        self.assertEqual(self.read(), original)

    def test_forget_removes_the_story_from_both_views_and_subsequent_rebuilds(self):
        forgotten = "我在风铃岛上的老屋里长大。"
        remaining = "我和同桌一起养过金鱼。"
        self.capture(forgotten, "my-home")
        self.assertTrue(self.submit(remaining + "-t"))
        self.assertIn(forgotten, self.read())
        core.run(["forget", "--scope", "personal", "--key", "story"])
        for rebuilt in (False, True):
            if rebuilt:
                self.book.unlink()
                self.draft.unlink()
                core.run(["card"])
            for path in (self.book, self.draft):
                content = path.read_text(encoding="utf-8")
                self.assertNotIn(forgotten, content)
                self.assertIn(remaining, content)

    def test_a_conflict_in_one_view_does_not_leave_old_prose_in_the_other(self):
        for edited, other in ((self.draft, self.book), (self.book, self.draft)):
            with self.subTest(edited=edited.name):
                line = "我在院子角落种了一棵杏树。"
                self.capture(line, "tree-" + edited.suffix[1:])
                self.assertIn(line, other.read_text(encoding="utf-8"))
                edited.write_text("这份修改由我保留。", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "committed"):
                    core.run(["forget", "--scope", "personal", "--key", "story"])
                self.assertEqual(edited.read_text(encoding="utf-8"), "这份修改由我保留。")
                self.assertNotIn(line, other.read_text(encoding="utf-8"))
                edited.unlink()
                core.run(["card"])
                self.assertNotIn(line, edited.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
