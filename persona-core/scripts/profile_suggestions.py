"""Private, opt-in profile hints. No database writes, model calls or free-text labels."""

import re
import unicodedata

from daily_hook import INDIRECT, PRIVATE
from family_book import CHECKS

# Only return labels supplied by this vocabulary. A name, employer, contact or
# arbitrary part of the user's sentence should never become a suggested field.
_TOOLS = (
    "Python|JavaScript|TypeScript|Java|C++|C#|SQL|HTML|CSS|React|Vue|Node.js|Swift|"
    "Kotlin|Rust|Go|MATLAB|R语言|Django|Flask|Git|Linux|Docker|Kubernetes|AWS|"
    "PostgreSQL|MySQL|Pandas|NumPy|PyTorch|TensorFlow|Excel|PowerPoint|Word|"
    "Power BI|Tableau|Figma|Photoshop|Illustrator|InDesign|Premiere Pro|After Effects|"
    "Blender|AutoCAD|SolidWorks|Altium Designer|KiCad|Arduino|ROS 2|LaTeX"
)
_SKILLS = (
    "数据分析|数据可视化|财务分析|用户研究|市场调研|项目管理|产品管理|产品设计|"
    "视觉设计|平面设计|交互设计|用户体验设计|界面设计|前端开发|后端开发|软件开发|"
    "嵌入式开发|硬件设计|电路设计|PCB设计|机械设计|硬件调试|电气集成|系统集成|"
    "自动化测试|软件测试|质量管理|供应链管理|供应商管理|客户服务|团队管理|跨部门沟通|"
    "活动策划|内容运营|社交媒体运营|市场营销|文案策划|文案写作|视频剪辑|剪辑|插画|"
    "摄影|绘画|写作|公开演讲|主持|教学|英语|法语|韩语|日语|西班牙语|德语|"
    "Data analysis|Data visualization|Project management|Product management|Product design|"
    "Graphic design|UX design|User research|PCB design|Web development|Software development|"
    "Technical writing|Public speaking|Video editing|Photography|English|French|Japanese|Spanish"
)
_INTERESTS = (
    "徒步|爬山|登山|攀岩|露营|骑行|骑车|跑步|慢跑|游泳|潜水|冲浪|滑雪|滑板|滑冰|"
    "健身|瑜伽|跳舞|舞蹈|高尔夫|网球|羽毛球|乒乓球|足球|篮球|排球|棒球|台球|"
    "旅行|旅游|自驾游|钓鱼|散步|园艺|种花|养猫|养狗|摄影|拍照|拍视频|阅读|看书|"
    "写作|画画|绘画|书法|手工|木工|陶艺|烹饪|做饭|做菜|烘焙|咖啡|美食|探店|"
    "电影|看电影|音乐|听音乐|听歌|唱歌|吉他|钢琴|小提琴|下棋|围棋|桌游|游戏|编程|"
    "Hiking|Climbing|Camping|Cycling|Running|Swimming|Diving|Surfing|Skiing|Yoga|"
    "Dancing|Golf|Tennis|Basketball|Soccer|Traveling|Travelling|Fishing|Gardening|"
    "Photography|Reading|Writing|Drawing|Painting|Cooking|Baking|Coffee|Movies|Music|"
    "Singing|Guitar|Piano|Chess|Board games|Gaming|Coding"
)

# Prefer skipping a mixed, private, indirect or uncertain record to turning a
# fragment of it into an assertion. In particular avoid offers phrased as goals.
_EXCLUDE = re.compile(
    r"[?？]|-n\s*$|不|没|未曾|并非|从来无|讨厌|放弃|停止|以前|曾经喜欢|并未|"
    r"想要|想学|我想|希望|打算|计划|准备|将来|明年|下次|以后|未来|愿望|梦想|要是|万一|假装|"
    r"可能|也许|学习中|正在学|想尝试|试试看|说(?!英语|法语|韩语|日语|西班牙语|德语)|"
    r"告诉|的话|讲过|问我|提到|写道|表示|问:|你觉得|是否|请问|帮我|请你|怎么|如何|吗|么呢|"
    r"笔记模板|故事模板|简历模板|求职信|介绍模板|匿名|我叫|姓名|私人|私密|保密|机密|联系|微信|邮箱|电话|护照|病历|手术|抑郁|精神疾病|"
    r"信仰|宗教|政党|性取向|银行卡|工资|薪资|年薪|借贷|负债|出生日期|涉密|"
    r"\b(?:do not|not|no|never|no longer|used to|can't|cannot|couldn't|would|might|"
    r"hope|wish|want|plan|planning|aspire|intend|will|dream|maybe|learning|"
    r"pretend|suppose|imagine|say|says|said|told|asked|reported|please|"
    r"private|confidential|phone|passport|address|salary|income|debt|medical|health|"
    r"medication|depression|patient|politics|religion)\b|n't\b|\bI'(?:d|ll)\b",
    re.IGNORECASE | re.MULTILINE,
)

# The label must immediately follow an owner-specific expression. Searching a
# whole paragraph for tool names would pick up coworkers' tools and job listings.
_SKILL_HEAD = re.compile(
    r"^(?:我(?:本人|自己)?(?:平时|通常|经常|常|主要|在公司|在团队里|在工作中|工作中|独立|一直|也|还|曾经|曾|已经)?"
    r"(?:最擅长|擅长|熟悉|熟练掌握|掌握了?|精通|负责过?|从事过?|做过|善于|熟练使用|"
    r"学会了|会使用|会用|使用[了过]?|用过?|会说|会|能用)|我的(?:技能|专长)(?:包括|是)|"
    r"(?:I(?:'m| am) (?:good at|proficient in|skilled in|experienced in|responsible for|fluent in)|"
    r"I (?:often |usually |regularly )?(?:use|used|know|speak|teach|taught|write|wrote|work with|"
    r"specialize in|manage|managed)|my skills include)\b)", re.I)
