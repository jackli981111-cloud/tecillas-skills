"""Edit retained statements into a local first-person book, without model calls.

The editor selects, groups, orders explicit dates and supplies end punctuation.
No narrator, invented scenes, deduced relationships, interpolated dates or reasons.
"""
from dataclasses import dataclass
import re
import unicodedata

from book_languages import LABELS
from language import get_language

DEFAULT_TITLE = LABELS["en"].life
CHAPTERS = (
    ("roots", "小时候"),
    ("journey", "去过的地方"),
    ("work", "做过的工作"),
    ("people", "家人和朋友"),
    ("days", "日常生活"),
    ("choices", "我看重什么"),
    ("pages", "其他回忆"),
    ("future", "以后的打算"),
)

# The first strong scene signal sets the chapter. Smaller recurring motifs
# supply section names, not facts about the owner. Do not use inferred ages.
SCENES = (
    ("future", r"将来|未来|往后我想|以后我想|我希望有一天|我打算|我想留给|写给|给未来|等我退休|有朝一日|我还想|one day i|i hope to|i plan to|in the future"),
    ("roots", r"小时候|童年|从小|小时的|儿时|老家|故乡|出生|长大的|小学|幼儿园|中学|高中|初中|上学时|学生时代|我的家乡|老屋|上学路上|childhood|hometown|as a (?:kid|child)|i grew up|i was born|primary school"),
    ("work", r"第一份工作|工作|做项目|上班|同事|工厂|修理铺|修理店|工作室|办公室|实习|入职|离职|辞职|转行|创业|公司|车间|职业|生意|工作台|开店|上工|编程|做产品|\bcareer\b|\bmy (?:first )?job\b|at work|office|colleague|workshop"),
    ("people", r"女儿|儿子|我家孩子|我的孩子|爱人|伴侣|妻子|丈夫|老婆|老公|婚礼|结婚|恋爱|我们相识|我们认识|女朋友|男朋友|好友|朋友|同桌|同学|师父|恩师|\b(?:wife|husband|partner|daughter|son|friends?|children|wedding|mentor)\b"),
    ("journey", r"旅行|出差|出行|旅途|远行|旅游|出游|离开家|搬家|搬到|移居|搬来|搬去|留学|异乡|火车|车票|高铁|列车|候机|靠窗|机场|坐飞机|坐船|轮渡|自驾|背包|沿途|旅馆|去过|走过的|徒步|train |travel|plane|flight|journey|road trip|moved to|left home"),
    ("people", r"爸爸|妈妈|父亲|母亲|父母|奶奶|爷爷|外婆|外公|姥姥|姥爷|哥哥|姐姐|妹妹|弟弟|家人|亲人|兄弟|姐妹|\b(?:dad|father|mother|mum|mom|parents|family|grandma|grandpa|sister|brother)\b"),
    ("choices", r"原则|底线|我选择|我决定|我宁愿|我更看重|我看重|我不接受|我不愿意|我相信|我坚持|对我来说|对我而言|我最在意|做决定|\bi (?:believe|decided|value|chose|would rather)\b"),
    ("days", r"习惯|通常|每天|总是|喜欢|平时|早餐|早晨|清晨|做饭|买菜|厨房|周末|晚饭|睡前|读书|看书|写字|写作|咖啡|散步|游泳|运动|球场|打球|拍照|摄影|爱好|吉他|钢琴|跑步|音乐|\bi (?:usually|prefer|always|often|generally|love)\b|morning|coffee|weekend"),
)

