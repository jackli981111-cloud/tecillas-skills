"""A self-contained reading edition. Text is always escaped, markup is fixed."""
from html import escape
from hashlib import sha256
from memoir import DEFAULT_TITLE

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
    return f"""<svg aria-hidden="true" viewBox="0 0 460 219" class="scene" style="color:{ink}">
    <circle cx="{x}" cy="78" r="45" fill="{sun}"/>
    <path fill="{soft}" opacity=".46" d="M15 163q93-78 159-37T292 111q64-45 157 47v14H15Z"/>
    <path fill="{soft}" d="M5 172q77-58 154-29t139-3q100-34 157 31Z"/>
    <g fill="currentColor">{MOTIFS[key]}</g>
    <path fill="currentColor" d="M0 171q71-23 145-13t165 3q101-12 150 11z"/>
    <path fill="none" stroke="currentColor" stroke-width="1.35" d="M20 176h409M87 183h110m26 0h144m-247 8h139m44-1h20m-141 9h118m-71 9h45"/>
    <path fill="none" stroke="currentColor" stroke-width="2" d="M47 53q7 0 12 7 1-8 11-11m9-12q6-1 10 5 1-7 10-8"/>
    </svg>"""


def river():
    ripples = []
    for i in range(38):
        x, y = (i * 211 + 25) % 606, 260 + (i * 47) % 139
        ripples.append(f'<path d="M{x} {y}h{12 + i * 7 % 103}"/>')
    return """<svg class="river" aria-hidden="true" viewBox="0 0 600 440" preserveAspectRatio="xMidYMax slice">
    <circle cx="388" cy="148" r="79" fill="#edb66e"/>
    <g fill="none" stroke="#f7dfaf" stroke-width="1.25">
      <path d="M97 104h202m-99-10h110m94 31h126m-70-9h93M85 111h170" opacity=".52"/>
      <path d="M185 42q11 0 17 10 1-11 15-17m13 28q7 0 13 7 1-8 11-11m11-32q5-1 11 6 2-7 9-9" stroke-width="2.5"/>
    </g>
    <path fill="#bdc7a8" d="M0 215Q67 136 137 167t133-2q51-42 107 5t110-16q68-61 113-39v180H0Z"/>
    <path fill="#7caa97" d="M0 106q62 9 101 54t115 42 141 2q99 4 148-38t95-23v162H0Z"/>
    <path fill="#397b73" d="M0 151q44-13 125 50t194 24q39-22 137-15t144-45v140H0Z"/>
    <path fill="#e9d7aa" d="M0 240h600v200H0z"/>
    <path fill="#9fbbae" d="M0 247h448l-63 11 109 10-154 18 145 4-83 20 65 36H0Z"/>
    <path fill="#518c82" d="M0 250h267l-97 17 119 6-207 11 137 19-26 39 323-2v100H0Z"/>
    <path fill="#245d57" d="M0 183q103 35 166 35t96 28H0ZM600 190q-31 31-95 37t-80 17h175Z"/>
    <g stroke="#f6e8c8" fill="none" stroke-width="1.35" opacity=".7">""" + "".join(ripples) + """</g>
    <g fill="#153f3d">
      <path d="M0 273q95 49 183 51 43 2 120 33L0 391ZM600 253q-39 18-45 32l-56 10-57 32 158 43Z"/>
      <path d="M0 371q167-56 245-21t189-15Q551 278 600 303v137H0Z"/>
      <path d="m31 308 13-128 11 128m5-3 11-84 9 91m411 11 13-91 10 85m-4 0 19-136 12 125m9-12 16-163 19 155Z"/>
    </g>
    <g fill="#113533">
      <path d="M0 350q95-42 178 8t201 14q131-58 221-35v110H0Z"/>
      <path d="m16 366 21-159 12 159m12 2 18-135 12 135m7-5 8-101 14 107m370 21 14-99 10 102m13-18 15-119 13 123m17 0 15-183 14 175Z"/>
    </g>
    <g transform="translate(304 251)"><path d="m-27 39 36 12 46-11-22 19H-7Z" fill="#143f3f"/>
      <path d="M8 46V-13L-22 39Z" fill="#fff7db"/><path d="M12 3v43l27-6Z" fill="#ba593e"/>
      <path d="M10-15v65M-12 63h53m-45 6h31" stroke="#18403d" stroke-width="1.7"/></g>
    <path d="M48 403h221m60 0h223" stroke="#d2b982" stroke-width="1"/>
    <path d="m283 403 17-7 17 7-17 7Z" fill="#d2b982"/>
    </svg>"""


