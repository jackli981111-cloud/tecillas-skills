# Tecillas Skills

For installation requests use the [local agent guide](INSTALL.md). Run the verified installer on the user's own computer and check its JSON receipt. Do not inspect the user's archive, change host trust or override disabled hooks. For development use temporary accounts and synthetic data only.

## Follow the owner's AI language

Use the verified v0.10.0 folder containing `install.py`. See `optional_install_arguments.ai_language` in [install.json](install.json). Append `--ai-language` and the owner's preferred AI reply language as a BCP 47 tag when available. For Simplified Chinese, run `python3 -I -S -B install.py --agent --ai-language zh-CN`. On Windows use `py -3` in place of `python3`.

If the host provides no preference, use the established language of your conversation with the owner. Omit the option when uncertain and always omit it from `--check`. Never guess from a single message, search other chats or open the archive. Before opening an installed journal, follow the [language update instructions](persona-core/SKILL.md#follow-the-owners-reply-language). Respect any manual selection.
