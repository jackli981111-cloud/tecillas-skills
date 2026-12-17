"""Synthetic print-edition checks. Never open or write a user archive."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'persona-core' / 'scripts'))
import book_design
from memoir import Chapter, Section


class TravelJournalBookTests(unittest.TestCase):
    def test_ticket_counts_topics_not_paragraphs_and_opens_first_existing_chapter(self):
        chapters = [Chapter('work', '做过的工作', [Section('开店', ['我在店里过年。', '我也在那里长大。']),
                                                   Section('同事和搭档', ['我帮朋友重新刷了门。'])]),
                    Chapter('days', '日常生活', [Section('周末', ['我在周末散步。'])])]
        html = book_design.render(chapters, lang="zh-CN")
        self.assertIn('class="ticket" href="#work">2 章 · 3 个主题', html)
        reduced = book_design.render(chapters[1:], lang="zh-CN")
        self.assertIn('class="ticket" href="#days">1 章 · 1 个主题', reduced)
        self.assertNotIn('我在店里过年。', reduced)

    def test_decorative_map_never_supplies_places_or_sample_data(self):
        empty = book_design.render([], lang="zh-CN")
        self.assertIn('class="route" aria-hidden="true"', empty)
        for sample in ('class="ticket"', 'class="byline"', '杭州', '拱宸桥', '小满', '2026', 'http://', 'https://'):
            self.assertNotIn(sample, empty)
        self.assertIn('这本书里还没有内容', empty)


class LocalizedBookTests(unittest.TestCase):
    def test_all_languages_have_complete_navigation_and_preserve_bookmarks(self):
        import re
        import family_book
        import language
        import memoir
        import book_languages as words
        chapters = [Chapter(k, name, [Section(t, ["I still keep the paper boat."]) for _, t in memoir.TOPICS[k]])
                    for k, name in memoir.CHAPTERS]
        english = book_design.render(chapters)
        self.assertIn('<h1>My Life</h1>', english)
        self.assertIn('Chapter 1', english)
        self.assertNotRegex(english, r'[\u3400-\u9fff]')
        targets = re.findall(r'<section id="([^"]+)"', english)
        self.assertEqual(set(language.LANGUAGES), set(words.LABELS))
        self.assertEqual(set(words.TOPIC_IDS), {t for group in memoir.TOPICS.values() for _, t in group})
        for lang in language.LANGUAGES:
            with self.subTest(lang=lang):
                self.assertEqual(len(words.TOPICS[lang]), len(words.TOPIC_IDS))
                self.assertEqual(set(words.CHAPTERS[lang]), set(dict(memoir.CHAPTERS)))
                document = book_design.render(chapters, lang=lang)
                self.assertIn('lang="' + lang + '"', document)
                self.assertIn('dir="rtl"' if lang == 'ar' else 'dir="ltr"', document)
                self.assertRegex(document, r'<h1(?: class="long")?>' + re.escape(words.LABELS[lang].life) + '</h1>')
                self.assertEqual(re.findall(r'<section id="([^"]+)"', document), targets)
                self.assertIn('I still keep the paper boat.', document)
                self.assertIn(words.LABELS[lang].contents, document)
                family = [dict(id=12, text='I kept the letter. mail@example.com', when='2018-01-09')]
                with self.assertRaises(ValueError) as err:
                    family_book.render([], lang=lang)
                self.assertEqual(str(err.exception), words.EDITION_ERRORS[lang].missing)
                checks = family_book.scan(family, lang=lang)
                self.assertEqual(checks["issues"][0]["value"], "mail@example.com")
                self.assertEqual(checks["issues"][0]["kind"], words.RISKS[lang]["邮箱"])
                self.assertEqual(set(words.RISKS[lang]), {key for key, _ in family_book.CHECKS} | {"人物称呼"})
                preview = family_book.checked_copy(family, '', True, '原话', lang)
                output = family_book.render(family, lang=lang)
                self.assertIn(preview['items'][0]['text'], output)
                self.assertIn(preview['items'][0]['date'], output)
                self.assertIn(words.LABELS[lang].hidden, output)
                self.assertNotIn('mail@example.com', output)
                if lang not in ('zh-CN', 'zh-TW', 'ja'):
                    self.assertNotRegex(document + output, r'[\u3400-\u9fff]')
        self.assertEqual(book_design.render([], lang='"><script>'), book_design.render([]))

    def test_localized_count_and_script_order(self):
        from book_languages import count
        for lang, amount, expected in [('en', 1, '1 chapter'), ('en', 3, '3 chapters'),
                                       ('ru', 21, '21 глава'), ('ru', 12, '12 глав'),
                                       ('pl', 22, '22 rozdziały'), ('pl', 21, '21 rozdziałów'),
                                       ('de', 3, '3 Kapitel'), ('ja', 2, '全2章'),
                                       ('tr', 4, '4 bölüm'), ('ko', 1, '총 1장')]:
            self.assertEqual(count(lang, 'chapters', amount), expected)

    def test_default_title_follows_language_but_custom_titles_do_not(self):
        import sqlite3
        import language
        import memoir
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        self.assertEqual(memoir.cover_info(db), ('My Life', ''))
        language.set_language(db, 'zh-CN')
        self.assertEqual(memoir.cover_info(db), ('我的人生', ''))
        memoir.set_cover(db, ['我的人生', 'Mia'])
        language.set_language(db, 'es')
        self.assertEqual(memoir.cover_info(db), ('我的人生', 'Mia'))
        memoir.set_cover(db, ['', 'Mia'])
        self.assertEqual(memoir.cover_info(db), ('Mi vida', 'Mia'))
        language.set_language(db, 'en')
        self.assertEqual(memoir.cover_info(db), ('My Life', 'Mia'))

    def test_multilingual_first_person_and_end_punctuation(self):
        import memoir
        for text in ('Yo vivía en una isla.', 'Je me souviens du bateau.', 'Ich spielte Klavier.',
                     'Kiedy byłem dzieckiem, mieszkałem w górach.', '저는 산에서 자랐어요.',
                     'أنا أحب المشي.', '私は海辺で育った。', 'Я помню бабушку.', 'ฉันชอบเดิน'):
            self.assertTrue(memoir.eligible(text, 'note'), text)
        for text in ('أنا أحب المشي؟', 'Can you write my story?', 'Por favor, traduce mi historia.'):
            self.assertFalse(memoir.eligible(text, 'note'), text)
        for source, final in [('私はここにいる', '。'), ('ฉันชอบเดิน', ''), ('मुझे याद है', '।'),
                              ('أنا أحب المشي', '.'), ('I walked', '.')]:
            self.assertEqual(memoir.sentence(source), source + final)

    def test_autobiographical_examples_in_each_language(self):
        import language
        import memoir
        examples = {
            'en': ('When I was little, Dad and I floated paper boats in the rain.', 'roots', 'My password'),
            'zh-CN': ('小时候我常和爸爸一起折纸船。', 'roots', '我的密码'),
            'zh-TW': ('小時候我常和爸爸一起摺紙船。', 'roots', '我的密碼'),
            'ja': ('私は海辺で育った。', 'roots', '私のパスワード'),
            'ko': ('저는 산에서 자랐어요.', 'roots', '저는 비밀번호'),
            'es': ('Viajé en tren por la costa.', 'journey', 'Yo guardo mi contraseña'),
            'fr': ('Je me souviens de mon premier emploi.', 'work', 'Je note mon mot de passe'),
            'de': ('Als ich klein war, malte ich oft mit Oma.', 'roots', 'Mein Passwort'),
            'it': ('Ho deciso di tornare a casa.', 'choices', 'Io uso la password'),
            'pt-BR': ('Eu trabalhava com minha mãe.', 'people', 'Minha senha'),
            'ru': ('Я помню свою бабушку.', 'people', 'Мой пароль'),
            'nl': ('Ik werkte in een bakkerij.', 'work', 'Mijn wachtwoord'),
            'pl': ('Kiedy byłam dzieckiem, mieszkałam nad rzeką.', 'roots', 'Moje hasło'),
            'tr': ('Çocukken her sabah denize giderdim.', 'roots', 'Benim şifrem'),
            'id': ('Saya pindah ke kota baru.', 'journey', 'Saya ingat kata sandi'),
            'vi': ('Tôi đi bộ mỗi sáng.', 'days', 'Tôi nhớ mật khẩu'),
            'th': ('ฉันเดินเล่นทุกเช้า', 'days', 'ฉันจำรหัสผ่าน'),
            'hi': ('मैंने तय किया कि घर लौटूँगा।', 'choices', 'मेरा पासवर्ड'),
            'ar': ('أنا أتمنى أن أعيش قرب البحر.', 'future', 'أنا أتذكر كلمة المرور'),
            'sv': ('Jag reste till en liten ö.', 'journey', 'Jag minns mitt lösenord'),
        }
        self.assertEqual(set(examples), set(language.LANGUAGES))
        for lang, (text, chapter, sensitive) in examples.items():
            with self.subTest(lang=lang):
                self.assertTrue(memoir.eligible(text, 'note'))
                self.assertEqual(memoir.chapter_for(text, 'note'), chapter)
                self.assertFalse(memoir.eligible(sensitive + ' abc', 'note'))
                self.assertFalse(memoir.eligible(text.rstrip('。.!।') + '?', 'note'))
                self.assertEqual(memoir.organize([dict(status='pending', kind='note', statement=text)]), [])