CSS = """
:root{color-scheme:light;--ink:#193d39;--gold:#9e603a;--paper:#fffdf4;--rule:#d9d1bb;
--song:'Songti SC','STSong','Noto Serif CJK SC','Source Han Serif SC',SimSun,serif;
--sans:'PingFang SC','Microsoft YaHei',system-ui,sans-serif;--roman:'Iowan Old Style',Baskerville,Georgia,serif}
*{box-sizing:border-box}
body{margin:0;background:#e3e1d7;color:var(--ink);font-family:var(--song);overflow-wrap:anywhere}
main{width:min(1080px,calc(100% - 88px));margin:42px auto 64px}
a{color:inherit;text-decoration:none}a:focus-visible{outline:2px solid #ba7245;outline-offset:4px}
h1,h2,h3,p,ol,li{margin:0;padding:0}ol{list-style:none}
.spread{position:relative;display:grid;grid-template-columns:1fr 1fr;margin:0 0 40px;
background:var(--paper);box-shadow:0 17px 40px #172e2723,0 4px 5px #513a241a,0 2px #e6dfc9,0 4px #fffaf0}
.spread>*{min-width:0}
.spread:after{content:'';pointer-events:none;position:absolute;inset:0;
background:linear-gradient(90deg,transparent 46%,#402d1110 49.3%,#0c180e33 49.94%,#fff8d519 50%,#67543420 50.2%,transparent 53%)}
.cover,.contents{min-height:692px}
.cover{position:relative;overflow:hidden;text-align:center;background:#153f3d;color:#fff4d6;isolation:isolate;
display:flex;flex-direction:column;align-items:center}
.cover:before{content:'';position:absolute;inset:0;pointer-events:none;z-index:1;
background:linear-gradient(90deg,#011b1944,transparent 2.4%,#06181750 3%,#fffdd112 3.7%,transparent 5%),
repeating-linear-gradient(95deg,#fff0b606 0,#fff0b606 1px,transparent 1px,transparent 4px)}
.brand{font:21px var(--roman);letter-spacing:-.45px;white-space:nowrap}
.brand b{font-weight:650}.brand i{font-weight:400}
.cover .brand{margin-top:55px;color:#ecd7a3}
.cover .tag{font:12px var(--sans);letter-spacing:6px;padding-left:6px;margin:41px 0 14px;color:#f2d799}
.cover h1{font-size:clamp(38px,4.4vw,55px);font-weight:600;line-height:1.36;letter-spacing:.1em;padding-left:.1em;
width:88%;text-wrap:balance}.cover h1.long{font-size:31px;letter-spacing:.03em}
.byline{font-size:17px;font-weight:500;letter-spacing:4px;margin:24px 0 0;max-width:85%}
.river{display:block;width:100%;margin-top:auto}
.contents,.leaf{padding:54px clamp(30px,4.4vw,65px) 40px;display:flex;flex-direction:column}
.running,.folio{display:flex;align-items:center;justify-content:space-between;gap:12px;color:#67746a;
font:12px var(--sans);letter-spacing:2px}
.running{border-bottom:1px solid var(--rule);padding:0 0 13px}
.running .brand{font-size:16px;letter-spacing:-.15px}
.contents h2{font-size:35px;letter-spacing:.2em;margin:24px 0 14px;font-weight:600}
.toc{display:grid;align-items:baseline;grid-template-columns:32px minmax(0,1fr) auto;
gap:6px;padding:14px 0;border-bottom:1px solid var(--rule);transition:color .2s}
.toc:hover,.folio a:hover,.next a:hover{color:#b15c32}
.toc .num,.pageno{color:var(--gold);font:italic 17px var(--roman);letter-spacing:.5px}
.toc strong{font-size:20px;line-height:1.45;font-weight:600;letter-spacing:1px}
.toc small{font:12px/1.6 var(--sans);letter-spacing:1px;color:#72685a;text-align:right}
.contents li:last-child .toc{border:0}
.contents .folio{margin-top:auto;padding-top:24px}.folio a{padding:7px 0}
.empty{margin:65px 0 25px;font-size:19px;line-height:2}
.empty-note{font:14px/2 var(--sans);color:#6b6a5e}
.chapter{scroll-margin-top:23px;min-height:530px}
.front{background:#f5f1e3;text-align:center}
.front-inner{position:sticky;top:0;min-height:530px;padding:97px 8% 52px;
display:flex;align-items:center;flex-direction:column;justify-content:center}
.chapter-no{color:var(--gold);font-size:15px;letter-spacing:5px;padding-left:5px}
.front h2{font-size:clamp(30px,3.1vw,40px);font-weight:600;line-height:1.5;letter-spacing:.09em;margin-top:14px}
.scene{width:90%;display:block;margin:42px auto 12px}
.subjects{margin:23px 0 6px;font:14px/2.2 var(--song);letter-spacing:1px;
color:#67553b;text-wrap:balance}
.subjects a{white-space:nowrap;padding:6px 0;border-bottom:1px solid #cebea0}
.subjects a:hover{color:#a14325;border-color:currentColor}
.body section{scroll-margin-top:48px}.body section:target h3{color:#984320}
.body section:target h3:before{content:'◆';font:11px var(--song);margin-right:9px;vertical-align:middle}
.leaf{background:#fffdf6;line-break:strict}
.body{padding:5px 0 27px}
h3{color:var(--gold);font:600 20px/1.5 var(--song);letter-spacing:.08em;margin:25px 0 10px;break-after:avoid}
.prose{font:18px/1.98 var(--song);color:#283731;text-align:justify;white-space:pre-wrap;unicode-bidi:plaintext;
hanging-punctuation:allow-end;orphans:2;widows:2}
.prose+.prose{text-indent:2em;margin-top:6px}
.leaf .folio{border-top:1px solid var(--rule);padding-top:11px;margin-top:auto}
.tail{letter-spacing:2px;color:var(--gold)}
@media screen and (max-width:980px){main{width:calc(100% - 40px);margin:20px auto}.toc small{display:none}
.contents,.leaf{padding:37px 32px}.cover,.contents{min-height:614px}.toc{padding:13px 0}.toc strong{font-size:18px}
.front-inner{min-height:460px}.prose{font-size:17px}}
@media screen and (max-width:740px){body{background:#f2efe6}main{width:min(100%,600px);margin:0 auto}
.spread{display:block;box-shadow:none;margin:0 0 14px}.spread:after{display:none}.cover{min-height:0}
.cover .brand{margin-top:42px}.cover .tag{margin:33px 0 12px}.cover h1{font-size:clamp(32px,8.6vw,46px)}
.cover h1.long{font-size:26px}.byline{margin-top:16px;font-size:15px}.river{margin-top:19px}
.contents{min-height:0;padding:35px 7%}.toc small{display:block;font-size:11px;letter-spacing:0}.contents h2{font-size:28px}
.toc{grid-template-columns:26px minmax(0,1fr) auto}.toc strong{font-size:18px;letter-spacing:0}
.chapter,.front-inner{min-height:0}.front-inner{padding:53px 5% 27px;position:static}.scene{width:76%;max-width:310px;margin:16px auto 0}
.front h2{font-size:31px;margin-top:9px}.leaf{padding:24px 7% 20px}.leaf .running{display:none}
h3{margin:18px 0 11px}.prose{font-size:18px;line-height:1.92}.running,.folio{letter-spacing:1px}}
@media screen and (max-width:390px){.toc{grid-template-columns:24px minmax(0,1fr)}.toc small{grid-column:2;text-align:left}}
@media print{@page{size:A5;margin:15mm 15mm 16mm}body,main{width:100%;margin:0;background:white}
*{print-color-adjust:exact;-webkit-print-color-adjust:exact} .spread{display:block;box-shadow:none;margin:0}
.spread:after,.leaf .running,.folio,.subjects,.cover:before,.body section:target h3:before{display:none}
.cover,.contents{min-height:0;break-after:page}.river{flex-shrink:0}
.cover .tag{margin:36px 0 12px}.cover h1{font-size:34px}.cover h1.long{font-size:25px}
.river{margin-top:40px}.contents,.leaf{padding:0;background:white}.chapter{min-height:0;break-before:page}
.front,.front-inner{break-inside:avoid;background:white}.front-inner{position:static;min-height:0;padding:10px 0 0}
.front h2{margin-top:6px;font-size:27px}.scene{width:45%;margin:4px auto}.prose{font-size:12pt;line-height:1.8}
.toc{padding:12px 0}h3{font-size:14pt}.body{padding:0}}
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


def render(chapters, title=DEFAULT_TITLE, author=""):
    """One document, no external links or scripts. Only titles and approved prose."""
    label = escape(title)
    byline = f'<p class="byline">{escape(author)}</p>' if author else ""
    size = ' class="long"' if len(title) > 7 else ""
    output = ["""<!doctype html>
