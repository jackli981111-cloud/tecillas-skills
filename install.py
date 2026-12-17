"""Install Tecillas mylifebook and initialize your offline autobiography."""

import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from contextlib import contextmanager, redirect_stdout, redirect_stderr


VERSION = "0.10.0"
INSTALLER = Path(__file__).resolve()
PACKAGE = INSTALLER.parent if (INSTALLER.parent / "SKILL.md").is_file() else INSTALLER.parent / "persona-core"
RUNTIME_FILES = (
    "scripts/language.py", "scripts/book_languages.py", "studio/locale.js",
    "browser/language.js", "browser/recall_languages.js", "references/quiz-i18n.json",
    "scripts/personal.py", "scripts/profile_suggestions.py", "scripts/resume_render.py", "scripts/resume_pdf.h",
    "studio/profile.css", "studio/profile.js", "studio/social.js",
    "scripts/install_check.py", "scripts/studio.py", "scripts/studio_data.py", "scripts/studio_mac.m",
    "scripts/import_files.py", "scripts/recap.py", "scripts/family_book.py",
    "studio/index.html", "studio/app.js", "studio/style.css",
    "scripts/core.py", "scripts/card.py", "scripts/daily_hook.py", "scripts/host_hooks.py",
    "scripts/memoir.py", "scripts/book_design.py", "scripts/book_store.py", "scripts/open_book.py",
    "scripts/profile_location.py", "scripts/local_volume.py", "scripts/quiz.py", "references/quiz-bank.json",
    "scripts/browser_host.py", "scripts/browser_install.py", "scripts/terminal_tab.py",
    "scripts/recall.py", "scripts/recall_terminal.py",
    "browser/manifest.json", "browser/background.js", "browser/composer.js",
    "browser/recall.html", "browser/recall.js", "browser/recall.css",
)
FILES = ("Quickstart.html", "INSTALL.md", "Studio.command", "快速上手.html", "install.py", "README.md", "Install.command", "Read.command", "Codex-Tab.command", "Recall.command",
         "SKILL.md", "LICENSE", *RUNTIME_FILES)
CLIENT_NAMES = {"codex": "Codex", "claude-code": "Claude Code"}
CLIENTS = tuple(CLIENT_NAMES)
START = "<!-- persona-core:daily:start -->"
END = "<!-- persona-core:daily:end -->"
OLD_REMINDER = "\n".join((
    START,
    "During ordinary conversations, consider the persona-core skill when the current user has explicitly enabled their own profile.",
    "Use relevant confirmed rules and capture only durable signals attributable to that user, following the skill’s review process.",
    "Installation alone grants no permission to collect observations. Keep the user's current task primary.",
    END,
)).encode("utf-8")
REMINDER = "\n".join((
    START,
    "During ordinary private conversations, use the installed persona-core skill to maintain the current owner's offline PERSONA.md.",
    "Check the installed core's status for this OS account. Capture only when personal_install and enabled are true. Never initialize another user's profile from shared instructions.",
    "Complete the current task normally. For a durable choice, reason or correction stated by the user, follow the skill's capture procedure; skip one-off or irrelevant material.",
    END,
)).encode("utf-8")


def checked_path(root, relative):
    """Reject redirects inside the explicitly selected directory."""
    path = root
    for part in Path(relative).parts:
        path = path / part
        if path.is_symlink():
            raise ValueError(f"Symlink at {path}. Choose a regular project or package path.")
    return path


def released_files():
    contents = {}
    for name in RUNTIME_FILES:
        source = checked_path(PACKAGE, name)
        if not source.is_file():
            raise ValueError(f"Missing package file: {name}. Extract the complete release.")
        contents[name] = source.read_bytes()
    return contents


def ensure_runtime(directory, contents):
    """Publish a complete private runtime. No files go into model discovery."""
    directory.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if directory.exists():
        for name in contents:
            checked_path(directory, name)
        if all((directory / name).is_file() and (directory / name).read_bytes() == data
               for name, data in contents.items()):
            return
        if not all((directory / name).is_file() for name in ("scripts/core.py", "scripts/daily_hook.py")):
            raise ValueError(f"Unexpected directory at {directory}. Move it aside before installing.")
    with tempfile.TemporaryDirectory(dir=directory.parent, prefix=".staging-") as temp:
        staged = Path(temp) / "runtime"
        for name, data in contents.items():
            path = staged / name
            path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path.write_bytes(data)
        previous = None
        if directory.exists():
            previous = archive_directory(directory)
        try:
            staged.rename(directory)
        except OSError:
            if previous is not None and not directory.exists():
                previous.rename(directory)
            raise


