"""Language selection through the same local entry points as the host and Studio."""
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
import language
import profile_location
import studio


def call(op, **fields):
    return studio.run(dict(op=op, **fields))


class LanguageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        home = Path(folder.name).resolve()
        env = patch.dict(os.environ, HOME=str(home), USERPROFILE=str(home),
                         CODEX_HOME=str(home / ".codex"), CLAUDE_CONFIG_DIR=str(home / ".claude"))
        env.start()
        self.addCleanup(env.stop)
        self.root = home / "example"
        self.cli = ["--home", str(self.root)]
        self.book = self.root / "mylifebook.html"
        core.run(self.cli + ["init"])
        profile_location.bind_home(SCRIPTS.parent, self.root)

    def test_bcp47_region_script_and_invalid_host_data(self):
        for tag, expected in [("pt-PT", "pt-BR"), ("zh_Hant_TW", "zh-TW"), ("zh-HK", "zh-TW"),
                              ("zh-Hans-HK", "zh-CN"), ("en-GB", "en"), ("es-MX", "es"),
                              ("de-DE", "de"), ("ar-SA", "ar"), ("in-ID", "id"),
                              ("../../ar", None), ("  ", None), ("fr" * 100, None),
                              (["fr"], None), (None, None), ("unsupported", None)]:
            self.assertEqual(language.normalize(tag), expected, tag)

    def test_ai_install_then_override_and_return_to_automatic(self):
        self.assertEqual(call("state")["languagePreference"], "auto")
        self.assertEqual(call("state")["language"], "en")
        core.run(self.cli + ["init", "--ai-language", "zh-Hant-HK"])
        self.assertEqual(call("state")["language"], "zh-TW")
        call("language", language="fr")
        self.assertEqual(core.run(self.cli + ["ai-language", "es-MX"]), {"ok": True})
        self.assertEqual(call("state")["language"], "fr")
        self.assertEqual(call("language", language="auto")["language"], "es")
        self.assertIn('lang="es"', self.book.read_text())
        with self.assertRaises(ValueError):
            core.run(self.cli + ["ai-language", "unknown"])
        self.assertEqual(call("state")["language"], "es")
        with self.assertRaises(ValueError):
            call("language", language="ar<script>")

    def test_capture_respects_opt_out_and_never_infers_from_text(self):
        event = dict(hook_event_name="UserPromptSubmit", session_id="synthetic", aiLanguage="ja")
        self.assertFalse(daily_hook.handle(dict(event, prompt="I spent the day at the lake. -n")))
        self.assertEqual(call("state")["language"], "en")
        self.assertTrue(daily_hook.handle(dict(event, prompt="我骑车去了河边。 -t")))
        self.assertEqual(call("state")["language"], "ja")
        self.assertTrue(daily_hook.handle(dict(event, aiLanguage="unsupported", prompt="I went home on foot. -t")))
        self.assertEqual(call("state")["language"], "ja")
        self.assertIn('lang="ja"', self.book.read_text())
        call("pause")
        self.assertFalse(daily_hook.handle(dict(event, aiLanguage="de", prompt="I took the ferry back. -t")))
        self.assertEqual(call("state")["language"], "ja")

    def test_all_editions_preserve_writing_and_private_notes_while_paused(self):
        title, author = "我的人生", "Мира"
        call("cover", title=title, author=author)
        original = "我小时候在小河边放纸船。"
        call("save", text=original, people=["妈妈", "Renée"])
        before = call("state")["items"]
        notes = self.root / "PERSONA.md"
        manuscript = notes.read_bytes()
        call("pause")
        for code in language.LANGUAGES:
            with self.subTest(language=code):
                call("language", language=code)
                state = call("state")
                self.assertEqual((state["title"], state["author"], state["items"]), (title, author, before))
                self.assertFalse(state["enabled"])
                page = self.book.read_text()
                self.assertIn('lang="' + code + '"', page)
                if code == "ar":
                    self.assertIn('dir="rtl"', page)
                for part in (original, title, author):
                    self.assertIn(part, page)
        self.assertEqual(notes.read_bytes(), manuscript)

    def test_switch_invalidates_old_export_confirmation(self):
        key = call("save", text="I remember walking home with my father.")["id"]
        args = dict(ids=[key], title="First snow", style="原话")
        checked = call("scan", **args)
        core.run(self.cli + ["ai-language", "de-AT"])
        with self.assertRaises(ValueError):
            call("export", stamp=checked["stamp"], **args)
        fresh = call("scan", **args)
        page = call("export", stamp=fresh["stamp"], **args)["html"]
        self.assertIn('lang="de"', page)
        self.assertIn("First snow", page)
