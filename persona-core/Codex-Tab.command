#!/bin/sh
set -eu
launcher="$HOME/.tecillas/runtime/persona-core/scripts/terminal_tab.py"
if [ ! -f "$launcher" ]; then
  printf '%s\n' 'Run Install.command first, then open Codex-Tab.command again.' >&2
  exit 1
fi
exec python3 -E -s -S -B "$launcher" codex