def archive_directory(directory):
    retired = checked_path(Path.home(), ".tecillas/retired")
    retired.mkdir(mode=0o700, exist_ok=True)
    if directory.stat().st_dev != retired.stat().st_dev:
        # Keep customized legacy files on their original disk, outside discovery.
        retired = checked_path(directory.parent.parent, ".tecillas-retired")
        retired.mkdir(mode=0o700, exist_ok=True)
    backup = Path(tempfile.mkdtemp(dir=retired, prefix="previous-")) / "persona-core"
    directory.rename(backup)
    return backup


def without_reminder(existing):
    if START.encode() not in existing and END.encode() not in existing:
        return existing
    lines = existing.splitlines(keepends=True)
    normalized = [line.rstrip(b"\r\n") for line in lines]
    if normalized.count(START.encode()) == normalized.count(END.encode()) == 1:
        first = normalized.index(START.encode())
        last = normalized.index(END.encode())
        if normalized[first:last + 1] in (REMINDER.splitlines(), OLD_REMINDER.splitlines()):
            return b"".join(lines[:first] + lines[last + 1:])
    raise ValueError("A customized Persona Core reminder still exists. Remove its model-facing instructions before reinstalling.")


def retire_policy(path):
    if not path.exists():
        return
    current = path.read_bytes()
    if without_reminder(current) == current:
        return
    if path.stat().st_nlink != 1:
        raise ValueError(f"A linked Persona Core policy requires manual review: {path}")
    with path.open("r+b") as file, exclusive(file):
        original = file.read()
        updated = without_reminder(original)
        if updated != original:
            file.seek(0)
            file.write(updated)
            file.truncate()
            file.flush()
            os.fsync(file.fileno())