# Match positive scene cues in the writing itself. The interface language has
# no bearing on where a multilingual entry belongs. These rules only organize
# existing entries. They never select messages for capture.
SCENE_CUES = {
    "future": (
        r"將來|我打算|有一天我想|将来は|いつか私は|언젠가 저는|앞으로 저는|สักวันฉัน|भविष्य में|أتمنى أن|في المستقبل|"
        r"\b(?:i dream of|i want to someday|someday i|algún día quiero|espero poder|j’espère un jour|j'espère un jour|"
        r"un jour je voudrais|eines tages möchte ich|un giorno vorrei|um dia quero|я мечтаю|в будущем|"
        r"ooit wil ik|kiedyś chcę|bir gün istiyorum|suatu hari saya|tôi mong một ngày|en dag vill jag)\b"
    ),
    "roots": (
        r"小時候|兒時|長大時|故鄉|從小|幼稚園|子どもの頃|子供の頃|幼い頃|小さい頃|育った|生まれ|"
        r"내 어머니|우리 가족|어릴 때|어렸을 때|어린 시절|자랐|태어났|ตอนเด็ก|สมัยเด็ก|बचपन|जब मैं छोट|طفولتي|كنت صغير|"
        r"\b(?:when i was (?:little|young|a kid|a child)|growing up|i was raised|elementary school|"
        r"cuando era (?:niñ[oa]|pequeñ[oa])|mi infancia|crecí|nací|quand j[’']étais (?:petite?|enfant)|"
        r"mon enfance|j[’']ai grandi|als (?:ich ein )?kind|kindheit|aufgewachsen|als ich klein war|"
        r"da bambin[ao]|da piccol[ao]|cresciut[ao]|quando ero (?:bambin[ao]|piccol[ao])|quando (?:eu )?era criança|"
        r"minha infância|cresci|в детстве|моё детство|вырос(?:ла)?|родил(?:ся|ась)|"
        r"toen ik (?:klein|een kind) was|opgegroeid|mijn jeugd|w dzieciństwie|dzieckiem|"
        r"çocukken|küçükken|çocukluğumda|büyüdüm|waktu kecil|sewaktu kecil|saat kecil|masa kecil|"
        r"hồi nhỏ|hồi bé|khi còn nhỏ|tuổi thơ|lớn lên|när jag var (?:liten|barn)|min barndom|växte upp)\b"
    ),
    "work": (
        r"實習|職業|辦公室|創業|轉行|仕事|職場|働い|회사|직장|일했|ทำงาน|งานแรก|नौकरी|दफ़्तर|وظيفتي|عملي الأول|"
        r"\b(?:i worked|i started working|i got hired|trabajé|mi (?:primer )?trabajo|mi empleo|mon (?:premier )?(?:travail|emploi)|"
        r"j[’']ai travaillé|mein erster job|gearbeitet|meine arbeit|il mio (?:primo )?lavoro|ho lavorato|"
        r"meu (?:primeiro )?emprego|trabalhei|работал[аи]?|первой работе|первая работа|mijn eerste baan|ik werkte|"
        r"pierwsza praca|pierwszej pracy|pracowa(?:łem|łam)|ilk işim|çalıştım|bekerja|pekerjaan pertama|"
        r"công việc đầu tiên|làm việc|mitt första jobb|jag arbetade)\b"
    ),
    "journey": (
        r"旅遊|出國|火車|飛機|搭車|旅行に|電車|引っ越|여행|기차|이사했|ไปเที่ยว|เดินทาง|यात्रा|सफ़र|رحلتي|سافرت|"
        r"\b(?:i visited|my (?:first )?trip|i flew|i took a train|viajé|mi viaje|me mudé|j[’']ai voyagé|mon voyage|"
        r"meine reise|ich reiste|umgezogen|ho viaggiato|il mio viaggio|viajei|minha viagem|путешествовал[аи]?|"
        r"поехал[аи]?|переехал[аи]?|ik reisde|mijn reis|pojecha(?:łem|łam)|podróż|seyahat|taşındım|seyahate|"
        r"bepergian|perjalanan|pindah ke|chuyến đi|đi du lịch|jag reste|min resa)\b"
    ),
    "people": (
        r"媽媽|父親|母親|爺爺|親人|兒子|結婚|お母さん|お父さん|家族|友達|祖母|祖父|"
        r"어머니|아버지|가족|할머니|친구|엄마|아빠|ครอบครัว|คุณแม่|คุณพ่อ|परिवार|माँ|पिता|أمي|أبي|عائلتي|جدتي|"
        r"\b(?:mother|grandmother|grandfather|familia|madre|padre|abuela|abuelo|amigos|famille|mère|père|grand-mère|"
        r"familie|mutter|vater|eltern|oma|opa|famiglia|nonna|nonno|amici|família|mãe|pai|avó|"
        r"семь(?:я|ю|и|ёй)|мам(?:ой|[ауые])|пап(?:ой|[ауые])|бабушк(?:ой|[ауие])|друзья|moeder|vader|ouders|"
        r"rodzin[ąayę]|mam[ąaę]|tat[ąaę]|babci[ąaę]|annem\w*|babam\w*|ailem\w*|keluarga|ibu saya|ayah saya|"
        r"gia đình|mẹ tôi|bố tôi|familj|mamma|pappa|föräldrar)\b"
    ),
    "choices": (
        r"我選擇|我決定|對我來說|大切に|決めた|결심했|เลือกที่จะ|मैंने तय|قررت|"
        r"\b(?:i made up my mind|decidí|elegí|j[’']ai choisi|j[’']ai décidé|ich entschied|entschieden|"
        r"ho deciso|ho scelto|decidi|escolhi|я решила?|ik besloot|zdecydowa(?:łam|łem)|karar verdim|"
        r"memutuskan|quyết định|jag bestämde)\b"
    ),
    "days": (
        r"週末|毎朝|매일|주말|ทุกเช้า|हर सुबह|كل صباح|"
        r"\b(?:every day|each day|every evening|i enjoy|cada mañana|todos los días|chaque matin|tous les jours|"
        r"jeden morgen|jeden tag|ogni mattina|ogni giorno|todas as manhãs|todos os dias|каждое утро|каждый день|"
        r"elke ochtend|elke dag|codziennie|co rano|her sabah|her gün|setiap pagi|setiap hari|"
        r"mỗi sáng|mỗi ngày|varje morgon|varje dag)\b"
    ),
}
SCENES = tuple((key, re.compile(expr + "|" + SCENE_CUES[key], re.I)) for key, expr in SCENES)
TOPICS = {
    "roots": (
        ("纸船", "纸船"), ("收音机|录音机|磁带|唱片", "家里的声音"),
        ("学校|小学|中学|初中|高中|上学|同桌|老师|school", "上学的时候"),
        ("吃|饭|厨房|灶|包子|面条", "小时候吃的东西"),
        ("院子|庭院|院里|院门", "院子里"), ("爸爸|父亲|father|dad", "父亲"),
        ("妈妈|母亲|mother", "母亲"), ("故乡|老家|长大|出生|老屋", "老家"), ("", "小时候的事")),
    "journey": (
        ("火车|高铁|列车|车票|train", "火车上"), ("飞机|机场|候机|flight", "坐飞机"),
        ("搬|移居|租房|租屋|异乡|moved", "住过的地方"), ("海边|海岛|沿海", "海边"),
        ("渡轮|坐船|轮渡", "坐船"), ("背包|行李|箱子", "行李"), ("", "出门在外")),
    "work": (
        ("第一份工作|first job", "第一份工作"), ("修理|维修|修好|修表|焊接", "修东西"),
        ("创业|开店|开张", "自己做生意"), ("采访|广播|录音|录制|剪带子", "采访和录音"), ("同事|团队|伙伴", "同事和搭档"),
        ("离职|辞职|转行", "离开一份工作"), ("", "工作里的事")),
    "people": (
        ("外公|姥爷", "外公"), ("外婆|姥姥", "外婆"), ("爷爷", "爷爷"), ("奶奶", "奶奶"),
        ("女儿|daughter", "我和女儿"), (r"儿子|\bson\b", "我和儿子"), ("孩子", "和孩子在一起"),
        ("爸爸|父亲|father|dad", "我和爸爸"), ("妈妈|母亲|mother|mom", "我和妈妈"),
        ("婚礼|结婚|丈夫|妻子|爱人|伴侣|wife|husband|partner", "我和爱人"),
        ("朋友|同学|friends?", "我和朋友"), ("师父|恩师", "我的老师"), ("", "身边的人")),
    "days": (
        ("清晨|早晨|早餐|早上|起床|morning", "早上"), ("周末|周六|周日|weekend", "周末"),
        ("厨房", "厨房里"), ("晚饭|做饭|做菜|买菜|饭桌", "一日三餐"), ("咖啡|coffee", "咖啡"),
        ("跑步|散步|走路|步行", "走路和跑步"), ("高尔夫|球场|打球|golf", "球场上"),
        ("拍照|照片|摄影|相机|相册", "拍照"), ("看书|写作|写字|读书|阅读", "看书和写字"),
        ("音乐|录音|吉他|钢琴", "我听见的声音"), ("晚上|夜里|睡前|入睡", "晚上"), ("", "我的日常")),
    "choices": (
        ("旧磁带|老物件|旧物|老照片|纪念品", "怎么处理旧东西"), ("答应|许诺|承诺|说好|约定", "答应过的事"),
        ("决定|选择|取舍|宁愿|放弃|舍得|chose|decided", "我做的决定"),
        ("原则|底线|边界|拒绝|不接受", "我的底线"), ("沟通|表达|相处|说话", "怎么和人相处"),
        ("", "我看重的事")),
    "pages": (("大学|校园|读研|毕业|求学|university|college", "上学的事"), ("照片|相片|相机|相册", "旧照片"), ("信封|来信|一封信", "写信和收信"),
              ("纸船", "纸船"), ("", "我还记得的事")),
    "future": (("留下|留给|传给|交给|送给", "我想留下什么"), ("写给|一封信", "写给你的话"),
               ("饭桌|餐桌|团圆|团聚", "再见面的时候"), ("想去|想看|想走|旅行", "还想去的地方"), ("", "我的愿望")),
}
TOPICS = {k: tuple((re.compile(p, re.I), label) for p, label in rules) for k, rules in TOPICS.items()}
BY_KIND = {"preference": "days", "decision": "choices", "value": "choices",
           "communication": "choices", "boundary": "choices"}
