"""A self-contained reading edition. Text is always escaped, markup is fixed."""
from html import escape
from hashlib import sha256
from book_languages import CHAPTERS, LABELS, TOPICS, count, html_open, locale

BRAND = '<span class="brand"><b>Tecillas</b> <i>mylifebook</i></span>'
NUMBERS = "一二三四五六七八九"
# Individual woodcut vignettes are drawn inline. They require no font, external
# file, network connection, script, tracking pixel or remote document viewer.
MOTIFS = {
    "roots": """<path d="M112 157v-42h59v42zm65-5v-22h38v22z" fill="#fbefd0"/>
        <path d="m96 118 48-29 44 29zm73 14 26-19 31 19zM123 144v-18h11v18zm25 13v-30h13v30zm40-10v-10h16v10z"/>
        <path d="M161 103V84h7v24M89 161l-1-44M75 127q-6-28 14-60 23 38 11 60-11 14-25 0Z"/>""",
    "journey": """<path d="M34 158h408v6H34zM65 163h6v22h-6zm78 0h6v22h-6zm78 0h6v22h-6zm78 0h6v22h-6zm78 0h6v22h-6z"/>
        <path d="M101 155v-21h160q23 2 43 21Z"/><path d="M106 146h154" stroke="#fff3cf" stroke-width="8" stroke-dasharray="11 5"/>
        <path d="M163 134v21m55-21v21" stroke="#ffecca" stroke-width="2"/><circle cx="276" cy="146" r="4" fill="#efb772"/>""",
    "work": """<path d="M133 164h205v6H133zm26-3v-46l63-34v40l61-34v44l40-18v48z"/>
        <path d="M170 142h108" stroke="#efd49f" stroke-width="14" stroke-dasharray="13 8"/>
        <path d="M293 144V63h14l4 81Z"/><path d="M286 64h28v-7h-28z"/>
        <path d="M302 50q4-18 29-19t40-14" fill="none" stroke="#9caf9e" stroke-width="3"/>""",
    "people": """<path d="M169 162v-45l55-48 57 48v45z"/>
        <path d="m156 127 68-60 73 60M260 97V78" fill="none" stroke="currentColor" stroke-width="7"/>
        <path d="M184 137h22v-23h-22zm53 0h24v-23h-24z" fill="#ffd68d"/>
        <path d="M195 114v23m-11-12h22m43-11v23m-12-12h24" stroke="currentColor" stroke-width="2"/>
        <path d="M216 162v-23h11v23" fill="#f4ca8c"/>""",
    "days": """<path d="M158 108h115a57 57 0 0 1-115 0M145 166h141q-3 7-28 7h-87q-19 0-26-7Z"/>
        <path d="M267 116q48-10 23 19-8 10-32 11" stroke="currentColor" stroke-width="6" fill="none"/>
        <path d="M195 92c-32-28 26-30 6-56m26 57c-18-21 22-30 11-49" stroke="currentColor" stroke-width="3" fill="none"/>""",
    "choices": """<path d="M223 172l8-67-16-48h5l15 36 10-54h4l-6 57 26-23-27 36-2 63z"/>
        <path d="M231 104C185 118 130 91 163 59Q145 32 195 37Q210-5 253 25C290 8 324 37 304 55 353 73 298 109 265 95Q235 118 231 104Z"/>
        <path d="m234 124 3-48 18-30m-19 40-27-27m27 50 35-40" stroke="#b3c5ab" stroke-width="2" fill="none"/>""",
    "future": """<path d="M185 162l65-26 70 23 10 12H178Z"/><path d="M239 145l7-68h18l7 68Z"/>
        <path d="M244 94h23l2 15h-26Z" fill="#fff1c9"/>
        <path d="M237 78h36v-5h-36zm7-7V56h22v15zm-5-17 16-12 16 12z"/><path fill="#f7b257" d="M248 58h14v11h-14z"/>
        <path fill="#fff8dd" d="m244 60-99-20v41l99-14z" opacity=".7"/>""",
    "pages": """<path d="M155 98h150v70H155z"/><path d="m156 100 75 48 72-48M155 168l56-38m94 38-56-38" fill="none" stroke="#eedfbc" stroke-width="3"/>""",
}
PALETTES = {
    "roots": ("#214e48", "#83a491", "#e7a05d"), "journey": ("#2a5063", "#84a6ab", "#cc7650"),
    "work": ("#654432", "#c3a47b", "#db883b"), "people": ("#703f3b", "#c6967e", "#e39c56"),
    "days": ("#3f624d", "#aeb99a", "#e8a956"), "choices": ("#364954", "#8fabb3", "#c58855"),
    "future": ("#1e5552", "#7c9f9a", "#d77a4e"), "pages": ("#69544b", "#ad9f92", "#d3874e"),
}


