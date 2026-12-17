#!/bin/sh
set -eu
launcher="$HOME/.tecillas/runtime/persona-core/scripts/recall_terminal.py"
if [ "$#" -ne 0 ]; then
  printf '%s\n' 'Open Recall first, then enter your search in the window.' >&2
  exit 2
fi
if [ ! -f "$launcher" ]; then
  printf '%s\n' 'Run Install.command first, then open Recall.command again.' >&2
  exit 1
fi
exec python3 -E -s -S -B "$launcher"