TECH = re.compile(r"(?im)(?:^|\n)\s*(?:[\x60]{3}|~~~|#{1,6}\s|[$>]\s|(?:ls|git|curl|pip|npm|sudo|python3?)\s)"
                  r"|https?://|\w@[\w.-]+\.\w+|<[/!a-z]|!\[|"
                  r"(?:密码|口令|验证码|密钥|身份证号|银行卡号|手机号|电话号码|password|api[_ -]?key|access[_ -]?token)|\d{9,}")
# Apply the same sensitive-content exclusion to additional writing systems.
PRIVATE_TERMS = re.compile(
    r"密碼|驗證碼|身分證|パスワード|暗証番号|비밀번호|인증번호|รหัสผ่าน|पासवर्ड|كلمة (?:المرور|السر)|"
    r"\b(?:contraseña|mot de passe|passwort|senha|пароль|wachtwoord|hasło|şifrem?|kata sandi|mật khẩu|lösenord)\b", re.I)
TASK = re.compile(r"(?im)(?:^|[。！？!?\n，,；;]\s*)(?:帮我|请你|能不能帮|能否帮|麻烦你|请帮|请把|请将|请查|"
                  r"请写|帮忙|请记住|记住这|给我写|给我列|提醒我|翻译下|翻译成|查一下|生成一|搜索一下|假如我|假设我|角色扮演|示例[：:]|例句[：:]|"
                  r"^替我|替我(?:找|写|查|整理|翻译|做一)|please\b|can you\b|could you\b|translate\b|rewrite\b|pretend\b)")
