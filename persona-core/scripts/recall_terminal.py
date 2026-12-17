"""Query private memories in an interactive terminal, without shell history."""

import io
import os
import sys
import unicodedata

import core
from daily_hook import deny_network


PAGE = 2048
CLEAR = "\033[2J\033[H"
ENTER = "\033[?1049h"
LEAVE = "\033[?1049l"
HELP = "本机记忆回顾   输入问题或关键词   /clear 清屏   q 退出"
LABELS = {"manual": "主动记下", "automatic": "自动记下", "confirmed": "已确认"}
ERRORS = {
    "unavailable": "本地档案暂时无法读取。请检查安装和存储位置。",
    "invalid": "请换一个关键词或问题，最多 256 个字符。",
    "missing": "这条记忆已无法读取。请重新搜索。",
    "unindexed": "请重新运行 Install.command，建立本地索引后再来回顾。",
}


def safe(text, multiline=False):
    """Neutralize C0/C1, terminal escapes and direction overrides before display."""
    def display(char):
        if char == "\n" and multiline:
            return char
        if char.isspace():
            return " "
        if char == "\u200d" or char.isprintable():
            return char
        return "�"

    return "".join(map(display, text))


def cells(char):
    if unicodedata.combining(char) or char in "\u200d\ufe0f":
        return 0
    return 2 if unicodedata.east_asian_width(char) in ("F", "W") else 1


def preview(text, width):
    text = safe(text)
    for index, char in enumerate(text):
        width -= cells(char)
        if width < 1:
            return text[:index] + "…"
    return text


def screens(text, width, height):
    """Fit a source page into the alternate screen, which need not scroll."""
    text = safe(text, multiline=True)
    parts = []
    start = row = column = 0
    for index, char in enumerate(text):
        size = cells(char)
        if column + size > width:
            row += 1
            column = 0
        if row >= height:
            parts.append((start, text[start:index]))
            row = column = 0
            start = index
        if char == "\n":
            row += 1
            column = 0
        else:
            column += size
    parts.append((start, text[start:]))
    return parts


def lookup(args, query=None):
    try:
        if query is None:
            return core.run(args)
        return core.run(args, io.BytesIO(query.encode("utf-8")))
    except (Exception, SystemExit):
        # Never display exceptions, query text, paths or backend diagnostics.
        return {"error": "unavailable"}


def session(reader, writer, size):
    """Only explicit searches can establish the list of selectable records."""
    hits = []
    source = None
    parts = []
    index = 0
    notice = ""
    while True:
        width, height = size()
        width, height = width or 80, height or 24
        writer.write(CLEAR + HELP + "\n\n")
        if notice:
            writer.write(notice + "\n")
            notice = ""
        elif source:
            start, text = parts[index]
            first = int(source["offset"]) + start + 1
            last = first + len(text) - 1
            writer.write(f"原话  {first}–{last} / {int(source['total'])} 字符\n")
            writer.write(text + "\n\np 上一屏   n 下一屏   b 返回列表\n")
        elif hits:
            for num, hit in enumerate(hits, 1):
                label = LABELS.get(hit.get("source"), "已保存")
                snippet = preview(hit["snippet"], max(8, width - 16))
                writer.write(f"{num}. {label}  {snippet}\n")
            writer.write("\n输入序号查看原话，或直接提新问题。\n")
        writer.write("\n› ")
        writer.flush()
        raw = reader.readline()
        if not raw:
            return
        query = raw.strip()
        key = query.lower()
        if key in ("q", "/quit", "/exit", "退出"):
            return
        if key in ("/clear", "清屏"):
            hits, source, parts = [], None, []
            continue
        if key in ("b", "返回"):
            source, parts = None, []
            continue
        if not query:
            continue

        if key in ("p", "上一页", "上一屏", "n", "下一页", "下一屏"):
            if not source:
                continue
            forward = key in ("n", "下一页", "下一屏")
            if forward and index + 1 < len(parts):
                index += 1
                continue
            if not forward and index > 0:
                index -= 1
                continue
            if forward:
                offset = source.get("next_offset")
                if offset is None:
                    continue
            else:
                if not source["offset"]:
                    continue
                offset = max(0, source["offset"] - PAGE)
            record = source["id"]
        elif hits and query.isdecimal() and len(query) <= 2:
            number = int(query)
            if not 1 <= number <= len(hits):
                notice = "没有这个序号。按 b 返回列表，或直接输入新问题。"
                continue
            hit = hits[number - 1]
            record, offset, forward = hit["id"], hit["offset"], True
        else:
            hits, source, parts = [], None, []
            if query.startswith("/find "):
                query = query[6:].strip()
            if not query or len(query) > 256:
                notice = ERRORS["invalid"]
                continue
            result = lookup(["recall"], query)
            if result.get("error"):
                notice = ERRORS.get(result["error"], ERRORS["unavailable"])
            else:
                hits = result.get("results", [])
                if not hits:
                    notice = "没有找到相关记忆。可以试试更短的关键词。"
            continue

        source = lookup(["source", str(int(record)), "--offset", str(int(offset))])
        if source.get("error"):
            notice = ERRORS.get(source["error"], ERRORS["unavailable"])
            hits, source, parts = [], None, []
            continue
        parts = screens(source["text"], max(4, width - 2), max(1, height - 9))
        index = 0 if forward else len(parts) - 1


def main():
    if len(sys.argv) != 1 or not (sys.stdin.isatty() and sys.stdout.isatty()) or os.environ.get("TERM") == "dumb":
        print("请在独立交互终端中打开 Recall.command，在窗口内输入问题。", file=sys.stderr)
        return 2
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.write(ENTER)
    try:
        session(sys.stdin, sys.stdout, os.get_terminal_size)
    except (KeyboardInterrupt, EOFError):
        pass
    except Exception:
        print("本机回顾暂时无法使用。", file=sys.stderr)
        return 1
    finally:
        # Leave the user's original terminal and scrollback untouched.
        sys.stdout.write(CLEAR + LEAVE)
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.addaudithook(deny_network)
    sys.exit(main())
