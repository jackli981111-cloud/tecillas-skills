#!/bin/sh
set -eu
launcher="$HOME/.tecillas/runtime/persona-core/scripts/open_book.py"
if [ "$#" -ne 0 ]; then
  printf '%s\n' 'Double-click Read.command to open your book without arguments.' >&2
  exit 2
fi
if [ ! -f "$launcher" ]; then
  printf '%s\n' 'Run Install.command first to install or update Tecillas mylifebook.' >&2
  exit 1
fi
exec python3 -E -s -S -B "$launcher"
