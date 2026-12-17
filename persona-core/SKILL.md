---
name: persona-core
description: Help users install Tecillas Skills (tecillas-skills, mylifebook), use the offline journal, import chats, revisit memories, create a family book, manage a profile or skills, export a social card or résumé, switch languages, or use -t, -n and Tab. 适用于安装 Tecillas Skills、离线自传、旅行手帐、导入资料、回顾、交友卡片与简历。
metadata:
  version: "0.10.0"
---

# Tecillas mylifebook

Respond in the user's language. Help them use the app on their own device. Keep their archive out of the conversation.

## Install when requested

Read [INSTALL.md](INSTALL.md) first. The official repository is [jackli981111-cloud/tecillas-skills](https://github.com/jackli981111-cloud/tecillas-skills). Use the verified [Travel Journal v0.10.0 release](https://github.com/jackli981111-cloud/tecillas-skills/releases/tag/v0.10.0). If all you have is a cloud environment, provide local instructions and the appropriate download link.

On the owner's persistent computer, work from the verified folder containing `install.py`. Run `python3 -I -S -B install.py --agent` or, on Windows, `py -3 -I -S -B install.py --agent`. Report success only after exit code 0 and JSON `ok: true`. Explain registration, activation, pause status and any required host review separately. The installer handles hooks and the browser bridge. Copying this document alone cannot register hooks or enable Tab completion.

Never verify by reading an archive, sending a test message, changing model settings, overriding trust settings, enabling a disabled hook or resuming capture. Do not ask for chats, personal files or credentials.

## Follow the owner's reply language

Use the language the owner has selected for AI replies. If no preference is available, use the language of your ongoing conversation with them. Ignore isolated messages in another language, translations, quotations, imported material and one-off writing tasks. Never read the archive, inspect other chats or scan settings to guess a language. When uncertain, leave the preference alone.

- During installation, append `--ai-language TAG` to the `--agent` command. For example, `python3 -I -S -B install.py --agent --ai-language zh-CN` sets Simplified Chinese as the AI preference. Pass only the BCP 47 tag. Omit the option for `--check`.
- When the owner asks you to open Studio or their book on an existing installation, you can update the AI preference first. Run `python3 -I -S -B "$HOME/.tecillas/runtime/persona-core/scripts/core.py" ai-language zh-CN`, substituting the appropriate tag. On Windows use `py -3 -I -S -B "$HOME/.tecillas/runtime/persona-core/scripts/core.py" ai-language zh-CN` in PowerShell. This step needs no reinstallation. Do not run it on every message.
- An explicit language choice in Studio takes priority. Only the owner can restore **Follow AI** using the language menu. The fallback for a new journal is English. Never rewrite the owner’s words to change the interface language.

## Help the owner use Studio

- Start with the [English quick start](Quickstart.html) or [中文快速上手](快速上手.html). On a Mac, open **Studio.command**. The language menu is in the upper right. Some text falls back to English. Changing the interface language preserves the user's writing.
- Help the owner write a memory, select their own passages from an export, review a timeline, compare decisions or answer an optional question. Direct them to handle private material inside Studio. For a family book, have them review every selection and attachment. Masking can miss identifying details.
- Open **Read.command** on Mac or the locally generated `mylifebook.html` to read a first-person book arranged by topic. The owner can set a title and byline. The default cover is anonymous. The private `PERSONA.md` file may include material omitted from the book.
- For a social card or résumé, direct the owner to **Profile** and the skills list. Have them select, preview, confirm and save the fields for that copy. Social cards support PNG and text. Résumés support PDF, Word, offline HTML and text. Never infer proficiency or years of experience, send a card, publish a profile or submit an application.

## Chat and recall

Automatic capture filters some statements locally. Lowercase ` -t` keeps the full message body and ` -n` skips it. If both apply, `-n` wins. Neither tag resumes paused capture. Handle the user's actual request as usual. The tags do not ask the assistant to invoke memory tools, confirm storage or change settings.

On supported sites or in **Codex-Tab.command**, Tab at the end of a draft can append ` -t`. In a regular Codex terminal, Tab may send the draft. Suggest typing the tag manually there.

To search, have the owner open the browser extension or **Recall.command**. Alternatively, where supported, type `-r` alone and press Tab. Wait for the separate local recall window before entering the query. Sending `-r` as a chat message does not start recall. Only retained material can be found.

## Privacy

mylifebook does not call a model, upload the archive or inject it into chats. The original assistant still receives what the owner sends. Files are readable locally and have no separate encryption. Other apps, extensions and backups have their own privacy behavior.

Use the [guide](README.md) to explain how the owner can review, pause or delete records on their device. Do not inspect, request, search, upload or attach their archive, run private management commands for them, or place their records in model context.
