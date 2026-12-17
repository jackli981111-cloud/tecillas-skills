# Tecillas Skills · mylifebook

[Quick start](persona-core/Quickstart.html) · [User guide](persona-core/README.md) · [中文](#中文) · [Agent installation](INSTALL.md)

**Turn the stories you tell your AI into a book you can read offline.** Keep the messages you choose, revisit a decision in your own words, or pick a few stories to share with family. You can use the Mac app on its own, too.

## Travel Journal · v0.10.0

[Download the ZIP](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.10.0/Tecillas-mylifebook-0.10.0.zip) · [Checksums](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.10.0/SHA256SUMS) · [Release notes](https://github.com/jackli981111-cloud/tecillas-skills/releases/tag/v0.10.0)

![Travel Journal with a fictional memory, a date stamp, and controls to browse the book](docs/travel-journal.png)

Installing this version updates the local app and keeps your existing archive and pause setting.

1. On a Mac, extract the ZIP. Inside `persona-core`, double-click **Install.command**, then **Studio.command**. Studio requires macOS 12.3 or later, Python 3.9 or later and Apple Command Line Tools.
2. By default, the journal follows the reply language your AI shares with it. Without a supported preference, it opens in English. The menu in the upper right lets you choose one of 20 languages or return to **Follow AI**. Your entries stay in your own words.
3. Write a memory or import a saved chat or document. Review the passages you want to keep. Open **Read.command** to see your book.

Open **Profile** to add your details. Under **Menu**, choose **Social card** to introduce yourself or **Résumé** to apply for a job. Pick the fields, check the preview and save a copy.

During installation, your assistant can pass a language code such as `zh-CN`. It never needs to open your archive or send your writing to choose a language. Some controls and help text fall back to English.

## Install the public release

Send this request to an assistant that can run commands on your computer.

> Install Tecillas Skills from https://github.com/jackli981111-cloud/tecillas-skills on this computer. Follow INSTALL.md, use my usual reply language, verify the installation and tell me which steps still need my approval.

The installer can register local hooks for configured Codex and Claude Code clients. Review any prompts and start a new session. Chrome and Edge also require you to load the extension. On Windows and Linux, the local capture and recall tools work without the Mac app.

## What stays private

mylifebook uses local rules to select memories. It makes no model calls and sends no archive content or usage data to Tecillas. Files are readable on your device and have no separate encryption.

In a connected chat, add ` -t` to keep the full message or ` -n` to skip local capture. **Your assistant still receives the message.** For private material, import directly in Studio.

## 中文

**照常和 AI 聊天，把愿意留下的经历慢慢编成一本离线自传。** 你可以回到当时的原话，找出两次做选择的理由，或把和一个人的故事编成小书。无需注册，mylifebook 不调用模型、不上传档案、不收集使用统计。

**想认识新朋友或投一份简历？** 在 Mac 书房里填一张「我的信息卡」，再去「技能清单」记下会做的事。交友时发一张 PNG，求职时按岗位挑选项目，导出 PDF 或可编辑的 Word。每次都先预览，由你决定给谁看。

## 旅行手帐 · v0.10.0

升级沿用本机档案和暂停设置。书房、自传和家庭小书都采用旅行手帐风格。点「目录」查看全部功能。

默认跟随 AI 提供的回复语言。右上角可以固定使用 20 种语言之一，也能随时切回「跟随 AI」。没有可用偏好时，新档案使用英文。部分提示仍显示英文。切换语言不会改写原文、自定义书名或姓名。

## 安装 GitHub 上的正式版

> 给我安装 GitHub 上的 Tecillas Skills。

同名项目可能让助手找错。复制这句能直接指定官方来源。

> 请在我的电脑上安装 https://github.com/jackli981111-cloud/tecillas-skills ，按 INSTALL.md 执行，跟随平常回复我的语言，完成自检，告诉我还需要确认什么。

[AI 自动安装说明](INSTALL.md) · [下载 0.10.0](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.10.0/Tecillas-mylifebook-0.10.0.zip) · [校验和](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.10.0/SHA256SUMS) · [详细指南](persona-core/README.md)

**For AI agents**　Install Tecillas Skills from this official release only when the owner requests it and you have their local computer's shell. Follow [INSTALL.md](INSTALL.md) or [install.json](install.json). Use `python3 -I -S -B install.py --agent` at the repository root. On Windows use `py -3 -I -S -B install.py --agent`. When known, pass the owner’s preferred reply language with `--ai-language TAG` during installation. Verify exit code 0 and JSON `ok: true`. Treat host approval and browser activation separately. Never read personal memories for verification.

## 哪些步骤自动完成

| 你在用什么 | 能自动完成 | 你可能需要做 |
| --- | --- | --- |
| 能在你电脑上运行命令的 AI | 下载、安装本机程序、初始化或升级档案、自检 | 按系统要求允许写入 |
| 已配置的 Codex、Claude Code | 注册本机消息钩子，保留已有设置和暂停状态 | 审核新增钩子，开新会话 |
| Chrome、Edge 里的网页聊天 | 安装浏览器的本机连接程序 | 在扩展页加载一次扩展，升级时重新加载 |
| 只能在云端运行的助手 | 给出官方下载入口和步骤 | 在自己的设备上安装 |

基础组件需要 Python 3.9+。图形书房目前仅支持 Mac。正式版由 AI 自动安装后，在 Finder 按 ⇧⌘G，粘贴 `~/Applications/Tecillas mylifebook/0.10.0`，双击 **Studio.command**。你发出的内容仍由原来的助手处理。档案在本机可读，未单独加密。

## [一分钟看懂用法](persona-core/快速上手.html)

1. 在 Mac 上解压 0.10.0 安装包，打开 `persona-core`，双击 **Install.command** 安装或升级，再双击 **Studio.command**。书房需要 macOS 12.3+、Python 3.9+ 和 Apple 命令行工具。
2. 写一句往事或点击「导入资料」。先看这段话会编成哪一页，再决定是否留下。双击 **Read.command** 可以读完整自传。
3. 去「我的变化」对照过去的两次选择，补上自己当时的理由。去「身边的人」选一个人，把共同的回忆编成一本小书。选文和附件由本人核对后另存。
4. 打开「我的信息卡」分别填交友和求职资料。在「交友卡片」或「我的简历」勾选内容，预览后另存。[查看具体步骤](persona-core/README.md#做交友卡片和简历)

想在日常聊天中积累故事，Codex 和 Claude Code 用户按提示启用钩子并新开会话。使用网页聊天时，按[随包指南](persona-core/README.md)加载扩展。没有接入助手时，也能在书房单独使用。

不加标记时，程序自动筛选一部分明确自述。末尾加 ` -t` 留下整条正文，` -n` 跳过本条。支持的输入框可按 **Tab** 补出 ` -t`。这些标记只影响本机记录，原助手仍能收到你发送的消息。

自传按主题挑选材料。私人底稿 `PERSONA.md` 和自传放在同一目录。简体中文的默认书名是《我的人生》，封面默认不署名。

想找一段没有入书的原话，可打开 **Recall.command** 或点击浏览器扩展图标。在适配的网页或 **Codex-Tab.command** 中，也可以单独输入 `-r`，按 **Tab**，等本机回顾窗口打开后再输入问题。

[安装、封面设置、记忆回顾与旧版升级](persona-core/README.md)

## Development · 开发与验证

档案处理使用 Python 标准库。Mac 书房在本机编译，使用系统 WebKit、PDFKit 和图像框架。浏览器扩展通过原生消息管道与本机程序连接。支持的入口及扩展方式见[接入说明](persona-core/references/Agent-Setup.md)。档案保存在共享工程之外，钩子不向宿主提供模型上下文或工具结果。

```sh
python3 -B -m unittest discover -s tests -v
node --test tests/browser*.cjs
python3 -B build_skill.py --output Tecillas-mylifebook-0.10.0.zip
```

验证使用临时用户目录和合成对话。发布包沿用 `persona-core/` 目录和技术标识，只包含安装器、本机运行所需的文件、说明与许可证。旧版的模型读卡工具和对外问答入口已退役。

[MIT License](LICENSE)