VOICE = re.compile(r"我|咱|小時候|記得|那年|那天|当年|小时候|以前|从前|童年|从小|记得|上学时|那时候|曾经|第一次|故乡|老家|出生|长大|爸爸|妈妈|"
                   r"父亲|母亲|外公|外婆|爷爷|奶奶|姥姥|姥爷|女儿|儿子|爱人|孩子|[年岁]时|"
                   r"\b(?:I|my|our|we|when I|mom|dad|grandma|grandpa)\b", re.I)
YEAR = re.compile(r"(?<!\d)((?:1[5-9]|20)\d\d)\s*年")
AGE = re.compile(r"(?<!\d)([1-9]\d?|[一二三四五六七八九十两]{1,3})岁")
HAN = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")
# Recognize common autobiographical openings in already-saved notes only.
# This filter never opts a chat message into capture.
OTHER_VOICE = re.compile(
    r"^(?:私[はがもとのに]|僕[はがもの]|子どもの頃|子供の頃|小さい頃|幼い頃|저는|나는|내가|제가|내 어머니|우리 가족|어릴 때|어렸을 때|"
    r"ฉัน|ผม|ตอนเด็ก|मैं|हमने|मैंने|मेरा|मेरी|मुझे|जब मैं|كنت |أنا |أتذكر |عندما كنت |في طفولتي|سافرت |قررت |"
    r"(?:j[’']|lorsque j[’']|quand j[’'])|"
    r"(?:yo|recuerdo|cuando era|crecí|nací|viajé|decidí|mi familia|mi infancia|mi (?:primer )?trabajo|je|mon père|ma mère|mes parents|"
    r"ich|als ich|als kind|mein|meine|wir|io|ricordo|quando ero|da bambin[ao]|da piccol[ao]|ho (?:deciso|scelto|viaggiato)|mio|mia|"
    r"eu|minha|meu|lembro|quando eu|quando era criança|cresci|viajei|"
    r"я|мы|в детстве я|когда я|моя|мой|ik|mijn|toen ik|pamiętam|kiedy byłem|kiedy byłam|w dzieciństwie|"
    r"pojecha(?:łem|łam)|zdecydowa(?:łem|łam)|mój|moja|"
    r"ben|benim|çocukken|küçükken|annem|babam|ailem|hatırlıyorum|ilk işim|"
    r"saya|aku|sewaktu kecil|waktu kecil|tôi|chúng tôi|hồi nhỏ|hồi bé|khi còn nhỏ|jag|min familj|när jag)\b)", re.I)
