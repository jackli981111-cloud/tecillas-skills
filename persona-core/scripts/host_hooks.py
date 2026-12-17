"""Register the ordinary-turn handler in the selected user's or project's host config."""

import json
import os
from pathlib import Path
import re
import shlex
import stat
import sys
import tempfile


def hook_config(client, project):
    if client == "codex":
        parent = Path(project) / ".codex" if project is not None else Path(
            os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        return parent / "hooks.json"
    if client == "claude-code":
        if project is not None:
            return Path(project) / ".claude" / "settings.local.json"
        return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "settings.json"
    return None


def definition(client, installed_skill, *, executable=None):
    script = str(Path(installed_skill).absolute() / "scripts" / "daily_hook.py")
    args = [executable or sys.executable, "-E", "-s", "-S", "-B", script]
    if client == "claude-code":
        # Claude Code's exec form preserves each argument, including spaces or quotes.
        command = {"command": args[0], "args": args[1:]}
    elif os.name == "nt":
        # cmd.exe expands percent variables even between quotes. Decline ambiguous
        # paths on Windows; never synthesize an executable command from such a path.
        if any(c in value for value in (args[0], script) for c in '%!"\r\n'):
            raise ValueError("Windows Codex hook paths cannot contain %, !, a quote or a newline.")
        command = {"command": '"{}" -E -s -S -B "{}"'.format(args[0], script)}
    else:
        command = {"command": shlex.join(args)}
    return {"type": "command", **command, "timeout": 10}


def _parts(item):
    if not isinstance(item, dict) or item.get("type") != "command":
        return []
    command = item.get("command")
    if not isinstance(command, str):
        return []
    if "args" in item:
        return [command, *item["args"]] if isinstance(item["args"], list) else []
    try:
        parts = shlex.split(command, posix=os.name != "nt")
    except ValueError:
        return []
    if os.name == "nt":
        parts = [part.strip('"') for part in parts]
    return parts


def _python_name(executable):
    return re.fullmatch(r"(?:pythonw?|pypy)(?:\d+(?:\.\d+)*)?[dt]?(?:\.exe)?",
                        Path(executable).name, re.I) is not None


def old_command(item, script, *, standard_group=True):
    parts = _parts(item)
    if (standard_group and len(parts) == 3 and parts[1:] == ["-B", str(script)]
            and _python_name(parts[0]) and item.keys() <= {"type", "command", "args", "timeout"}
            and item.get("timeout", 10) == 10):
        return True
    if str(script) in parts or (isinstance(item, dict) and isinstance(item.get("command"), str)
                               and str(script) in item["command"]):
        raise ValueError("A custom hook still references the prior Persona Core. Remove its reference before installing.")
    return False


def _register(groups, client, installed_skill, desired):
    """Replace only our generated entries, in place, including stale interpreter paths."""
    script = str(Path(installed_skill).absolute() / "scripts" / "daily_hook.py")
    found = customized = changed = False
    updated = []
    for group in groups:
        if not isinstance(group, dict) or not isinstance(group.get("hooks"), list):
            updated.append(group)
            continue
        kept = []
        for hook in group["hooks"]:
            parts = _parts(hook)
            if script not in parts:
                kept.append(hook)
                continue
            executable = parts[0]
            # The old Python may have been removed. Compare its command literally,
            # without probing, resolving or executing anything from the host config.
            generated = hook == desired or (
                Path(executable).is_absolute() and _python_name(executable)
                and hook == definition(client, installed_skill, executable=executable))
            if set(group) != {"hooks"} or not generated:
                customized = True
                kept.append(hook)
                continue
            if not found:
                kept.append(desired)
                found = True
        if kept != group["hooks"]:
            changed = True
            if not kept:
                continue
            group["hooks"] = kept
        updated.append(group)
    if not found:
        if customized:
            raise ValueError("A customized Tecillas hook exists. Review its settings before adding a default hook.")
        updated.append({"hooks": [desired]})
        changed = True
    groups[:] = updated
    return changed


def configure_hook(client, project, installed_skill, legacy=None, enable=True, migrate=True, validate_only=False):
    config = hook_config(client, project)
    if config is None:
        return None
    if config.parent.is_symlink() or config.is_symlink():
        raise ValueError(f"Choose a regular configuration path: {config}")
    original = config.read_bytes() if config.exists() else None
    if not enable and original is None:
        return None
    settings = json.loads(original.decode("utf-8-sig")) if original is not None else {}
    if not isinstance(settings, dict) or not isinstance(settings.setdefault("hooks", {}), dict):
        raise ValueError(f"Expected a JSON object with a hooks object in {config}")
    groups = settings["hooks"].setdefault("UserPromptSubmit", [])
    if not isinstance(groups, list):
        raise ValueError(f"Expected a list of UserPromptSubmit hook groups in {config}")
    item = definition(client, installed_skill)
    changed = False
    if legacy is not None:
        script = Path(legacy).absolute() / "scripts" / "daily_hook.py"
        for group in groups[:]:
            if isinstance(group, dict) and isinstance(group.get("hooks"), list):
                hooks = group["hooks"]
                kept = [h for h in hooks if not old_command(h, script, standard_group=set(group) == {"hooks"})]
                if len(kept) != len(hooks):
                    # Move previously enabled hosts across without registering brand-new ones.
                    enable = migrate or enable
                    changed = True
                    if kept or set(group) != {"hooks"}:
                        group["hooks"] = kept
                    else:
                        groups.remove(group)
    if enable:
        changed = _register(groups, client, installed_skill, item) or changed
    if validate_only or not changed:
        return config
    config.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=config.parent, prefix=".persona-hook-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(settings, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        if config.is_symlink() or (config.read_bytes() if config.exists() else None) != original:
            raise ValueError(f"The host configuration changed while installing: {config}. Retry the installation.")
        if original is not None:
            os.chmod(name, stat.S_IMODE(config.stat().st_mode))
        os.replace(name, config)
    finally:
        Path(name).unlink(missing_ok=True)
    return config


def install_hook(client, project, installed_skill):
    return configure_hook(client, project, installed_skill)