def scene(key):
    ink, soft, sun = PALETTES[key]
    x = 109 if key in ("journey","future") else 332
    return f"""<div class="picture"><svg aria-hidden="true" viewBox="0 0 460 219" class="scene" style="color:{ink}">
    <circle cx="{x}" cy="78" r="45" fill="{sun}"/>
    <path fill="{soft}" opacity=".46" d="M15 163q93-78 159-37T292 111q64-45 157 47v14H15Z"/>
    <path fill="{soft}" d="M5 172q77-58 154-29t139-3q100-34 157 31Z"/>
    <g fill="currentColor">{MOTIFS[key]}</g>
    <path fill="currentColor" d="M0 171q71-23 145-13t165 3q101-12 150 11z"/>
    <path fill="none" stroke="currentColor" stroke-width="1.35" d="M20 176h409M87 183h110m26 0h144m-247 8h139m44-1h20m-141 9h118m-71 9h45"/>
    <path fill="none" stroke="currentColor" stroke-width="2" d="M47 53q7 0 12 7 1-8 11-11m9-12q6-1 10 5 1-7 10-8"/>
    </svg></div>"""


def postcard():
    """Decorative illustration only. No inferred place, date or personal route."""
    return """<div class="snapshot" aria-hidden="true"><svg viewBox="0 0 480 278">
    <rect width="480" height="278" fill="#ebdab1"/>
    <circle cx="236" cy="104" r="59" fill="#c7653d"/>
    <path d="M0 132Q76 66 162 117L231 146 329 107T480 75V196H0Z" fill="#b3b18f"/>
    <path d="M0 124L90 105 244 165 426 108 480 119V196H0Z" fill="#87917b"/>
    <path d="M0 172H480V278H0Z" fill="#96a58d"/>
    <g stroke="#e6dbae" fill="none" stroke-width="2">
    <path d="M0 202h91m60-3h65m-39 7h99m75-10h121m-68 7h59M30 217h96m-71 6h94m36 9h124m-66 9h91m-196 7h77m-44 7h115m-52 8h38M339 213h82m-36 12h60M68 238h32m199-23h25M158 270h94m-68-86h43m45 5h21"/>
    </g><path d="M0 278V211Q64 212 125 278ZM480 278V213L308 278Z" fill="#55614f"/>
    <g stroke="#49382b" stroke-width="3" fill="none">
    <path d="M-8 92Q217 -33 493 86M-5 118Q221 -9 490 105"/>
    <path d="M-8 105Q213 -20 493 97" stroke-width="25" stroke-dasharray="4 16"/>
    <path fill="#76634e" d="M-5 110Q223 -22 485 101V175H440C432 126 363 115 344 176H333C318 54 188 39 162 183H152C137 119 47 122 31 177H-5Z"/>
    <path d="M156 180C182 36 321 48 339 175M0 119Q222 -10 480 110"/>
    </g>
    <g fill="#3e3025"><path d="M190 211H296L279 222H206Z"/>
    <path d="M205 211L215 194H261L272 211Z" fill="#d3ae78" stroke="#3e3025" stroke-width="3"/>
    <path d="M219 203H263" stroke="#3e3025" stroke-dasharray="7 5" stroke-width="10"/>
    <path d="M236 193V181M282 190L312 227" stroke="#3e3025" stroke-width="3"/></g>
    <path stroke="#524b34" d="M0 23Q52 38 117 0" stroke-width="8" fill="none"/>
    <path d="M6 25Q9 73 20 111L11 27M19 27Q18 56 34 81L24 27M32 28Q37 76 61 90L37 25M60 23Q58 56 82 78L65 21M72 20Q70 66 91 101L76 17M93 13Q93 53 112 73L99 10M108 5Q106 54 132 81L113 0" fill="#697251"/>
    </svg><span class="stamp">LIFE<br>BOOK</span></div>"""


