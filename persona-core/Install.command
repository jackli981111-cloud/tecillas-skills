#!/bin/sh
set -eu
cd "$(dirname "$0")"
printf '%s\n' 'Tecillas mylifebook · Checking for Codex and Claude Code and setting up the local browser connection.'
if [ -f install.py ]; then
  exec python3 -E -s -S -B install.py "$@"
fi
exec python3 -E -s -S -B ../install.py "$@"
