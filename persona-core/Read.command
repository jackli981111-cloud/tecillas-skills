#!/bin/sh
set -eu
launcher="$HOME/.tecillas/runtime/persona-core/scripts/open_book.py"
if [ "$#" -ne 0 ]; then
  printf '%s\n' '请直接双击 Read.command 阅读自传，无需输入参数。' >&2
  exit 2
fi
if [ ! -f "$launcher" ]; then
  printf '%s\n' '请先运行同目录的 Install.command 安装或升级 Tecillas mylifebook。' >&2
  exit 1
fi
exec python3 -E -s -S -B "$launcher"