def route():
    return """<svg class="route" aria-hidden="true" viewBox="0 0 480 144">
    <g stroke="#ead7ac" fill="none" stroke-width="2">
    <path d="M0 32L95 19 165 32 247 10 371 26 480 10M0 71L120 38 160 63 266 41 370 54 480 20M0 115L80 84 162 96 214 76 324 86 480 61M0 139L83 117 192 130 284 99 367 117 482 88"/>
    <path d="M22 0L11 43 49 91 38 144M94 0L68 55 81 97 112 144M151 0L143 62 191 141M242 0L202 76 245 144M309 0L286 98 312 144M396 0L371 65 410 144M451 0L429 99 467 144"/>
    </g><path d="M-4 116C94 120 109 27 180 33S259 148 338 122 421 87 489 78" fill="none" stroke="#98a98e" stroke-width="13"/>
    <path d="M42 75C106 87 120 0 183 11S275 102 339 88Q368 84 410 49" fill="none" stroke="#b84e30" stroke-width="3" stroke-dasharray="7 8"/>
    <circle cx="42" cy="75" r="7" fill="#b84e30"/>
    <path d="M410 51C406 44 393 33 393 23A17 17 0 0 1 427 23C427 32 414 44 410 51Z" fill="#b84e30"/>
    <circle cx="410" cy="23" r="6" fill="#fff2d0"/>
    </svg>"""


def river():
    """The family anthology and private autobiography share this cover illustration."""
    return postcard() + route()