_PROJECT = re.compile(
    r"^(?:I (?:built|developed|designed|implemented|created|wrote|automated|maintained|deployed)"
    r" [^.,;!?\n]{1,75}? (?:in|using|with) |"
    r"我在[^,。!?;、\n]{1,16}?(?:项目中|项目里|工作中)(?:使用了?|用|负责))", re.I)
_INTEREST_HEAD = re.compile(
    r"^(?:我(?:本人|自己)?(?:一直|平时|通常|特别|很|更|也|还|最|非常|真的|一直很)?"
    r"(?:喜欢的运动是|喜欢的活动是|喜欢|热爱|爱好是|爱好|爱|热衷于|对(?=.+感兴趣))|"
    r"我的(?:兴趣爱好|兴趣|爱好|业余爱好|最大爱好)(?:是|包括)|"
    r"I (?:really )?(?:like|love|enjoy)\s+(?:to\s+)?|I'm interested in\s+|I am interested in\s+|"
    r"my (?:hobbies|interests) (?:are|include)\s+|my (?:favorite sport|hobby) is\s+)", re.I)
_SEP = re.compile(r"\s*(?:[,、]\s*(?:and\s+)?|以及|还有|和|及|与|\band\s+)\s*", re.I)
_SPLIT = re.compile(r"[。!;\n]|(?<!\d)\.(?=\s|$)|,(?=\s*(?:我|I\b))", re.I)


def _key(label):
    return re.sub(r"\s+", "", label).casefold()


def _catalog(words):
    values = words.split("|")
    parts = []
    for name in sorted(values, key=len, reverse=True):
        part = re.escape(name).replace(r"\ ", r"\s+")
        if name == "PCB设计":
            part = r"PCB\s*设计"
        parts.append(part)
    return re.compile("(?:" + "|".join(parts) + r")(?![a-z0-9_+#])", re.I | re.ASCII), {
        _key(n): n for n in values
    }


_SKILL = _catalog(_TOOLS + "|" + _SKILLS)
_INTEREST = _catalog(_INTERESTS)
_ACTIVITY = re.compile(r"^(?:打(?=高尔夫|网球|羽毛球|乒乓球|篮球|排球|棒球|台球)|踢(?=足球)|"
                       r"弹(?=钢琴|吉他)|playing\s+|going\s+)", re.I)
_TAIL = re.compile(r"^\s*(?:$|[,、。!;.]|感兴趣|球$|因为|已经|很多年|"
                   r"有?\d{1,2}年|at work\b|for \d+ years?\b|on weekends?\b|in my free time\b)", re.I)
_WORK = re.compile(r"^\s*(?:写|开发|制作|创建|建立|构建|做|搭建|管理|完成|实现|处理|分析|"
                   r"设计|调试|维护|编写|自动化|脚本|项目|编程|程序|来|了|"
                   r"(?:to|for|in|at|on|scripts?|applications?|projects?|development)\b)", re.I)


def _labels(sentence):
    head = _INTEREST_HEAD.match(sentence)
    if head:
        kind, (pattern, names) = "interest", _INTEREST
    else:
        head = _PROJECT.match(sentence) or _SKILL_HEAD.match(sentence)
        if not head:
            return
        kind, (pattern, names) = "skill", _SKILL
    tail = sentence[head.end():].lstrip(" :")
    for _ in range(20):
        if kind == "interest":
            tail = _ACTIVITY.sub("", tail, count=1)
        found = pattern.match(tail)
        if not found:
            return
        tail = tail[found.end():]
        sep = _SEP.match(tail)
        if not (sep or _TAIL.match(tail) or (kind == "skill" and _WORK.match(tail))):
            return
        label = names.get(_key(found.group()))
        if not label:
            return
        yield kind, label
        if not sep:
            return
        tail = tail[sep.end():]


def _candidates(text):
    if not isinstance(text, str) or not 0 < len(text) <= 1200:
        return {}
    text = unicodedata.normalize("NFKC", text).replace("’", "'").strip()
    # Do not run the full disclosure checks on every unrelated diary entry.
    labels = dict.fromkeys(label for s in _SPLIT.split(text) for label in _labels(s.strip()))
    if (not labels or _EXCLUDE.search(text) or INDIRECT.search(text) or PRIVATE.search(text)
            or any(rule.search(text) for _, rule in CHECKS)):
        return {}
    return labels


def suggest(items):
    """Return up to 20 hints per category from the newest active sources."""
    rows = (r for r in items if isinstance(r, dict) and type(r.get("id")) is int and r["id"] > 0)
    result, seen = [], set()
    counts = {"skill": 0, "interest": 0}
    for row in sorted(rows, key=lambda r: r["id"], reverse=True):
        if (row.get("status", "active") != "active" or row.get("hidden") or row.get("quiz")
                or row.get("related")):
            continue
        labels = _candidates(row.get("text"))
        if not labels:
            continue
        # Edits can remove a hint. A reading draft alone never creates evidence.
        approved = _candidates(row["draft"]) if row.get("draft") else labels
        for kind, name in labels:
            key = kind, name.casefold()
            if key in seen or (kind, name) not in approved or counts[kind] == 20:
                continue
            seen.add(key)
            counts[kind] += 1
            result.append({"kind": kind, "name": name, "source": row["id"]})
        if counts["skill"] == counts["interest"] == 20:
            break
    return result
