#!/bin/sh
set -eu
cd "$(dirname "$0")"
printf '%s\n' 'Tecillas mylifebook · 自动识别 Codex 和 Claude Code，准备网页扩展的本机连接。'
if [ -f install.py ]; then
  exec python3 -E -s -S -B install.py "$@"
fi
exec python3 -E -s -S -B ../install.py "$@"