CSS = """
:root{color-scheme:light;--ink:#4b3729;--gold:#a04527;--paper:#fbefd0;--rule:#dcc79f;
--song:'Songti SC','STSong','Noto Serif CJK SC','Source Han Serif SC',SimSun,serif;
--sans:'PingFang SC','Microsoft YaHei',system-ui,sans-serif;--roman:'Iowan Old Style',Baskerville,Georgia,serif}
*{box-sizing:border-box}
body{margin:0;background:#cfaa78;color:var(--ink);font-family:var(--song);overflow-wrap:anywhere}
main{width:min(1080px,calc(100% - 88px));margin:42px auto 64px}
a{color:inherit;text-decoration:none}a:focus-visible{outline:2px solid #ba7245;outline-offset:4px}
h1,h2,h3,p,ol,li{margin:0;padding:0}ol{list-style:none}
.spread{position:relative;display:grid;grid-template-columns:1fr 1fr;margin:0 0 40px;border:13px solid #795232;
border-radius:25px;background:var(--paper);box-shadow:0 13px 24px #59311459,inset 0 -4px #d1b381}
.spread>*{min-width:0}
.spread:after{content:'';pointer-events:none;position:absolute;inset:0;
background:linear-gradient(90deg,transparent 46%,#6040192c 49.5%,#42240455 50%,#8b5b2422 50.5%,transparent 54%)}
.spread:before{content:'';position:absolute;top:14px;bottom:14px;left:50%;transform:translateX(-50%);
width:50px;pointer-events:none;z-index:2;background:
linear-gradient(transparent 40%,#543925 41%,#a67d54 44%,#c89f70 46%,#936d4c 51%,#533922 56%,transparent 57%) center / 88% 56px repeat-y,
radial-gradient(circle at 9% 49%,#412714 6%,transparent 10%) center / 100% 56px repeat-y,
radial-gradient(circle at 91% 49%,#412714 6%,transparent 10%) center / 100% 56px repeat-y;
filter:drop-shadow(0 2px 1px #51311977)}
.cover,.contents{min-height:650px}
.cover{display:flex;flex-direction:column;align-items:center;text-align:center;padding:41px 10% 23px}
.brand{font:21px var(--roman);letter-spacing:-.45px;white-space:nowrap}
.brand b{font-weight:650}.brand i{font-weight:600}
.cover .brand{align-self:flex-start;color:#6d4029}
.cover .tag{font:italic 15px var(--roman);letter-spacing:2px;align-self:flex-end;margin:-21px 0 42px;color:var(--gold)}
.cover h1{font-size:clamp(32px,3.8vw,48px);font-weight:600;line-height:1.36;letter-spacing:.1em;padding-left:.1em;
width:100%;text-wrap:balance}.cover h1.long{font-size:28px;letter-spacing:.03em}
.byline{font-size:18px;color:var(--gold);letter-spacing:3px;margin-top:10px;max-width:90%}
.snapshot,.picture{position:relative;background:#fffbef;box-shadow:0 3px 7px #4f331f38;
padding:3% 3% 7%;width:94%;transform:rotate(-4deg);margin:38px auto 0}
.snapshot:before,.picture:before{content:'';position:absolute;left:31%;top:-5%;width:35%;height:12%;background:#c9ac69a8;transform:rotate(-5deg)}
.snapshot svg,.route,.picture svg{width:100%;display:block}
.stamp{position:absolute;right:-6%;bottom:-8%;display:grid;place-items:center;width:24%;aspect-ratio:1;
border:4px double;border-radius:50%;color:#a34227;transform:rotate(14deg);font:bold 13px/1.15 var(--roman);
letter-spacing:.13em;background:#fbefd0d9}
.route{margin:auto 0 0;padding-top:30px}
.contents,.leaf{position:relative;padding:54px clamp(34px,4.4vw,65px) 40px;display:flex;flex-direction:column}
.contents:before{content:'';position:absolute;top:0;right:11%;width:22px;height:39px;
background:#ae482d;border-bottom:6px solid #dcad76}
.running,.folio{display:flex;align-items:center;justify-content:space-between;gap:12px;color:#795639;
font:12px var(--sans);letter-spacing:2px}
.running{border-bottom:1px solid var(--rule);padding:0 0 13px}
.running .brand{font-size:16px;letter-spacing:-.15px}
.contents h2{font-size:35px;letter-spacing:.2em;margin:24px 0 14px;font-weight:600}
.toc{display:grid;align-items:baseline;grid-template-columns:32px minmax(0,1fr) auto;
gap:6px;padding:12px 0;border-bottom:1px solid var(--rule);transition:color .2s}
.toc:hover,.folio a:hover,.next a:hover{color:#96391d}
.toc .num,.pageno{color:var(--gold);font:italic 17px var(--roman);letter-spacing:.5px}
.toc strong{font-size:20px;line-height:1.45;font-weight:600;letter-spacing:1px}
.toc small{font:12px/1.6 var(--sans);letter-spacing:1px;color:#725f48;text-align:right}
.contents li:last-child .toc{border:0}
.contents .folio{margin-top:auto;padding-top:34px;display:block}
.ticket{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:2px 7%;letter-spacing:.05em;
background:#e9ae88;color:#512d1e;border:1px solid #af6c44;outline:1px solid #af6c44;outline-offset:-6px;
box-shadow:0 3px 5px #50322228;transform:rotate(1.7deg);font:15px/1.6 var(--song)}
.ticket span{border-left:1px dashed #915534;padding:18px 0 18px 7%}
.folio a{padding:7px 0}.folio .ticket{padding:2px 7%}
.empty{margin:65px 0 25px;font-size:19px;line-height:2}
.empty-note{font:14px/2 var(--sans);color:#6b5440}
.chapter{scroll-margin-top:23px;min-height:530px}
.front{text-align:center}
.front-inner{position:sticky;top:0;min-height:530px;padding:72px 9% 52px;
display:flex;align-items:center;flex-direction:column;justify-content:center}
.chapter-no{color:var(--gold);font-size:15px;letter-spacing:5px;padding-left:5px}
.front h2{font-size:clamp(30px,3.1vw,40px);font-weight:600;line-height:1.5;letter-spacing:.09em;margin-top:14px}
.picture{margin:37px auto 18px;transform:rotate(-2.25deg)}
.subjects{margin:23px 0 6px;font:14px/2.2 var(--song);letter-spacing:1px;
color:#67553b;text-wrap:balance}
.subjects a{white-space:nowrap;padding:6px 0;border-bottom:1px solid #cebea0}
.subjects a:hover{color:#a14325;border-color:currentColor}
.body section{scroll-margin-top:48px}.body section:target h3{color:#984320}
.body section:target h3:before{content:'◆';font:11px var(--song);margin-right:9px;vertical-align:middle}
.leaf{border-radius:0 12px 12px 0;background:#fff6df;line-break:strict}
.body{padding:5px 0 27px}
h3{color:var(--gold);font:600 20px/1.5 var(--song);letter-spacing:.08em;margin:25px 0 10px;break-after:avoid}
.prose{font:18px/2.1 var(--song);color:#402e22;text-align:justify;white-space:pre-wrap;unicode-bidi:plaintext;
background:repeating-linear-gradient(transparent 0 calc(2.1em - 1px),#b0935638 calc(2.1em - 1px) 2.1em);
hanging-punctuation:allow-end;orphans:2;widows:2}
.prose+.prose{text-indent:2em}
.leaf .folio{border-top:1px solid var(--rule);padding-top:11px;margin-top:auto}
.tail{letter-spacing:2px;color:var(--gold)}
/* Let translated headings wrap independently of the chapter number and page fold. */
html:not(:lang(zh)) .cover .tag{align-self:center;margin:14px 0 20px;letter-spacing:.04em}
html:not(:lang(zh)) .toc{grid-template-columns:30px minmax(0,1fr);gap:1px 8px;padding-block:8px}
html:not(:lang(zh)) .toc small{grid-column:2;text-align:start;white-space:normal;letter-spacing:0}
html:not(:lang(zh)) .toc strong,html:not(:lang(zh)) h2,html:not(:lang(zh)) h3{letter-spacing:.015em}
html:not(:lang(zh)) .subjects a{white-space:normal}
html:not(:lang(zh)) .prose{text-align:start}
html:not(:lang(zh)) .running,html:not(:lang(zh)) .folio{letter-spacing:.025em}
html:not(:lang(zh)):not(:lang(ja)):not(:lang(ko)){--song:var(--roman);--sans:system-ui,sans-serif}
h1,.byline{unicode-bidi:plaintext}
html[dir=rtl] .brand{direction:ltr;unicode-bidi:isolate}
html[dir=rtl] .contents:before{right:auto;left:11%}
html[dir=rtl] .ticket span{border:0;border-inline-start:1px dashed #915534;padding:18px 7% 18px 0}
html[dir=rtl] .leaf{border-radius:12px 0 0 12px}
html:is(:lang(ar),:lang(hi),:lang(th)) :is(.cover h1,.byline,.front h2,.running,.chapter-no,h3,.folio,.ticket,.ticket span,.subjects,.toc strong,.tag){letter-spacing:normal}
@media screen and (max-width:980px){main{width:calc(100% - 40px);margin:20px auto}.toc small{display:none}
.contents,.leaf{padding:47px 33px 35px}.cover,.contents{min-height:550px}.toc strong{font-size:18px}
.front-inner{min-height:460px}.prose{font-size:17px}.spread:before{width:35px}.stamp{font-size:11px}}
@media screen and (max-width:740px){main{width:min(100%,600px);margin:0 auto}
.spread{display:block;box-shadow:none;border-width:7px;border-radius:12px;margin:0 0 14px}.spread:after,.spread:before{display:none}
.cover{min-height:0;padding:33px 8% 0}.cover .tag{margin-bottom:37px}.cover h1{font-size:clamp(32px,8.6vw,46px)}
.cover h1.long{font-size:26px}.byline{margin-top:16px;font-size:15px}.route{max-width:405px}
.contents{min-height:0;padding:42px 7%}.toc small{display:block;font-size:11px;letter-spacing:0}.contents h2{font-size:28px}
.contents:before{height:27px}.toc{grid-template-columns:26px minmax(0,1fr) auto}.toc strong{font-size:18px;letter-spacing:0}
.chapter,.front-inner{min-height:0}.front-inner{padding:48px 6% 24px;position:static}.picture{max-width:340px;margin-top:30px}
.front h2{font-size:31px;margin-top:9px}.leaf{padding:24px 7% 20px;border-radius:0}.leaf .running{display:none}
h3{margin:18px 0 11px}.running,.folio{letter-spacing:1px}.stamp{font-size:clamp(10px,3vw,14px)}}
@media screen and (max-width:390px){.toc{grid-template-columns:24px minmax(0,1fr)}.toc small{grid-column:2;text-align:left}
.ticket{font-size:14px}.cover .brand{font-size:17px}.cover .tag{margin-top:-19px}}
@media print{@page{size:A5;margin:15mm 15mm 16mm}body,main{width:100%;margin:0;background:white}
*{print-color-adjust:exact;-webkit-print-color-adjust:exact}
.spread{display:block;box-shadow:none;margin:0;background:white;border:0}
.spread:after,.spread:before,.leaf .running,.folio,.subjects,.contents:before,.body section:target h3:before{display:none}
.cover,.contents{min-height:0;break-after:page}.cover{padding:24px 10% 0}
.cover .tag{margin-bottom:28px}.cover h1{font-size:34px}.cover h1.long{font-size:24px}
.snapshot{width:85%;margin-top:28px}.stamp{font-size:10px}.route{width:85%;padding-top:22px}
.contents,.leaf{padding:0;background:white}.chapter{min-height:0;break-before:page}
.front,.front-inner{break-inside:avoid;background:white}.front-inner{position:static;min-height:0;padding:10px 0 0}
.front h2{margin-top:6px;font-size:27px}.picture{width:50%;margin:15px auto}
.prose{font-size:12pt;line-height:1.8;background:none}
.toc{padding:10px 0}h3{font-size:14pt}.body{padding:0}}
"""


