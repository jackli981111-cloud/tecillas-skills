"""Opt-in CLI launcher. The host invokes us only for its external draft editor."""

import argparse
import os
from pathlib import Path
import re
import shlex
import shutil
import stat
import sys
import tempfile

from daily_hook import capture_request, deny_network


# Unknown fields must stop startup. On an unmodified Codex, Tab may SEND a draft.
CODEX_FLAGS = [
    "--no-daemon", "--strict-config",
    "-c", 'tui.keymap.global.open_external_editor=["tab"]',
    "-c", "tui.keymap.composer.queue=[]",
]
MAC_CODEX = "/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex"
MAX_DRAFT = 512 * 1024


def suffix(text):
    """Only propose an addition that would actually select manual capture."""
    body = text.strip()
    if (not body or body.lower().endswith(("-t", "-n", "-r")) or "\x00" in text
            or body.startswith(("/", "@", "$", "!", "#", ">", "```", "~~~"))
            or re.search(r"(?:^|\s)[@$]\S*$", body)):
        return ""
    addition = "-t" if text[-1].isspace() else " -t"
    mode, _ = capture_request(text + addition)
    return addition if mode == "manual" else ""


def draft_path(host, path):
    """Match only native scratch files. EDITOR can reach other child programs."""
    if not path.is_absolute() or path.parent.is_symlink():
        return False
    parent = path.parent.resolve()
    if host == "codex":
        home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve()
        return (parent in (home / ".codex/editor", home / "editor")
                and re.fullmatch(r"\.tmp[0-9a-zA-Z]{6,32}\.md", path.name) is not None)
    if host == "claude":
        return (parent == Path(tempfile.gettempdir()).resolve()
                and re.fullmatch(r"claude-prompt-[0-9a-fA-F-]{36}\.(?:md|txt)", path.name) is not None)
    return False


class _PanelInput:
    """Read only the foreground panel's lines. Never pass pasted keys to Codex."""

    def __init__(self, writer):
        self.writer = writer
        self.keys = self._keys()

    @staticmethod
    def _keys():
        import codecs
        decode = codecs.getincrementaldecoder("utf-8")(errors="replace")
        while True:
            data = os.read(0, 4096)
            if not data:
                return
            yield from decode.decode(data)

    def readline(self):
        from recall_terminal import safe
        line, sequence, paste = "", "", False
        for char in self.keys:
            if char == "\033":
                sequence = char
                continue
            if sequence:
                sequence += char
                if len(sequence) == 2 and char in "[O":
                    continue
                if len(sequence) < 32 and not ("@" <= char <= "~"):
                    continue
                if sequence == "\033[200~":
                    paste = True
                elif sequence == "\033[201~":
                    paste = False
                sequence = ""
                continue
            if paste and char in "\r\n\t":
                char = " "
            if not paste and char in "\003\004":
                return ""
            if char in "\r\n":
                return line + "\n"
            if not paste and char in "\b\177":
                line = line[:-1]
            elif not paste and char == "\025":
                line = ""
            elif (char.isprintable() or char == "\u200d") and len(line) < 257:
                line += char
            else:
                continue
            # Keep echo on the prompt row, including wide characters. The
            # terminal driver itself has echo and signal generation disabled.
            columns = os.get_terminal_size(1).columns
            tail = max(1, (columns - 6) // 2)
            self.writer.write("\r\033[K› " + ("…" if len(line) > tail else "") + safe(line[-tail:]))
            self.writer.flush()
        return ""


def inline_recall():
    """Display local results on the inherited terminal only, never via the draft."""
    import termios
    import tty

    if (os.environ.get("TECILLAS_TAB_PID") != str(os.getppid())
            or not os.environ.get("TERM", "").startswith(
                ("xterm", "screen", "tmux", "rxvt", "alacritty", "foot", "wezterm", "kitty", "ghostty"))
            or not all(os.isatty(fd) for fd in (0, 1, 2))
            or os.ttyname(0) != os.ttyname(1) or os.tcgetpgrp(0) != os.getpgrp()):
        return
    size = os.get_terminal_size(1)
    if size.columns < 20 or size.lines < 8:
        return
    import recall_terminal as panel
    original = termios.tcgetattr(0)
    try:
        # Codex can leave its TTY raw. Use explicit line endings and no
        # signals, so Ctrl+C exits this panel without interrupting the host.
        tty.setraw(0, termios.TCSAFLUSH)
        with os.fdopen(os.dup(1), "w", encoding="utf-8", newline="\r\n") as writer:
            try:
                writer.write(panel.ENTER + "\033[?2004h\033[?25h")
                panel.session(_PanelInput(writer), writer, os.get_terminal_size, panel.display_language())
            finally:
                writer.write(panel.CLEAR + "\033[?2004l" + panel.LEAVE)
                writer.flush()
    finally:
        # Drop unread, already queued input before the host resumes.
        termios.tcsetattr(0, termios.TCSAFLUSH, original)


def edit(host, path):
    """Append in place, or explicitly recall without writing to the draft."""
    if not draft_path(host, path):
        return 1
    flags = os.O_RDWR | os.O_APPEND | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path, flags), "a+b", buffering=0) as draft:
        info = os.fstat(draft.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_size > MAX_DRAFT):
            return 1
        draft.seek(0)
        raw = draft.read(MAX_DRAFT + 1)
        if len(raw) != info.st_size:
            return 1
        if host == "codex" and raw == b"-r":
            # Close the only writable handle before reading any private data.
            draft.close()
            try:
                inline_recall()
            except (Exception, KeyboardInterrupt):
                # Do not expose local queries, paths or errors to the host.
                pass
            return 0
        addition = suffix(raw.decode("utf-8"))
        if addition:
            now = os.fstat(draft.fileno())
            if (now.st_size, now.st_mtime_ns) != (info.st_size, info.st_mtime_ns):
                return 1
            return int(draft.write(addition.encode("ascii")) != len(addition))
    return 0


