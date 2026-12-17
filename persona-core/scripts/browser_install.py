"""Register the bundled extension's private, single-message native host."""

import json
import os
from pathlib import Path
import shlex
import sys
import tempfile

from browser_host import ORIGIN

HOST_NAME = "com.tecillas.persona_core"


def _publish(path, data, mode):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError(f"Expected a regular file for the browser bridge at {path}")
    if path.exists() and path.read_bytes() == data:
        if os.name == "posix" and (path.stat().st_mode & 0o777) != mode:
            path.chmod(mode)
        return
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".tecillas-host-")
    try:
        with os.fdopen(fd, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(name, mode)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _browser_dirs():
    if sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
        names = ("Google/Chrome", "Chromium", "Microsoft Edge")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        if not base.is_absolute():
            raise ValueError("Choose an absolute browser configuration location.")
        names = ("google-chrome", "chromium", "microsoft-edge")
    return [base / name / "NativeMessagingHosts" for name in names]


def _register_windows(manifest):
    import winreg
    for vendor in ("Google\\Chrome", "Microsoft\\Edge", "Chromium"):
        location = f"Software\\{vendor}\\NativeMessagingHosts\\{HOST_NAME}"
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, location) as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, str(manifest))


def register_browsers(runtime):
    """Set up only the local pipe. The user activates the extension in their browser."""
    private = runtime.parents[1]
    host = runtime / "scripts/browser_host.py"
    args = [sys.executable, "-E", "-s", "-S", "-B", str(host)]
    if os.name == "nt":
        if any(c in arg for arg in args for c in '%!"\r\n'):
            raise ValueError("Unsupported character in browser host path.")
        launcher = private / "persona-browser.cmd"
        command = " ".join('"' + arg + '"' for arg in args)
        body = "@echo off\r\n" + command + ' "%~1"\r\n'
    else:
        launcher = private / "persona-browser"
        body = "#!/bin/sh\nexec " + shlex.join(args) + ' "$@"\n'
    _publish(launcher, body.encode("utf-8"), 0o700)
    manifest = {"name": HOST_NAME, "description": "Tecillas offline persona card",
                "path": str(launcher), "type": "stdio", "allowed_origins": [ORIGIN]}
    data = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    if os.name == "nt":
        target = private / (HOST_NAME + ".json")
        _publish(target, data, 0o600)
        _register_windows(target)
    else:
        for folder in _browser_dirs():
            if any(p.is_symlink() for p in (folder, *folder.parents) if p != Path.home().parent):
                raise ValueError("A browser configuration directory contains a symbolic link.")
            _publish(folder / (HOST_NAME + ".json"), data, 0o600)
    return ("In Chrome or Edge, open Extensions, turn on Developer mode and choose Load unpacked. "
            + "Select " + str(runtime / "browser") + " and refresh your chat page.")