# Use the original keys for section bookmarks created in 0.7.0.
BOOKMARK_KEYS = {
    "上学的时候": "读书的日子",
    "小时候吃的东西": "记忆里的味道",
    "老家": "故乡",
    "小时候的事": "小时候",
    "坐飞机": "飞行途中",
    "住过的地方": "落脚的地方",
    "坐船": "渡口",
    "行李": "行囊",
    "修东西": "修理台前",
    "自己做生意": "从头做起",
    "采访和录音": "话筒前后",
    "同事和搭档": "一起做事的人",
    "离开一份工作": "转身的时候",
    "我和爸爸": "我和父亲",
    "我和妈妈": "我和母亲",
    "我和爱人": "两个人的生活",
    "我和朋友": "朋友之间",
    "早上": "清晨",
    "走路和跑步": "脚下的路",
    "拍照": "镜头里",
    "看书和写字": "读与写",
    "晚上": "入夜以后",
    "怎么处理旧东西": "旧物的去留",
    "答应过的事": "约定",
    "我做的决定": "取舍之间",
    "怎么和人相处": "相处的分寸",
    "上学的事": "求学时光",
    "写信和收信": "信里信外",
    "我还记得的事": "我记得",
    "再见面的时候": "再聚的时候",
    "我想留下什么": "我想留下的",
    "我的愿望": "我的心愿",
}