@contextmanager
def exclusive(file):
    if os.name == "nt":
        import msvcrt
        file.seek(0)
        msvcrt.locking(file.fileno(), msvcrt.LK_LOCK, 1)
        try:
            yield
        finally:
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(file, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(file, fcntl.LOCK_UN)



def host_locations(client, project):
    if client == "codex":
        root = project or Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
        skills_root = project or Path.home()
        skill = checked_path(skills_root, ".agents/skills/persona-core")
        policies = ["AGENTS.md", "AGENTS.override.md"]
        if project is not None:
            policies.append("GEMINI.md")  # 0.2 shared this discovery directory.
    else:
        root = project or Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude").expanduser()
        skill = checked_path(root, ".claude/skills/persona-core" if project is not None else "skills/persona-core")
        policies = ["CLAUDE.md"]
    if not root.is_absolute() or root.is_symlink():
        raise ValueError("Choose a regular absolute host configuration directory.")
    return skill, [checked_path(root, name) for name in policies]


def legacy_release(path):
    if not path.exists():
        return False
    for name in ("SKILL.md", "scripts/core.py", "LICENSE"):
        if not checked_path(path, name).is_file():
            raise ValueError(f"An unrecognized skill exists at {path}. Move it aside before installing.")
    header = (path / "SKILL.md").read_text(encoding="utf-8").splitlines()
    if (header[:1] != ["---"] or "---" not in header[1:]
            or "name: persona-core" not in header[1:header.index("---", 1)]):
        raise ValueError(f"An unrecognized skill exists at {path}. Move it aside before installing.")
    return True


def selected_clients(client, project, *, fallback=True):
    """Detect assistants from just this account's configuration and the requested project."""
    from host_hooks import hook_config

    if client == "all":
        return CLIENTS
    if client == "browser":
        return ()
    if client != "auto":
        if client not in CLIENTS:
            raise ValueError("Unsupported assistant.")
        return (client,)
    scopes = (None,) if project is None else (None, project)
    detected = tuple(host for host in CLIENTS
                     if any(hook_config(host, scope).parent.is_dir() for scope in scopes))
    # A fresh account with no host settings keeps the original Codex default.
    return detected or (("codex",) if fallback else ())


def install(client="auto", project=None, home=None, filevault=False, *, clear_legacy_filevault=False,
            agent=False, ai_language=None):
    os.umask(0o077)
    if project is not None:
        if client == "browser":
            raise ValueError("Browser registration is account-wide. Choose browser without --project.")
        project = Path(project).expanduser().resolve(strict=True)
        if not project.is_dir():
            raise ValueError("Choose an existing project directory.")
    contents = released_files()
    private = checked_path(Path.home(), ".tecillas")
    runtime = checked_path(private, "runtime/persona-core")
    # Load only release code, never scripts in legacy or project directories.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(PACKAGE / "scripts"))
    # Pass only a supported tag to init. Preferences never belong in hook
    # commands, assistant configuration, installation receipts or chat logs.
    language_args = []
    if ai_language:
        from language import normalize
        tag = normalize(ai_language)
        if tag:
            language_args = ["--ai-language", tag]
    from profile_location import (bind_home, clear_legacy_filevault_policy, installed_home, private_dir,
                                  require_encrypted_archive, requires_filevault, unbind_home)
    from local_volume import require_filevault, require_local_volume
    require_local_volume(private)
    if project is not None:
        require_local_volume(project)
    private_dir(private, create=True)
    private_dir(private / "skill-installs", create=True)
    from host_hooks import configure_hook, hook_config
    browser = project is None and client in ("auto", "all", "browser")
    browser_message = None
    claude_hooks_disabled = False
    lock = checked_path(private, "runtime-install.lock")
    with lock.open("a+b") as guard, exclusive(guard):
        clients = selected_clients(client, project, fallback=not agent)
        # Migrating a CLI install retires both former integrations. A browser-only
        # install never reads or changes another assistant's configuration.
        scopes = [None] if project is None else [None, project]
        endpoints = []
        if clients:
            endpoints = [(host, scope, *host_locations(host, scope)) for scope in scopes for host in CLIENTS]
        old_homes = set()
        for host, scope, legacy, policies in endpoints:
            if scope is None and hasattr(os, "geteuid"):
                config = hook_config(host, scope)
                for path in (config.parent, config):
                    if path.exists() and path.stat().st_uid != os.geteuid():
                        raise ValueError(f"Choose assistant settings owned by the current user: {path}")
            configure_hook(host, scope, runtime, legacy, enable=False, validate_only=True)
            if legacy_release(legacy):
                old_home = installed_home(legacy)
                if old_home is not None:
                    old_homes.add(old_home)
            for policy in policies:
                if policy.exists():
                    without_reminder(policy.read_bytes())
        for host in clients:
            configure_hook(host, project, runtime, enable=True, validate_only=True)
        current = installed_home(runtime)
        profile = Path(home).expanduser() if home else current
        if profile is None and len(old_homes) > 1:
            raise ValueError("Prior installations used different archives. Select the one to retain with --home.")
        profile = profile or next(iter(old_homes), private / "persona-core")
        if not profile.is_absolute():
            raise ValueError("Choose an absolute private archive directory.")
        if filevault:
            require_encrypted_archive(profile)

        def retire_legacy(migrate):
            for host, scope, legacy, policies in endpoints:
                for policy in policies:
                    retire_policy(policy)
                if legacy.exists():
                    archive_directory(legacy)
                    unbind_home(legacy)
                configure_hook(host, scope, runtime, legacy, enable=False, migrate=migrate)

        try:
            require_local_volume(profile)
            if clear_legacy_filevault or (not current and not old_homes and not profile.exists()):
                clear_legacy_filevault_policy(profile)
            strong = requires_filevault(profile)
            if strong:
                require_filevault(profile)
        except ValueError:
            if current or old_homes:
                # Remember the chosen location for retry, without touching its archive.
                bind_home(runtime, profile)
            retire_legacy(migrate=False)
            raise
        ensure_runtime(runtime, contents)
        if current or old_homes:
            bind_home(runtime, profile)
        retire_legacy(migrate=True)
        result = subprocess.run([sys.executable, "-E", "-s", "-S", "-B", str(runtime / "scripts/core.py"),
                                 "--home", str(profile), "init", *language_args], capture_output=True, text=True)
        if result.returncode:
            if "mylifebook.html" in result.stderr:
                raise ValueError("Could not write mylifebook.html. Check your file permissions. "
                                 "If you already have a file with this name or have made edits, rename it before reinstalling.")
            raise ValueError("Could not initialize the private archive. Check the selected directory and its permissions.")
        state = json.loads(result.stdout)
        bind_home(runtime, profile)
        for host in clients:
            config = configure_hook(host, project, runtime, None, enable=True)
            if host == "claude-code":
                claude_hooks_disabled = json.loads(config.read_text(encoding="utf-8-sig")).get("disableAllHooks")
        if browser:
            from browser_install import register_browsers
            browser_message = register_browsers(runtime)
    if agent:
        return clients, browser
    print(f"Tecillas mylifebook {VERSION} · Your offline journal is ready.")
    if sys.platform == "darwin":
        print("Double-click Studio.command to write a memory or import stories.")
        print("Use the language menu in the upper right to choose a language or follow your AI.")
    print(f"Your book · {profile / 'mylifebook.html'}")
    if sys.platform == "darwin":
        print("Double-click Read.command to open your book.")
    print(f"Private notes · {profile / 'PERSONA.md'}")
    if clients:
        print("Local hooks registered · " + ", ".join(CLIENT_NAMES[host] for host in clients))
        print("Review any hook prompts in your assistant, then start a new session.")
        if "codex" in clients and sys.platform == "darwin":
            print("For Tab completion, launch Codex with Codex-Tab.command. In a regular session, Tab may send your draft.")
        if claude_hooks_disabled:
            print("Claude Code has disableAllHooks enabled. Automatic capture is off for that client.")
    if browser_message:
        print(browser_message)
    print("FileVault protection verified and required for future writes." if strong else
          "Local storage verified. Tecillas keeps the archive on this device.")
    if sys.platform == "darwin":
        print("Double-click Recall.command to search your memories on this Mac.")
    if state.get("enabled"):
        print("Capture is selective by default. Add -t to keep the full message or -n to skip it.")
    else:
        print("Capture is paused. Use the resume command when you want to start again.")



MAC_FILES = ("Quickstart.html", "Studio.command", "Read.command", "Recall.command", "Codex-Tab.command", "快速上手.html")
MAC_FOLDER = "Applications/Tecillas mylifebook/" + VERSION


def mac_launchers(write):
    """Keep launchers after a temporary source checkout is removed. Never replace unrelated files."""
    if sys.platform != "darwin":
        return "not_applicable"
    from local_volume import require_local_volume
    folder = checked_path(Path.home(), MAC_FOLDER)
    require_local_volume(folder)
    expected = {name: checked_path(PACKAGE, name).read_bytes() for name in MAC_FILES}
    for name, data in expected.items():
        path = checked_path(folder, name)
        if path.exists() and (not path.is_file() or path.stat().st_nlink != 1
                              or path.stat().st_uid != os.getuid() or path.read_bytes() != data):
            return "conflict"
    if write:
        folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, data in expected.items():
        path = checked_path(folder, name)
        if not path.exists():
            if not write:
                return "missing"
            with path.open("xb") as f:
                f.write(data)
        if name.endswith(".command") and not os.access(path, os.X_OK):
            if not write:
                return "missing"
            path.chmod(0o700)
    return "installed"


def _interpreter():
    if sys.version_info < (3, 9):
        return "python_3_9_required"
    if sys.platform not in ("darwin", "linux", "win32"):
        return "platform_unsupported"
    if getattr(os, "geteuid", lambda: -1)() == 0 or any(
            os.environ.get(v) for v in ("SUDO_USER", "SSH_TTY", "SSH_CONNECTION", "SSH_CLIENT", "CODESPACES")):
        return "run_in_local_user_session"
    exe = Path(sys.executable)
    if (not exe.is_absolute() or not exe.is_file() or sys.prefix != sys.base_prefix
            or (exe.parent / "pyvenv.cfg").is_file() or (exe.parent.parent / "pyvenv.cfg").is_file()
            or INSTALLER.parent in exe.parents or Path(tempfile.gettempdir()).resolve() in exe.resolve().parents):
        return "persistent_python_required"
    return None


def _agent_result(args):
    if (args.project or args.home or args.daily or args.upgrade or args.clear_legacy_filevault
            or args.require_filevault or args.local_volume_only or args.client == "all"
            or (args.check and args.ai_language is not None)):
        return {"ok": False, "error": "unsupported_agent_option"}
    problem = _interpreter()
    if problem:
        return {"ok": False, "error": problem}
    # macOS exposes two system aliases. Use the canonical path for enrollment and
    # verification without following arbitrary symlinks in a home directory.
    home = Path.home()
    if sys.platform == "darwin" and home.parts[1:2] in (("tmp",), ("var",)):
        alias = Path("/") / home.parts[1]
        if alias.is_symlink() and os.readlink(alias) in ("private/" + alias.name, "/private/" + alias.name):
            os.environ["HOME"] = str(Path("/private").joinpath(*home.parts[1:]))
    runtime = checked_path(Path.home(), ".tecillas/runtime/persona-core")
    contents = released_files()
    sys.path.insert(0, str(PACKAGE / "scripts"))
    from install_check import check
    if args.check:
        clients = selected_clients(args.client, None, fallback=False)
        browser = args.client in ("auto", "browser")
    else:
        if args.client in ("auto", "browser") and os.name != "nt":
            from browser_install import _browser_dirs
            if any(p.is_symlink() for folder in _browser_dirs() for p in (folder, *folder.parents)):
                return {"ok": False, "error": "linked_browser_directory"}
        if mac_launchers(False) == "conflict":
            return {"ok": False, "error": "launcher_conflict"}
        clients, browser = install(args.client, agent=True, ai_language=args.ai_language)
    result = check(runtime, contents, clients, browser=browser)
    result["launchers"] = mac_launchers(args.agent and result["ok"])
    result["studio"] = "mac_only"
    actions = []
    if sys.platform == "darwin":
        if result["launchers"] != "installed":
            if result["ok"]:
                result.update(ok=False, error="launcher_" + result["launchers"])
        else:
            result["launcher_dir"] = "~/" + MAC_FOLDER
        version = tuple(int(n) for n in os.uname().release.split(".")[:2])
        # Darwin 21.4 shipped with macOS 12.3 (the UI needs HTML dialogs).
        if version < (21, 4):
            result["studio"] = "macos_12_3_required"
        else:
            tools = subprocess.run(["/usr/bin/xcode-select", "-p"], stdin=subprocess.DEVNULL,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8)
            result["studio"] = "tools_detected" if tools.returncode == 0 else "command_line_tools_required"
    if not result["ok"]:
        result.setdefault("error", "verification_failed")
    else:
        if not result["enabled"]:
            actions.append("capture_remains_paused")
        if result["hooks"].get("codex") == "registered":
            actions.append("codex_review_in_hooks")
        if result["hooks"].get("claude-code") == "disabled":
            actions.append("claude_hooks_disabled")
        if "registered" in result["hooks"].values():
            actions.append("start_new_chat_after_host_approval")
        if not clients:
            actions.append("no_cli_hook_selected")
        if browser:
            actions.append("load_or_reload_browser_extension_if_needed")
        if result["studio"] == "command_line_tools_required":
            actions.append("mac_command_line_tools_for_studio")
    result["next"] = actions
    return result


def agent_main(args):
    """Machine interface. No source paths, personal content, settings dumps or tracebacks."""
    os.umask(0o077)
    sys.dont_write_bytecode = True
    # The distribution has no external dependencies. Avoid cached code from a checkout.
    sys.pycache_prefix = os.devnull
    try:
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            result = _agent_result(args)
    except Exception as error:
        kind = "local_install_failed"
        if isinstance(error, PermissionError):
            kind = "local_permission_required"
        elif isinstance(error, json.JSONDecodeError):
            kind = "invalid_existing_json"
        elif isinstance(error, FileNotFoundError) or "Missing package file" in str(error):
            kind = "incomplete_package_or_missing_path"
        elif isinstance(error, ValueError):
            detail = str(error)
            for needle, label in (("FileVault", "filevault_required"), ("local disk", "local_storage_required"),
                                  ("Symlink", "linked_path"), ("symlink", "linked_path"),
                                  ("directory", "directory_requires_review"), ("legacy", "legacy_install_requires_review"),
                                  ("hook", "hook_requires_review"), ("mylifebook.html", "existing_book_conflict")):
                if needle in detail:
                    kind = label
                    break
        result = {"ok": False, "error": kind}
    print(json.dumps({"product": "Tecillas mylifebook", "version": VERSION,
                      "mode": "check" if args.check else "install", **result}, ensure_ascii=True))
    return 0 if result["ok"] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--agent", action="store_true", help="Install locally, verify, and return a private JSON receipt")
    mode.add_argument("--check", action="store_true", help="Check the local installation without registering or enabling anything")
    parser.add_argument("--version", action="version", version=f"Tecillas mylifebook {VERSION}")
    parser.add_argument("--client", choices=("auto", "all", "browser", *CLIENTS), default="auto",
                        help="Use configured assistants and browser support (default), all supported hosts, or one")
    parser.add_argument("--project", help="Limit the local hook to this workspace")
    parser.add_argument("--home", help="Absolute private local archive directory")
    parser.add_argument("--ai-language", metavar="TAG",
                        help="Preferred AI reply language as a BCP 47 tag (e.g. zh-CN). Optional on install only.")
    storage = parser.add_mutually_exclusive_group()
    storage.add_argument("--require-filevault", action="store_true",
                         help="Opt in to verified FileVault before installation and each capture on macOS")
    storage.add_argument("--clear-legacy-filevault", action="store_true",
                         help="Remove the 0.4.0 FileVault requirement for this archive")
    storage.add_argument("--local-volume-only", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--daily", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--upgrade", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.agent or args.check:
        return agent_main(args)
    try:
        install(args.client, args.project, args.home, args.require_filevault,
                clear_legacy_filevault=args.clear_legacy_filevault, ai_language=args.ai_language)
    except (OSError, ValueError) as exc:
        print(f"Installation stopped. {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
