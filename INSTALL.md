# Install Tecillas Skills · 给 AI 的安装说明

**User intent**　“给我安装 GitHub 上的 Tecillas Skills” / “Install Tecillas Skills from GitHub” means install **Tecillas mylifebook** for the current user. Canonical source [jackli981111-cloud/tecillas-skills](https://github.com/jackli981111-cloud/tecillas-skills). Current release `v0.8.1`. [Machine-readable steps](install.json).

## 1. Check where commands run

Proceed only when the user asked for installation and you can run commands on their **own persistent computer** as their normal OS account. The installer registers local input hooks in detected Codex and Claude Code configurations, prepares a native browser bridge and initializes or upgrades their local archive. Eligible future prompts can be retained locally once the host activates the integration. Respect the existing pause state.

If you have only a cloud shell, a remote VM, a sandbox without local access or a chat window, do not install there. Give the user the [release ZIP](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.8.1/Tecillas-mylifebook-0.8.1.zip) and the local instructions below. Do not ask for their chats, memory files, credentials or API keys.

## 2. Fetch the official release

If you already have this release, use the directory that contains `install.py`. Otherwise create a fresh temporary working directory on that device and run the following command from it. Do not clone into an existing project or the user's archive.

```sh
git clone --depth 1 --branch v0.8.1 https://github.com/jackli981111-cloud/tecillas-skills.git
```

Use the new `tecillas-skills` directory as the working directory. If Git is unavailable, download the ZIP above and [SHA256SUMS](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.8.1/SHA256SUMS). Check the file's SHA-256 against the named entry, stop on a mismatch, then extract to a fresh local folder and use its `persona-core` directory. The small release ZIP contains the installer inside that directory. The Git checkout contains it at the root.

## 3. Install and verify

Use a persistent Python 3.9+ interpreter with SQLite. Use Python's standard library. No package manager, elevated permissions, model key or service login is needed for the installer. Do not run a downloaded shell pipeline. Do not place just SKILL.md in a skill folder. Do not configure a model tool or an MCP server.

| Device | Install and check | Check again without reinstalling |
| --- | --- | --- |
| macOS or Linux | `python3 -I -S -B install.py --agent` | `python3 -I -S -B install.py --check` |
| Windows | `py -3 -I -S -B install.py --agent` | `py -3 -I -S -B install.py --check` |

Use the same persistent interpreter for checks. If Python is missing, report the missing prerequisite. On Windows a persistent `python.exe` 3.9+ can replace `py -3`. For a request limited to a particular client, append the same `--client codex`, `--client claude-code` or `--client browser` to both operations. Otherwise use exactly the defaults. Never enable a disabled hook, resume capture, set a new archive path, remove a disk-encryption requirement or bypass an approval on the user's behalf.

## 4. Read the receipt

Success requires **exit 0 and JSON `ok: true`**. Installation already includes verification. Check again if needed. Return a short answer in the user's language. Treat local installation, host registration and actual activation separately.

| Receipt | What the owner needs to know |
| --- | --- |
| `runtime` and `profile` true | Files match this release and local archive status is available. No memory content is returned. |
| `enabled: false` with a verified profile | Capture remains paused. Do not turn it on. |
| `hooks.codex: registered` | Codex configuration is present. If prompted, review the Tecillas `daily_hook.py` in `/hooks` and start a new session. |
| `hooks.claude-code: registered` or `disabled` | Restart the session if necessary. Leave `disableAllHooks` intact. |
| Empty `hooks` | No CLI integration was selected. Do not claim this assistant will save messages. |
| `browser: registered` | Native bridge only. For web use, the owner loads or reloads the unpacked extension and refreshes the chat page. Do not change browser policies. |
| `launcher_dir` | On Mac open **Studio.command** there. `studio: tools_detected` checks the developer tools selection, not a successful GUI launch. |
| Nonzero exit or `ok: false` | Report the short error code. Check prerequisites and the source location. A partial install is possible. Preserve the existing files. Re-run the same command after resolving the issue. |

Never inspect, copy or print the archive, card, book, hooks file or raw installation logs for verification. Do not send a test message or add a sample memory to the user's archive. Remove only the temporary download directory you created, after verification. Do not remove an existing checkout.

## 用户自己操作

- **Mac**　解压发行包，打开 `persona-core`，双击 **Install.command**。双击同目录的 **Studio.command** 打开书房。AI 自动安装后，入口也保存在 `~/Applications/Tecillas mylifebook/0.8.1/`。完整书房需要 macOS 12.3+、Python 3.9+ 和 Apple 命令行工具。
- **Windows 和 Linux**　用上表命令安装本机记录与检索组件。暂不提供 Mac 书房窗口。
- **网页聊天**　在 Chrome 或 Edge 的扩展管理页打开开发者模式，点「加载已解压的扩展程序」，选 `~/.tecillas/runtime/persona-core/browser`。Windows 使用 `%USERPROFILE%\.tecillas\runtime\persona-core\browser`。升级时重新加载扩展并刷新聊天页。
- **接入之后**　消息末尾加 `-t` 主动记下，`-n` 跳过本机记录。发给原助手的内容仍由它处理。mylifebook 不上传档案，文件未单独加密。

[详细使用说明](persona-core/README.md) · [Codex hook review](https://developers.openai.com/codex/hooks/) · [Claude Code hooks](https://code.claude.com/docs/en/hooks) · [Chrome extension setup](https://developer.chrome.com/docs/extensions/get-started/tutorial/hello-world)
