"""Derive private views from current records, without storing guesses or usage data."""

from collections import defaultdict
from datetime import date, datetime, timedelta
import re

import memoir


CHAPTER_NAMES = dict(memoir.CHAPTERS)
TOPIC = dict(roots="童年", journey="出行", work="工作", people="家人和朋友",
             days="日常", choices="选择", pages="回忆", future="愿望")

# These are *mentions*, not identities or claims of kinship. User tags take priority.
ROLES = (
    ("爸爸", r"爸爸|父亲(?!节)|老爸|我爸(?!妈)|\b(?:dad|father)\b"),
    ("妈妈", r"妈妈|母亲(?!节)|老妈|我妈|\b(?:mom|mum|mother)\b"),
    ("父母", r"爸妈|父母|\bparents\b"),
    ("爷爷", r"爷爷|祖父|\b(?:grandpa|grandfather)\b"),
    ("奶奶", r"奶奶|祖母|\b(?:grandma|grandmother)\b"),
    ("外婆", r"外婆|姥姥|外祖母"), ("外公", r"外公|姥爷|外祖父"),
    ("女儿", r"女儿|\bdaughter\b"), ("儿子", r"儿子|\bson\b"),
    ("妻子", r"妻子|老婆|\bwife\b"), ("丈夫", r"丈夫|老公|\bhusband\b"),
    ("哥哥", r"哥哥|我哥"), ("姐姐", r"姐姐|我姐"), ("弟弟", r"弟弟|我弟"),
    ("妹妹", r"妹妹|我妹"), ("伴侣", r"伴侣|爱人|\bpartner\b"),
)
MENTIONS = re.compile("|".join(f"(?P<r{i}>{expr})" for i, (_, expr) in enumerate(ROLES)), re.I)

# A chapter alone is not a reason to compare two stories. Only suggest comparisons
# if there is a specific shared subject. Options are invitations, never assertions.
SCENES = (
    ("纸船", "纸船", r"纸船|\bpaper boats?\b",
     "想到纸船，你脑子里先出现什么？", ("折船的手", "下水那一刻", "一起玩的人")),
    ("出行", "交通方式", r"火车|飞机|高铁|航班|机场|候机|列车|自驾|坐车|公交|地铁|通勤|\b(?:train|flight|plane|commute)\b",
     "再走同一段路，你会最先考虑什么？", ("路上花的时间", "一路舒不舒服", "要花多少钱")),
    ("工作", "职业选择", r"辞职|转行|离职|换工作|入职|跳槽|第一份工作|录用|\b(?:new job|first job|quit)\b",
     "如果再选一次工作，你最想先弄清什么？", ("每天具体做什么", "和谁一起做", "能否兼顾生活")),
    ("工作", "创业", r"创业|开店|做生意|开公司|开工作室|\b(?:startup|my own business)\b",
     "说起创业，你最想再讲一讲哪件事？", ("当时为什么开始", "一起做事的人", "最难的一次取舍")),
    ("工作", "工作和生活", r"加班|下班|上班时间|工作和生活|工作与生活|\bovertime\b",
     "说到工作时间，你最想自己决定什么？", ("哪天能休息", "几点下班", "时间用在哪儿")),
    ("生活", "搬家", r"搬家|搬来|搬到|移居|离开家乡|租房|\bmoved (?:in|to|out)\b",
     "说起住过的地方，你最先想起什么？", ("房间里的摆设", "附近常走的路", "曾经的邻居")),
    ("学习", "求学", r"上学|入学|转学|毕业|大学|中学|小学|\b(?:school|college|university)\b",
     "讲到上学的日子，你愿意多留哪一段？", ("一位老师的话", "一件同学间的小事", "放学回家的路")),
    ("旧物", "照片", r"照片|相片|相册|合照|合影|\bphotos?\b",
     "如果能在这张照片背后补一行字，你会写什么？", ("照片里的人", "拍照前后的小事", "那时候的心情")),
    ("旧物", "录音", r"磁带|录音机|录音|\b(?:cassette|recording)\b",
     "如果再听一遍，你最想留意什么？", ("一个人的声音", "当时说过的话", "周围的动静")),
    ("生活", "运动", r"跑步|骑车|打球|高尔夫|运动|游泳|锻炼|\b(?:golf|running|exercise)\b",
     "运动时，什么最能让你坚持下去？", ("感觉身体有变化", "有人一起去", "享受独处的时间")),
    ("生活", "做饭", r"做饭|做菜|下厨|煮饭|烤面包|\bcooking\b",
     "你最想把厨房里的什么记下来？", ("一道菜的做法", "教我做饭的人", "家里熟悉的味道")),
    ("生活", "喝咖啡", r"咖啡|\bcoffee\b",
     "说到咖啡，你最想聊的是什么？", ("它的味道", "喝过咖啡的地方", "一起聊天的人")),
    ("选择", "收入", r"稳定收入|薪水|工资|赚钱|高薪|收入稳定|收入更高|收入相同|\b(?:salary|income)\b",
     "如果收入相同，你更希望这份工作给你什么？", ("稳定的生活", "自由支配的时间", "尝试新东西的机会")),
    ("选择", "个人边界", r"不接受|不能接受|不愿意|底线|界限|\bboundaries\b",
     "遇到类似情况，你更愿意怎样表明自己的想法？", ("直接说明", "先听对方的理由", "留点时间再答复")),
)
SCENES = [(t, s, re.compile(p, re.I), q, opts) for t, s, p, q, opts in SCENES]
CHOICE = re.compile(r"我(?:当时|会|还是|更|最后|最终|宁可|平时|通常|一般)?(?:想|希望|看重|选择|选了|宁愿|决定|拒绝|愿意|放弃|喜欢|坚持|更在意)|"
                    r"\bI (?:prefer|chose|decided|would rather)\b", re.I)

