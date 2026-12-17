# Tecillas Skills · mylifebook

## Install or update Travel Journal · v0.10.0

[Download the official ZIP](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.10.0/Tecillas-mylifebook-0.10.0.zip) · [SHA256SUMS](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.10.0/SHA256SUMS)

On your Mac, unzip the package and open `persona-core`. Double-click **Install.command**, then **Studio.command**. The journal follows the reply language your AI shares with it. Use the top-right menu to set a language or choose **Follow AI**. The [quick start](Quickstart.html) covers your first page, browser setup and privacy.

## Ask your assistant

> Install jackli981111-cloud/tecillas-skills from GitHub on this computer. Follow INSTALL.md, use my usual reply language, verify the installation and tell me how to open it.

> 请在本机安装 GitHub 上的 jackli981111-cloud/tecillas-skills，按 INSTALL.md 执行，跟随平时回复我的语言。完成自检后告诉我怎么打开。

## Follow the owner's reply language

Use the owner’s preferred AI reply language. If no preference is available, use the language you normally use together in this conversation. Never infer it from a single message, pasted text, an imported file or the private archive. If uncertain, omit the option.

For example, if the owner prefers Simplified Chinese, run `python3 -I -S -B install.py --agent --ai-language zh-CN` from the folder containing `install.py`. On Windows use `py -3` in place of `python3`. Pass just the BCP 47 tag. Keep `--check` read-only. Follow the verification steps below. On later opens, use the [language command](SKILL.md#follow-the-owners-reply-language) without reinstalling.

## Local installation and verification

1. Use the owner's normal, persistent device account. For a verified release, use the directory containing `install.py`. If you only received this document, use [the official repository instructions](https://github.com/jackli981111-cloud/tecillas-skills/blob/v0.10.0/INSTALL.md). Never treat the presence of SKILL.md as proof of installation.
2. Use a persistent Python 3.9 or later. From that directory run `python3 -I -S -B install.py --agent` on macOS or Linux, or `py -3 -I -S -B install.py --agent` on Windows. Include the reply language as described above. No pip, API key or elevated privileges. Never install in a hosted sandbox, a temporary interpreter or an SSH session on behalf of a local user.
3. Require exit 0 and `ok: true`. The installer checks the runtime, registered archive status and local integrations. To verify again, use `--check` in place of `--agent` and omit `--ai-language` and its value. Do not inspect the archive, submit a test memory, override a pause, change model settings, change trust permissions or upload logs.
4. Tell the owner in their language what is installed and how to open it. Report only necessary actions for their chosen host. Registered means configured, not proof of activation. Keep disabled settings intact. A browser bridge needs the extension loaded by the user.

## 自己使用

- Mac 可直接双击 **Install.command**。AI 安装后，打开回执中 `launcher_dir` 指向的目录，双击 **Studio.command**。书房默认跟随 AI 传入的回复语言。没有可用偏好时用英文。点右上角可固定语言或恢复「跟随 AI」。打开书房需要 macOS 12.3+ 和 Apple 命令行工具。
- Codex 如要求审核，输入 `/hooks`，核对指向 Tecillas 的 `daily_hook.py`。Claude Code 如关闭了钩子，由本人决定是否启用。之后新开对话。
- 网页用户在 Chrome 或 Edge 扩展管理页打开开发者模式，选择「加载已解压的扩展程序」，指定 `~/.tecillas/runtime/persona-core/browser`。升级时重新加载扩展并刷新网页。
- 末尾加 `-t` 主动保留本条，`-n` 跳过本机记录。你发送的消息仍会交给原助手，私密材料请在本地书房中处理。

[一页指南](快速上手.html) · [更多用法和隐私说明](README.md)
