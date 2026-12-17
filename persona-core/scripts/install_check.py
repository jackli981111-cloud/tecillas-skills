"""Read-only installation diagnostics. Return fixed labels only, never host or archive contents."""

import json
import os
from pathlib import Path
import shlex
import stat
import subprocess
import sys

from host_hooks import definition, hook_config
from local_volume import require_local_volume


def _matches(runtime, expected):
    """Verify shipped files before running status. Refuse extra import candidates."""
    if not {"scripts/core.py", "scripts/profile_location.py", "scripts/local_volume.py"} <= expected.keys():
        return False
    require_local_volume(runtime)
    for relative, data in expected.items():
        name = Path(relative)
        if name.is_absolute() or ".." in name.parts:
            return False
        path = runtime / name
        require_local_volume(path.parent)
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_size != len(data)
                or path.read_bytes() != data):
            return False
    for path in (runtime / "scripts").iterdir():
        if path.name != "__pycache__" and "scripts/" + path.name not in expected:
            return False
    return True


# Isolated interpreter; keep Python from reading stale bytecode. In particular,
# decline a permissions repair if core.status encounters a damaged archive.
_STATUS = """
import json, os, sys
sys.pycache_prefix = os.devnull
sys.path.append(sys.argv[1])
def forbid(event, args):
    if event.startswith(('socket.', 'subprocess.')) or event in ('os.chmod', 'os.system'):
        raise PermissionError
sys.addaudithook(forbid)
from profile_location import installed_home
if installed_home() is None:
    sys.exit(1)
import core
state = core.run(['status'])
if state.get('personal_install') is not True or state.get('initialized') is not True:
    sys.exit(1)
print(json.dumps(state['enabled']))
"""


def _status(runtime):
    proc = subprocess.run(
        [sys.executable, "-I", "-S", "-B", "-c", _STATUS, str(runtime / "scripts")],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        timeout=15, check=True)
    state = json.loads(proc.stdout)
    if type(state) is not bool:
        raise ValueError("Invalid status")
    return state


def _hook(runtime, client, project):
    path = hook_config(client, project)
    if path is None or path.is_symlink() or path.parent.is_symlink():
        return "unknown"
    if not path.exists():
        return "missing"
    if not path.is_file():
        return "unknown"
    settings = json.loads(path.read_text(encoding="utf-8-sig"))
    groups = settings.get("hooks", {}).get("UserPromptSubmit", [])
    if not isinstance(groups, list):
        return "unknown"
    item = definition(client, runtime)
    if not any(isinstance(g, dict) and isinstance(g.get("hooks"), list)
               and item in g["hooks"] for g in groups):
        return "missing"
    if client == "claude-code" and settings.get("disableAllHooks"):
        return "disabled"
    return "registered"


def _browser(runtime):
    """Check only the native bridge. Browser extension approval is always separate."""
    from browser_install import HOST_NAME, ORIGIN, _browser_dirs

    if sys.platform not in ("darwin", "linux", "win32"):
        return "manual"
    private = runtime.parents[1]
    args = [sys.executable, "-E", "-s", "-S", "-B", str(runtime / "scripts/browser_host.py")]
    if os.name == "nt":
        import winreg
        launcher = private / "persona-browser.cmd"
        command = " ".join('"' + arg + '"' for arg in args)
        body = "@echo off\r\n" + command + ' "%~1"\r\n'
        manifests = [private / (HOST_NAME + ".json")]
        for vendor in ("Google\\Chrome", "Microsoft\\Edge", "Chromium"):
            location = f"Software\\{vendor}\\NativeMessagingHosts\\{HOST_NAME}"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, location) as key:
                value, kind = winreg.QueryValueEx(key, "")
                if kind != winreg.REG_SZ or value != str(manifests[0]):
                    return "missing"
    else:
        launcher = private / "persona-browser"
        body = "#!/bin/sh\nexec " + shlex.join(args) + ' "$@"\n'
        if not os.access(launcher, os.X_OK):
            return "missing"
        manifests = [folder / (HOST_NAME + ".json") for folder in _browser_dirs()]
    if launcher.is_symlink() or not launcher.is_file() or launcher.read_bytes() != body.encode("utf-8"):
        return "missing"
    for path in manifests:
        if path.is_symlink() or not path.is_file():
            return "missing"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        if (manifest.get("name") != HOST_NAME or manifest.get("type") != "stdio"
                or manifest.get("allowed_origins") != [ORIGIN] or manifest.get("path") != str(launcher)):
            return "missing"
    return "registered"


def check(runtime, expected, clients, *, browser=False, project=None):
    """Check registration only. A registered hook may still require host approval."""
    runtime = Path(runtime)
    out = {"ok": False, "runtime": False, "profile": False, "enabled": False,
           "hooks": {c: "unknown" for c in clients if c in ("codex", "claude-code")},
           "browser": "missing" if browser else "not_requested"}
    errors = (OSError, ValueError, TypeError, AttributeError, RecursionError, subprocess.SubprocessError)
    try:
        if not _matches(runtime, expected):
            return out
        out["runtime"] = True
        out["enabled"] = _status(runtime)
        out["profile"] = True
    except errors:
        if not out["runtime"]:
            return out
    for client in out["hooks"]:
        try:
            out["hooks"][client] = _hook(runtime, client, project)
        except errors:
            pass
    if browser:
        try:
            out["browser"] = _browser(runtime)
        except errors:
            pass
    out["ok"] = (out["profile"] and out["browser"] != "missing"
                 and all(v in ("registered", "disabled") for v in out["hooks"].values()))
    return out