# No inferred cause from neighboring sentences. Keep the complete utterance
# verbatim so that exceptions, qualifications and negation survive.
CAUSE = re.compile(r"因为|为了|原因是|理由是|我最在意|我更看重|\bbecause\b|\bmy reason\b", re.I)
OWNER = re.compile(r"我(?!爸|妈|哥|姐|弟|妹|家|的(?:朋友|家人|父亲|母亲))|\b(?:I|my reason)\b", re.I)
INDIRECT = re.compile(r"[“”「」\"？?]|说|转述|假如|假设|如果|告诉我|\b(?:said|asked|if)\b", re.I)
DATE = re.compile(r"(?<![\dA-Za-z_/-])((?:1[5-9]|20)\d{2})(?:\s*年(?:\s*(\d{1,2})月(?:\s*(\d{1,2})[日号])?)?"
                  r"|[-/](\d{1,2})(?:[-/](\d{1,2}))?(?![\d/_-]))(?![年月日号])")
IN_YEAR = re.compile(r"^(?:in|back in) ((?:1[5-9]|20)\d{2})\b", re.I)
STAGE = re.compile(r"^(?:我|在我|那年我)?(小时候|儿时|童年|上学时|读小学时|上高中时|以前|过去|现在|(?:[1-9]\d?|[一二三四五六七八九十两]{1,3})岁)")


