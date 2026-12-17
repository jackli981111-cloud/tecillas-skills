#!/bin/sh
set -eu
umask 077
fail() { printf '%s\n' "$1" >&2; exit 1; }
if [ "$#" -ne 0 ] || [ -n "${SSH_CLIENT:-}${SSH_CONNECTION:-}${SSH_TTY:-}" ]; then
  fail '请在 Mac 本机双击 Studio.command，打开个人书房。'
fi
root="$HOME/.tecillas/runtime/persona-core"
[ -f "$root/scripts/studio_mac.m" ] && [ -f "$root/studio/index.html" ] ||
  fail '请先解压全部文件，并运行 Install.command 安装或升级。'
/usr/bin/xcode-select -p >/dev/null 2>&1 ||
  fail '个人书房需要 Mac 命令行工具。请先在终端运行 xcode-select --install。'
cd /
py="$(command -v python3 || true)"
case "$py" in
  /*) ;;
  *) fail '请安装 Python 3.9 或更高版本。' ;;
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
        sys.exit("请检查本机安装目录的所有者和权限，或重新运行 Install.command。")
try:
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError()
    for d in [root.parent.parent, root.parent, root, root / "scripts", root / "studio"]:
        verify(d, True)
    for pattern in ["scripts/*.py", "scripts/studio_mac.m", "scripts/resume_pdf.h", "studio/*"]:
        for child in root.glob(pattern):
            verify(child, False)
except (OSError, ValueError):
    sys.exit("本机安装目录缺失或不安全，请重新运行 Install.command。")
PY
# No binary is downloaded or bundled. The temporary directory holds only the executable.
build="$(/usr/bin/mktemp -d /private/tmp/tecillas-studio.XXXXXXXX)"
trap '/bin/rm -f "$build/Studio" "$build/ContentRuleList-TecillasStudioOffline"; /bin/rmdir "$build" 2>/dev/null || true' EXIT
/usr/bin/clang -fobjc-arc -O1 -mmacosx-version-min=12.0 -framework Cocoa -framework WebKit \
  -framework PDFKit -framework ImageIO -framework UniformTypeIdentifiers \
  "$root/scripts/studio_mac.m" -o "$build/Studio" ||
  fail '未能启动个人书房，请确认已安装 Mac 命令行工具和 macOS 12.3 或更高版本。'
"$build/Studio" "$py" "$root"