<html lang="zh-CN" translate="no"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>""" + label + " · Tecillas mylifebook</title><style>", CSS, "</style></head><body><main>",
              '<div class="spread opening" id="cover"><header class="cover">',
              BRAND, '<p class="tag">自传</p>', f'<h1{size}>{label}</h1>', byline, river(),
              '</header><nav id="contents" class="contents" aria-label="本书目录">',
              f'<div class="running">{BRAND}<span>自传</span></div><h2>目录</h2>']
    if not chapters:
        output.extend(['<p class="empty">这本书里还没有内容。</p>',
                       '<p class="empty-note">在已接入的聊天里说一件自己的事，末尾加上 -t 再发送。重新打开这本书，就能看到保存的故事。</p>'])
    else:
        output.append("<ol>")
        for i, chapter in enumerate(chapters, 1):
            sub = " · ".join(section.title for section in chapter.sections[:2])
            output.append(f'<li><a class="toc" href="#{chapter.key}"><span class="num">{i:02}</span>'
                          f'<strong>{escape(chapter.title)}</strong><small>{escape(sub)}</small></a></li>')
        output.append('</ol>')
        output.append(f'<div class="folio"><a href="#{chapters[0].key}">从第一章读起　→</a><span>卷首</span></div>')
    output.append("</nav></div>")
    for i, chapter in enumerate(chapters, 1):
        number = "第" + NUMBERS[i-1] + "章"
        subjects = ""
        if len(chapter.sections) > 1:
            links = [f'<a href="#{fragment(chapter, section)}">{escape(section.title)}</a>'
                     for section in chapter.sections]
            subjects = '<nav class="subjects" aria-label="本章主题">' + "　·　".join(links) + "</nav>"
        output.append(f'<article class="spread chapter" id="{chapter.key}">'
                      f'<header class="front"><div class="front-inner"><p class="chapter-no">{number}</p>'
                      f'<h2>{escape(chapter.title)}</h2>{scene(chapter.key)}{subjects}</div></header>'
                      f'<div class="leaf"><div class="running">{BRAND}<span class="pageno">{i:02}</span></div>'
                      '<div class="body">')
        for section in chapter.sections:
            output.append(f'<section id="{fragment(chapter, section)}"><h3>{escape(section.title)}</h3>')
            for paragraph in section.paragraphs:
                output.append(f'<p class="prose">{escape(paragraph, quote=False)}</p>')
            output.append("</section>")
        more = (f'<a href="#{chapters[i].key}">下一章　→</a>' if i < len(chapters)
                else '<a class="tail" href="#cover">回到封面　↑</a>')
        output.append(f'</div><footer class="folio"><a href="#contents">目录</a>{more}</footer></div></article>')
    output.append("</main></body></html>")
    return "\n".join(output)
