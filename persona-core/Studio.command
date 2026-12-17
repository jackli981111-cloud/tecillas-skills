#!/bin/sh
set -eu
umask 077
fail() { printf '%s\n' "$1" >&2; exit 1; }
if [ "$#" -ne 0 ] || [ -n "${SSH_CLIENT:-}${SSH_CONNECTION:-}${SSH_TTY:-}" ]; then
  fail 'Double-click Studio.command on your Mac to open your journal.'
fi
root="$HOME/.tecillas/runtime/persona-core"
[ -f "$root/scripts/studio_mac.m" ] && [ -f "$root/studio/index.html" ] ||
  fail 'Extract the entire ZIP and run Install.command to install or update mylifebook.'
/usr/bin/xcode-select -p >/dev/null 2>&1 ||
  fail 'Studio requires Apple Command Line Tools. Run xcode-select --install in Terminal.'
cd /
py="$(command -v python3 || true)"
case "$py" in
  /*) ;;
  *) fail 'Install Python 3.9 or later before opening Studio.' ;;
esac
# Verify the private installation before executing any of its source code.
"$py" -I -S -B - "$root" <<'PY'
from pathlib import Path
import os, stat, sys
root = Path(sys.argv[1])
def verify(path, directory):
    st = path.lstat()
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not kind(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o022:
        sys.exit("Check the owner and permissions of your local installation or run Install.command again.")
try:
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError()
    for d in [root.parent.parent, root.parent, root, root / "scripts", root / "studio"]:
        verify(d, True)
    for pattern in ["scripts/*.py", "scripts/studio_mac.m", "scripts/resume_pdf.h", "studio/*"]:
        for child in root.glob(pattern):
            verify(child, False)
except (OSError, ValueError):
    sys.exit("The local installation is missing or unsafe. Run Install.command again.")
PY
# No binary is downloaded or bundled. The temporary directory holds only the executable.
build="$(/usr/bin/mktemp -d /private/tmp/tecillas-studio.XXXXXXXX)"
trap '/bin/rm -f "$build/Studio" "$build/ContentRuleList-TecillasStudioOffline"; /bin/rmdir "$build" 2>/dev/null || true' EXIT
/usr/bin/clang -fobjc-arc -O1 -mmacosx-version-min=12.0 -framework Cocoa -framework WebKit \
  -framework PDFKit -framework ImageIO -framework UniformTypeIdentifiers \
  "$root/scripts/studio_mac.m" -o "$build/Studio" ||
  fail 'Could not open Studio. Check that you have Apple Command Line Tools and macOS 12.3 or later.'
"$build/Studio" "$py" "$root"
