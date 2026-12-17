#!/bin/sh
set -eu
launcher="$HOME/.tecillas/runtime/persona-core/scripts/terminal_tab.py"
if [ ! -f "$launcher" ]; then
  printf '%s\n' '请先运行同目录里的 Install.command，再打开 Codex-Tab.command。' >&2
  exit 1
fi
exec python3 -E -s -S -B "$launcher" codex