def fragment(chapter, section):
    # Stable even if the user adds or removes an earlier section.
    key = BOOKMARK_KEYS.get(section.title, section.title)
    code = sha256(key.encode("utf-8")).hexdigest()[:10]
    return f"{chapter.key}-{code}"


def render(chapters, title=None, author="", lang="en"):
    """One document, no external links or scripts. Only titles and approved prose."""
    lang = locale(lang)
    ui = LABELS[lang]
    if title is None:
        title = ui.life
    next_arrow = "←" if lang == "ar" else "→"

    def chapter_name(ch):
        return escape(CHAPTERS[lang].get(ch.key, ch.title))

    def topic_name(section):
        return TOPICS[lang].get(section.title, section.title)

    label = escape(title)
    byline = f'<p class="byline">{escape(author)}</p>' if author else ""
    size = ' class="long"' if len(title) > 7 else ""
    output = [html_open(lang), """
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>""" + label + " · Tecillas mylifebook</title><style>", CSS, "</style></head><body><main>",
              '<div class="spread opening" id="cover"><header class="cover">',
              BRAND, f'<p class="tag">{ui.memoir}</p>', f'<h1{size}>{label}</h1>', byline, river(),
              f'</header><nav id="contents" class="contents" aria-label="{ui.contents}">',
              f'<div class="running">{BRAND}<span>{ui.memoir}</span></div><h2>{ui.contents}</h2>']
    if not chapters:
        output.extend([f'<p class="empty">{ui.empty}</p>', f'<p class="empty-note">{ui.hint}</p>'])
    else:
        output.append("<ol>")
        for i, chapter in enumerate(chapters, 1):
            sub = " · ".join(topic_name(section) for section in chapter.sections[:2])
            output.append(f'<li><a class="toc" href="#{chapter.key}"><span class="num">{i:02}</span>'
                          f'<strong>{chapter_name(chapter)}</strong><small>{escape(sub)}</small></a></li>')
        output.append('</ol>')
        topic_count = sum(len(chapter.sections) for chapter in chapters)
        output.append(f'<div class="folio"><a class="ticket" href="#{chapters[0].key}">'
                      f'{count(lang, "chapters", len(chapters))} · {count(lang, "topics", topic_count)}<span>{ui.start}　{next_arrow}</span></a></div>')
    output.append("</nav></div>")
    for i, chapter in enumerate(chapters, 1):
        number = ui.chapter_no.format(NUMBERS[i-1] if lang.startswith("zh") else i)
        subjects = ""
        if len(chapter.sections) > 1:
            links = [f'<a href="#{fragment(chapter, section)}">{escape(topic_name(section))}</a>'
                     for section in chapter.sections]
            subjects = f'<nav class="subjects" aria-label="{ui.topics}">' + "　·　".join(links) + "</nav>"
        output.append(f'<article class="spread chapter" id="{chapter.key}">'
                      f'<header class="front"><div class="front-inner"><p class="chapter-no">{number}</p>'
                      f'<h2>{chapter_name(chapter)}</h2>{scene(chapter.key)}{subjects}</div></header>'
                      f'<div class="leaf"><div class="running">{BRAND}<span class="pageno">{i:02}</span></div>'
                      '<div class="body">')
        for section in chapter.sections:
            output.append(f'<section id="{fragment(chapter, section)}"><h3>{escape(topic_name(section))}</h3>')
            for paragraph in section.paragraphs:
                output.append(f'<p class="prose">{escape(paragraph, quote=False)}</p>')
            output.append("</section>")
        more = (f'<a href="#{chapters[i].key}">{ui.next_chapter}　{next_arrow}</a>' if i < len(chapters)
                else f'<a class="tail" href="#cover">{ui.cover}　↑</a>')
        output.append(f'</div><footer class="folio"><a href="#contents">{ui.contents}</a>{more}</footer></div></article>')
    output.append("</main></body></html>")
    return "\n".join(output)