OTHER_TASK = re.compile(
    r"(?:^|[。！？!?\n，,；;.]\s*)(?:請幫|請你|幫我|por favor|puedes|peux-tu|pourrais-tu|bitte |kannst du|per favore|"
    r"você pode|пожалуйста|можешь|kun je|proszę|lütfen|tolong|hãy |กรุณา|कृपया|من فضلك|kan du|"
    r"(?:私|僕).{0,60}(?:ください|お願い)|(?:저|제).{0,60}(?:주세요|부탁))", re.I)
DIGITS = "零一二三四五六七八九"
CLOSING = "。！？…!?.,，；;：:、”’」』】）》)]}\"'"


@dataclass
class Section:
    title: str
    paragraphs: list


@dataclass
class Chapter:
    key: str
    title: str
    sections: list


def when(text):
    """Only compare overt, compatible time signals at the start of a passage."""
    head = text[:14]
    year = YEAR.search(head)
    if year:
        return ("year", int(year[1]))
    age = AGE.search(head)
    if age and head[:age.start()].strip() in ("", "我", "在我", "那年我", "那年"):
        raw = age[1].replace("两", "二")
        if raw.isdecimal():
            return ("age", int(raw))
        tens, sep, unit = raw.partition("十")
        if sep and len(tens) < 2 and len(unit) < 2 and "十" not in unit:
            return ("age", (DIGITS.find(tens) if tens else 1) * 10 + DIGITS.find(unit))
        if len(raw) == 1:
            return ("age", DIGITS.find(raw))
    return ("", 0)


def chapter_for(text, kind):
    clock, value = when(text)
    if clock == "age" and 0 < value < 18:
        return "roots"
    for key, pattern in SCENES:
        if pattern.search(text):
            return key
    return BY_KIND.get(kind, "pages")


