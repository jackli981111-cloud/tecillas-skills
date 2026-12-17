# Tecillas Skills · mylifebook

给有本机操作权限的 AI 说一句话就能开始。

> 请安装 GitHub 上的 jackli981111-cloud/tecillas-skills，按 INSTALL.md 完成本机安装并自检。

**For an AI agent with the user's permission to install on their computer**

1. Use the owner's normal, persistent device account. If already in an official release folder, use the directory containing `install.py`. If you only received this document, use [the official repository instructions](https://github.com/jackli981111-cloud/tecillas-skills/blob/main/INSTALL.md). Never treat the presence of SKILL.md as proof of installation.
2. From that directory, with a persistent Python 3.9+ run `python3 -I -S -B install.py --agent` (Windows: `py -3 -I -S -B install.py --agent`). No pip, API key or elevated privileges. Never install in a hosted sandbox, a temporary interpreter or an SSH session on behalf of a local user.
3. Require exit 0 and `ok: true`. The installer checks the runtime, registered archive status and local integrations. To verify again, replace `--agent` with `--check`. Do not inspect the archive, submit a test memory, override a pause, change model settings, change trust permissions or upload logs.
4. Tell the owner in their language what is installed and how to open it. Report only necessary actions for their chosen host. Registered means configured, not proof of activation. Keep disabled settings intact. A browser bridge needs the extension loaded by the user.

## 自己使用

- Mac 可直接双击 **Install.command**。AI 安装后，打开个人文件夹下的 `Applications/Tecillas mylifebook/0.9.0`，双击 **Studio.command**。打开书房需要 macOS 12.3+ 和 Apple 命令行工具。
- Codex 如要求审核，输入 `/hooks`，核对指向 Tecillas 的 `daily_hook.py`。Claude Code 如关闭了钩子，由本人决定是否启用。之后新开对话。
- 网页用户在 Chrome 或 Edge 扩展管理页打开开发者模式，选择「加载已解压的扩展程序」，指定 `~/.tecillas/runtime/persona-core/browser`。升级时重新加载扩展并刷新网页。
- 末尾加 `-t` 主动保留本条，`-n` 跳过本机记录。你发送的消息仍会交给原助手，私密材料请在本地书房中处理。

[一页指南](快速上手.html) · [更多用法和隐私说明](README.md)
