#!/bin/sh
set -eu
launcher="$HOME/.tecillas/runtime/persona-core/scripts/recall_terminal.py"
if [ "$#" -ne 0 ]; then
  printf '%s\n' '请打开回顾窗口后再输入问题。' >&2
  exit 2
fi
if [ ! -f "$launcher" ]; then
  printf '%s\n' '请先运行同目录的 Install.command，再打开 Recall.command。' >&2
  exit 1
fi
exec python3 -E -s -S -B "$launcher"