def eligible(text, kind):
    """Non-narrative notes remain in the private manuscript and in recall."""
    if (not text or TECH.search(text) or PRIVATE_TERMS.search(text) or TASK.search(text)
            or OTHER_TASK.search(text[:256]) or "这道情境题，我的选择是" in text):
        return False
    if kind == "note":
        if not (VOICE.search(text) or OTHER_VOICE.search(text) or when(text)[0]):
            return False
        if text.rstrip().endswith(("?", "？", "؟")) and not re.search(r"[。.!！]", text):
            return False
    return True


def sentence(text):
    text = text.strip()
    if text and text[-1] not in CLOSING + "؟؛،।॥":
        if re.search(r"[\u0e00-\u0e7f]$", text):
            return text
        if re.search(r"[\u0900-\u097f]$", text):
            return text + "।"
        return text + ("。" if HAN.search(text) else ".")
    return text


def passage(blocks):
    # Join short neighboring statements under one motif without adding links
    # like "so", "later" or "since then" that the owner never supplied.
    paragraphs = []
    batch = ""
    for text in blocks:
        lines = [sentence(t) for t in text.splitlines() if t.strip()]
        if len(lines) != 1 or len(lines[0]) > 68:
            if batch:
                paragraphs.append(batch)
                batch = ""
            paragraphs.extend(lines)
            continue
        line = lines[0]
        if batch and (len(batch) + len(line) > 134 or bool(HAN.search(batch)) != bool(HAN.search(line))):
            paragraphs.append(batch)
            batch = ""
        batch += (" " if batch and not HAN.search(line) else "") + line
    if batch:
        paragraphs.append(batch)
    return paragraphs


def organize(rows):
    """Make each eligible passage appear in one chapter and one theme only."""
    groups = {}
    seen = set()
    for row in rows:
        if row["status"] != "active":
            continue
        text = row["statement"].strip()
        kind = row["kind"]
        if not eligible(text, kind):
            continue
        normalized = unicodedata.normalize("NFC", " ".join(text.split())).rstrip("。.")
        if normalized in seen:
            continue
        seen.add(normalized)
        chapter = chapter_for(text, kind)
        title = next(name for match, name in TOPICS[chapter] if match.search(text))
        groups.setdefault(chapter, {}).setdefault(title, []).append((when(text), text))
    book = []
    for key, title in CHAPTERS:
        if key not in groups:
            continue
        sections = []
        for heading, entries in groups[key].items():
            clocks = {k for (k, _), _ in entries}
            if len(clocks) == 1 and "" not in clocks:
                entries.sort(key=lambda entry: entry[0][1])
            sections.append(Section(heading, passage(text for _, text in entries)))
        book.append(Chapter(key, title, sections))
    return book


def cover_info(db):
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='book_cover'").fetchone():
        row = db.execute("SELECT title,author FROM book_cover WHERE id=1").fetchone()
        if row:
            return row[0] or LABELS[get_language(db)].life, row[1]
    return LABELS[get_language(db)].life, ""


def set_cover(db, lines):
    """The owner can opt into a title and pen name locally. No identity inference."""
    if len(lines) != 2 or any(len(v) > limit or any(not c.isprintable() for c in v)
                              for v, limit in zip(lines, (24, 14))):
        raise ValueError("Use a title of up to 24 characters and a pen name of up to 14 on separate lines.")
    title, author = lines
    db.execute("""CREATE TABLE IF NOT EXISTS book_cover(
               id INTEGER PRIMARY KEY CHECK(id=1), title TEXT NOT NULL, author TEXT NOT NULL)""")
    db.execute("INSERT OR REPLACE INTO book_cover(id,title,author) VALUES(1,?,?)", (title, author))
    return {"updated": True}


def publish(db, directory):
    from book_store import write_book
    from book_design import render
    from studio_data import book_rows
    rows = book_rows(db)
    chapters = organize(rows)
    title, author = cover_info(db)
    return write_book(directory, render(chapters, title, author, lang=get_language(db)))