def launch(host):
    executable = shutil.which(host)
    if not executable and host == "codex" and sys.platform == "darwin" and os.access(MAC_CODEX, os.X_OK):
        executable = MAC_CODEX
    if not executable:
        raise SystemExit(f"{host} CLI is missing or not on PATH.")
    command = shlex.join([sys.executable, "-E", "-s", "-S", "-B",
                          str(Path(__file__).resolve()), "--edit", host])
    env = dict(os.environ, VISUAL=command, EDITOR=command)
    from recall_terminal import display_language
    chinese = display_language().startswith("zh")
    if host == "codex":
        args = [executable, *CODEX_FLAGS]
        env["TECILLAS_TAB_PID"] = str(os.getpid())
        hint = "普通草稿按 Tab 补 -t。单独输入 -r 按 Tab，看到本机回顾面板后再输入问题。此模式停用 Tab 排队。" if chinese else (
            "Tab adds -t. To search, type -r alone and press Tab. Enter your query in the local panel. "
            "Tab queuing is disabled in this mode.")
    else:
        args = [executable]
        hint = "Claude Code 试验入口用 Ctrl+G 补 -t，Tab 保留原键位。" if chinese else (
            "In Claude Code, Ctrl+G adds -t. Tab keeps its usual behavior.")
    print(hint + (" 本次会话的外部编辑器仅处理草稿。请检查后自行发送。" if chinese else " Review the draft and send it yourself."), file=sys.stderr, flush=True)
    os.execve(executable, args, env)


def main():
    parser = argparse.ArgumentParser(description="对本次 CLI 会话启用本地草稿后缀快捷键。")
    parser.add_argument("host", choices=("codex", "claude"))
    parser.add_argument("--edit", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("file", nargs="?", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if os.name != "posix":
        parser.error("Use a macOS or Linux terminal.")
    if args.edit:
        sys.addaudithook(deny_network)
        try:
            return edit(args.host, Path(args.file)) if args.file else 1
        except (OSError, ValueError, RuntimeError):
            return 1
    if args.file or not (sys.stdin.isatty() and sys.stdout.isatty()):
        parser.error("Start in an interactive terminal without passing conversation text.")
    launch(args.host)


if __name__ == "__main__":
    sys.exit(main())