def _as_day(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def _event(when, text):
    """Only use an explicit event period. Never substitute a message/import date."""
    if when:
        return when if re.fullmatch(r"[1-9]\d{3}(?:-(?:0[1-9]|1[0-2]))?", when) or _as_day(when) else ""
    intro = text[:128].strip()
    m = DATE.search(intro) or IN_YEAR.match(intro)
    if not m:
        stage = STAGE.match(intro)
        return stage[1] if stage else ""
    if m.start() > 14 or re.search(r"假如|如果|假设|计划|希望|要是|打算|预计|\bif\b", intro[:m.start()], re.I):
        return ""
    if DATE.search(text, m.end()) or re.search(r"\b(?:in|to|through) (?:1[5-9]|20)\d{2}\b", text[m.end():], re.I):
        return ""
    if m.re is IN_YEAR:
        return m[1]
    y, a, b, c, d = m.groups()
    month, day = a or c, b or d
    if not month:
        return y
    stamp = f"{y}-{int(month):02}"
    if not day:
        return stamp if _as_day(stamp + "-01") else ""
    stamp += f"-{int(day):02}"
    return stamp if _as_day(stamp) else ""


def _reason(text):
    for line in re.findall(r"[^。！？!?\n.]+[。！？!?.]?", text):
        line = line.strip()
        cause = CAUSE.search(line)
        if not cause or len(line) > 220 or INDIRECT.search(line):
            continue
        if OWNER.search(line[:cause.end()]) or (
                not cause.start() and re.search(r"[，,]\s*(?:所以)?(?:我|I\b)", line, re.I)):
            return line
    return ""


def _roles(text):
    labels = []
    for match in MENTIONS.finditer(text):
        before = text[max(0, match.start()-12):match.start()].rstrip()
        if re.search(r"(?<!我)的$|(?:他|她|朋友|同学|邻居|别人)$|\b(?:her|his|their)$", before, re.I):
            continue
        labels.append(ROLES[match.lastindex - 1][0])
    return list(dict.fromkeys(labels))


def _prompt(subject, people, chapter, choice, why):
    if subject:
        return subject[3], list(subject[4])
    if people:
        return f"说到{people[0]}，你最想补上哪一个细节？", ["一句常说的话", "一起做过的事", "一个忘不掉的动作"]
    if choice or chapter == "choices":
        if why:
            return "如果再有同样的机会，你还会这样选吗？", ["仍然会", "想换一种做法", "得看当时的情况"]
        return "那次做选择时，你最看重什么？", ["我自己的感受", "身边人的需要", "长远的影响"]
    if chapter == "roots":
        return "回到小时候的那个场景，你最想再看看什么？", ["当时在场的人", "一件熟悉的东西", "那时候的自己"]
    if chapter == "work":
        return "这段工作经历里，你最想留下哪一件事？", ["一次尝试", "一次教训", "一个帮过我的人"]
    if chapter == "future":
        return "以后再翻到这一页，你最想知道什么？", ["后来有没有开始", "谁和我一起做", "我现在还想不想做"]
    return "如果给这段回忆再补一句，你想从哪里说起？", ["那天在哪里", "和谁在一起", "当时怎么想"]


def _comparisons(groups):
    """One non-duplicate pair per subject, without assuming a change of mind."""
    result, used = [], set()
    for tag, rows in groups.items():
        if len(rows) < 2:
            continue
        dated = [row for row in rows if row["year"]]
        if len(dated) >= 2:
            rows = sorted(dated, key=lambda row: row["dateLabel"])
        left, right = rows[0], rows[-1]
        edge = frozenset([left["id"], right["id"]])
        if len(edge) != 2 or edge in used:
            continue
        used.add(edge)
        question = ("这两次的考虑有什么不同？" if left["why"] or right["why"]
                    else "把这两段话放在一起，有什么一直没变，又有什么不一样？")
        result.append(dict(left=left["id"], right=right["id"], topic=tag, question=question))
    return result


def enrich(items, today=None):
    """Return derived fields, source IDs and separate event / arrival views."""
    day = date.today() if today is None else _as_day(today)
    if day is None:
        raise ValueError("请使用有效日期。")
    result, weekly, on_this_day = [], [], []
    years, groups = defaultdict(list), defaultdict(list)
    seen = set()
    for item in items:
        key = item["id"]
        original = item["text"].strip()
        text = (item.get("draft") or original).strip()
        # Never extract a date, person or reason out of the wording of a question.
        # Bound automatic tagging of long notes; leave both text fields untouched.
        quiz = item.get("quiz") or "这道情境题，我的选择是" in original
        clues = "" if quiz or item.get("related") else original[:8192]
        label = _event(item.get("when"), clues)
        year = label[:4] if re.match(r"^\d{4}", label) else ""
        chapter = memoir.chapter_for(text, item.get("kind", "note"))
        people = list(dict.fromkeys(item.get("people") or _roles(clues)))
        why = item.get("reason") or _reason(clues)
        choice = bool(CHOICE.search(clues))
        subject = next((s for s in SCENES if s[2].search(clues)), None)
        topic = subject[0] if subject else ("家人和朋友" if people else TOPIC[chapter])
        if choice and not subject and not people and chapter == "pages":
            topic = "选择"
        prompt, options = _prompt(subject, people, chapter, choice, why)
        row = dict(item, year=year, dateLabel=label, persons=people, topic=topic, why=why,
                   chapter=CHAPTER_NAMES[chapter], prompt=prompt, options=options)
        result.append(row)
        if item.get("hidden") or quiz:
            continue
        added = _as_day(item.get("added"))
        if added and day - timedelta(days=6) <= added <= day:
            weekly.append((added, key))
        if year:
            years[year].append((label, key))
        event = _as_day(label)
        if event and event < day and (event.month, event.day) == (day.month, day.day):
            on_this_day.append((event, key))
        if item.get("related") or not memoir.eligible(original, item.get("kind", "note")):
            continue
        identity = " ".join(original.casefold().split()).rstrip("。.")
        if identity in seen:
            continue
        seen.add(identity)
        if subject:
            groups[subject[1]].append(row)
        for person in people:
            groups[person].append(row)
    return dict(items=result, pairs=_comparisons(groups),
                week=[key for _, key in sorted(weekly, reverse=True)],
                anniversary=[key for _, key in sorted(on_this_day, reverse=True)],
                years={y: [key for _, key in sorted(years[y])] for y in sorted(years, reverse=True)})
