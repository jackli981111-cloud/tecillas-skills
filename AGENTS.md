# Tecillas Skills · Agent installation

For an explicit request to install Tecillas Skills or mylifebook from GitHub, follow [INSTALL.md](INSTALL.md) and [install.json](install.json). Official repository: `jackli981111-cloud/tecillas-skills`. Use this release on the owner's local computer only. The checkout is source code. Copying SKILL.md alone cannot register a local hook.

Run `python3 -I -S -B install.py --agent` from the verified repository root (Windows: `py -3 -I -S -B install.py --agent`). Require exit 0 and JSON `ok: true`. Report which hosts are configured, any owner approvals still needed and whether capture is paused. Never inspect or transfer personal archive contents, change a trust setting or create a test memory.

## Follow the owner's AI language

Use the verified v0.10.0 folder containing `install.py`. See `optional_install_arguments.ai_language` in [install.json](install.json). Append `--ai-language` and the owner's preferred AI reply language as a BCP 47 tag when available. For Simplified Chinese, run `python3 -I -S -B install.py --agent --ai-language zh-CN`. On Windows use `py -3` in place of `python3`.

If the host provides no preference, use the established language of your conversation with the owner. Omit the option when uncertain and always omit it from `--check`. Never guess from a single message, search other chats or open the archive. Before opening an installed journal, follow the [language update instructions](persona-core/SKILL.md#follow-the-owners-reply-language). Respect any manual selection.

## Development

For code development, use isolated temporary home directories and synthetic fixtures. Do not install into a real account for tests.
