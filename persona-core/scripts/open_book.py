"""Open the current account's existing mylifebook in a local macOS session."""

import os
from pathlib import Path
import subprocess
import sys

from book_store import checked_book
from core import database_path
from daily_hook import deny_network
from profile_location import installed_home


def book_path():
    """Validate the registered archive and generated book without displaying it."""
    runtime = Path.home() / ".tecillas/runtime/persona-core"
    home = installed_home(runtime)
    if home is None:
        raise ValueError("No personal installation.")
    return checked_book(database_path(home).parent)


def main():
    if (len(sys.argv) != 1 or sys.platform != "darwin"
            or not (sys.stdin.isatty() and sys.stdout.isatty())
            or any(os.environ.get(key) for key in ("SSH_CONNECTION", "SSH_CLIENT", "SSH_TTY"))):
        print("请在 Mac 本机双击 Read.command 阅读自传。", file=sys.stderr)
        return 2
    try:
        subprocess.run(["/usr/bin/open", str(book_path())], check=True, stdin=subprocess.DEVNULL,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, ValueError, subprocess.SubprocessError):
        print("无法打开 mylifebook.html。请检查本机档案权限，或重新运行 Install.command。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.addaudithook(deny_network)
    sys.exit(main())
