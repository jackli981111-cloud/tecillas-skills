# Tecillas mylifebook · Travel Journal

[Quick start](Quickstart.html) · [Install on your computer](INSTALL.md) · [中文说明](#中文说明)

## Open Travel Journal

Unzip the [Travel Journal v0.10.0 package](https://github.com/jackli981111-cloud/tecillas-skills/releases/download/v0.10.0/Tecillas-mylifebook-0.10.0.zip) and open `persona-core`. On your Mac, double-click **Install.command**, then **Studio.command**. Upgrading keeps your existing archive and pause setting. After an assistant installs the app, open **Studio.command** in the folder shown in its receipt.

Your journal and book follow the reply language your AI shares during setup or when it opens your journal. The assistant can pass a language code without reading your archive. If it has no supported preference to share, a new journal opens in English.

Use the menu in the upper right to pick one of 20 languages. Your choice stays in effect until you select **Follow AI**. Save edits before switching. Your original messages, names and stories stay in their own language. Some labels fall back to English. On connected websites, the extension can pass the chat page language with a saved memory. Only the search popup falls back to the browser language. Refresh Studio to see changes from another window.

## Write, read and find a memory

- **My journal** opens to the latest entry. Write a few lines or use **Menu** to import chats and documents. Review your own words before saving. If you want a custom heading, put a short title on the first line and your story on the next.
- **Timeline** groups dated events by year. **People** brings together stories that mention the same person. A name can refer to more than one person. Check the tags before sharing.
- **Read.command** opens your autobiography. The book groups suitable passages by theme. Other entries stay in the private archive. Edit your book title and byline in settings.
- **Recall.command** opens a local search window. Try a few distinctive words or an entry number such as `#12`. Enter private queries in the search window itself.

## Connect a chat

Codex and Claude Code may ask you to review a new hook. Check that it points to the Tecillas `daily_hook.py` file, then start a new session. The browser extension has a separate setup step in the [quick start](Quickstart.html).

| Message ending | Local behavior |
| --- | --- |
| No tag | Selects some explicit statements about you. Coverage varies by language. |
| ` -t` | Keeps the full message without the tag. |
| ` -n` | Skips this message. Takes priority if both tags appear. |

Use lowercase tags with a preceding space. The assistant still receives what you send. In supported web chats and **Codex-Tab.command**, press Tab at the end to append ` -t`. In a regular Codex terminal, Tab may send your draft. To search, enter `-r` alone, press Tab and wait for the separate search window before typing your query.

## Make a copy for someone else

**Profile** keeps social details separate from job applications. Add a skill and an example of how you used it. Choose the heading language and select only the fields you want to share. Your writing stays in its original language. Review the preview before saving a postcard as a PNG or a résumé as a PDF, editable Word file, offline webpage or plain text.

To make a family book, open **Menu** and choose **Create a book**. Pick the stories, then review names, dates and attachments. Check for sensitive details even when text masking is enabled. Photos and recordings can identify people. You decide who receives each copy.

## Control your archive

mylifebook stores your archive locally, by default under `~/.tecillas/persona-core/`. The book is `mylifebook.html`. Keep the private notes in `PERSONA.md` on your computer. The files have no separate encryption. Check device access and backups.

Use settings to pause capture. You can still read and search while paused. Open an entry to edit or delete it. Deleting a memory does not remove existing exports, backups or details you already saved separately in your profile.

## 中文说明

**照常聊天，让自己的话慢慢写成一本书。** mylifebook 在本机把你讲过的经历、习惯和选择编成第一人称自传。工具本身不向任何人发送你的信息。

## 让 AI 安装 GitHub 正式版

给能在你电脑上执行命令的 AI 发这句话。

> 请在本机安装 GitHub 上的 jackli981111-cloud/tecillas-skills，按 INSTALL.md 完成安装和自检。

[AI 安装说明](INSTALL.md) · [官方仓库](https://github.com/jackli981111-cloud/tecillas-skills)

## [旅行手帐快速上手](快速上手.html)

1. 解压旅行手帐安装包后打开 `persona-core` 文件夹，双击 **Install.command** 安装或升级，再双击 **Studio.command** 打开书房。书房和自传默认跟随 AI 传入的回复语言。没有可用偏好时，新建档案使用英文。先保存编辑，再点右上角固定使用某种语言或恢复「跟随 AI」。已接入的聊天网页在保存回忆时可传入页面声明的语言，刷新书房即可看到变化。只有回顾弹窗会用浏览器语言兜底。语言切换不会改写原文，部分提示会回退到英文。Mac 书房需要 macOS 12.3+、Python 3.9+ 和 Apple 命令行工具，启动时会在本机编译。如缺少命令行工具，可在终端运行 `xcode-select --install`。
2. **写一句，先看看。** 首页输入「小时候每逢下雨，爸爸就带我去巷口放纸船。」点「留下这一页」。双击 **Read.command**，在「小时候」一章里找「纸船」。
3. **有旧资料就直接导入。** 点「导入资料」，选一个本地文件，核对原话，勾选自己写的部分，点「先读第一页」。试读只用所选的前 150 条，确认导入后才入档。也可以只在本机写回忆，接入助手的步骤见下文。

默认档案目录是 `~/.tecillas/persona-core/`。在 Finder 按 ⇧⌘G 可粘贴这个路径。安装时指定了其他本机目录，**Read.command** 会打开已登记位置的书。

## 翻阅旅行手帐

「我的手帐」按入档顺序翻页。点「上一页」读更早留下的故事，用「查看全文」补时间、修改阅读稿或添加照片。想给一页起标题，可以把短标题单独写在第一行，正文从第二行开始。没写标题时显示章节名。

贴纸上的桥和地图是插画，不会读取位置。照片默认收起，点「查看本页照片」才显示。页下的票根可打开手帐回忆、自传或照片列表。「只存档」的内容和答题记录不在手帐里展示，可在「目录 → 所有回忆」中查阅。

「目录」保留全部入口，包括「设置」「技能清单」「做一本小书」和「导入资料」。需要让旧自传用上新版式，在「设置」里点「重新整理」。它会更新当前自传，不会改动已另存的副本。

## 做交友卡片和简历

没有写过自传也能直接用。在 Mac 书房顶部打开「信息卡」。

1. **填资料。** 「编辑交友资料」写昵称、兴趣、想认识的人，可以加照片。「编辑求职资料」填简历姓名、岗位和简介。两边共用城市，联系方式分开填。工作、项目和教育经历可以逐条添加、排序。
2. **列技能。** 在「技能清单」里手动添加。也可以点「从回忆找技能」，展开「查看原话」，核对后再保存。它只识别部分明确表述。熟练程度、年限和成果由你填写。兴趣也能从「我的信息卡」里找。
3. **按这一次的用途选择内容。** 可单独选择栏目语言，正文保留你写的原文。照片、城市、联系方式、技能和各段经历都要自己勾选。

| 要给谁看 | 在书房怎么做 | 可以带走什么 |
| --- | --- | --- |
| 新朋友 | 打开「交友卡片」，选昵称和一段介绍、兴趣或技能，选「旅行手帐 · 明信片」或湖畔、晴日、夜色。技能只展示名称。 | PNG 图片或纯文字 |
| 招聘方 | 打开「我的简历」，选姓名和适合岗位的简介、技能、工作、项目或教育经历。按需带上成果和联系方式。 | PDF、可编辑的 Word、离线网页或纯文字 |

例如，同一项「摄影」，交友卡上只写「摄影」。投活动策划岗位时，可以另选你亲手写下的成果，比如「为 12 场读书会拍摄并交付活动照片」。

**先看预览，再勾选确认。** 留意正文里写出的电话、单位和照片背景。隐私提示可能漏掉信息，不会自动遮挡。改了选择需重新预览。另存时请在本机「下载」文件夹使用新文件名，避开桌面、文稿和云盘。工具不会替你发送、发布或投递。复制后，本机应用可能读到剪贴板。

资料只保存在本机档案中，未另设密码，不会自动写进自传。已核对保存的技能和兴趣独立保留，删除原回忆不会同步删除。要移除整份资料，在「我的信息卡」底部点「清空信息卡和技能」。原回忆、已另存的副本和备份不受影响。

## 在书房能做什么

| 想做的事 | 在哪里操作 |
| --- | --- |
| 找一段过去的经历 | 在「时间线」按年翻，在「身边的人」选称呼。同名人物可能被归在一起，可编辑人物标签，把同名的人分开，或把同一人的称呼改成一致。 |
| 搞清楚自己为什么变了 | 在「我的变化」挑两段，或打开推荐的一对。两段原话和当时的理由放在一起，自己判断是想法变了、情况不同、一直没变，或还说不准。回答关联原话，默认只存档。 |
| 想起更多细节 | 点一段回忆的「补一句」。也可在「设置」打开「今天的一问」，每天最多一题或两题，两题至少隔四小时。题目在打开或刷新书房时出现，可以跳过。默认关闭，题库用完后停止。 |
| 回顾最近和过去 | 「这一周与这一年」按入档日期看近七天新增，按发生时间看每年和往年今日。原记录日期另存，导入日不会当成事件日期。旧档缺日期就留空。 |
| 改书，保留原话 | 在「所有回忆」点「查看 / 编辑」，改阅读稿、标重要、填时间、人物、理由，或附一张照片或一段现有录音。照片会重新编码，可选用拍摄日，不扫描图库。 |
| 控制一条回忆的去向 | 「只存档」会从自传、回顾推荐和小书候选中移除，私人底稿和原话检索仍保留。「删除这段」会移除原话、附件和关联回答，更新本机书页和索引。 |
| 留给家人 | 「做一本小书」从空白选文开始。也可从人物或年度页面点「选编成一本书」带入这一组，再调整。选「原话」「按时间讲」「写给家人」或「回头看变化」编排，不会改写成别人的口吻。确认后另存离线 HTML，可用浏览器打印为 PDF。 |
| 留给自己 | 「写给未来」选日期写一封信，到期后自己回书房拆开。不寄出、不入书，提前隐藏只影响界面，文件未单独加密。 |

**先检查，再另存。** 小书只使用选中的阅读文字，附件默认关闭。自动遮挡可能漏掉姓名、地址等信息，无法遮挡人脸、语音或音频文件自带的信息。请检查预览和附件，保存到不自动同步的本机文件夹。以前另存的文件、打印件和备份不随后续删除而改变。

**可以导入哪些资料？** ChatGPT、Claude 导出的 conversations.json 或包含它的 ZIP，TXT、Markdown、DOCX，以及允许提取文字的 PDF（最多 300 页，扫描件需先转文字）。自己发的帖子支持 JSON、JSONL。每次一份文件，最大 32 MiB，候选不超过 5,000 条，正文合计最多 4 MiB。只读取所选文件中的文字，不访问平台账号。聊天中可识别的助手回复和标有 `-n` 的消息会跳过。发言人、引文、代写、转发和日期仍要自行核对。

**可以撤销。** 在「导入资料」中核对批次，点「撤销这批」。只移除本批新增的记录及其后续编辑、附件和关联回答，保留原有材料。撤销后可重新导入。主动删除会留下本机去重指纹，以免相同内容又被批量导入。

## 哪些话会写进书里

| 输入 | 本机处理 |
| --- | --- |
| 我平时尽量坐火车，因为候机太耗神。帮我查周末的票。 | 默认筛选，留下坐火车的偏好和原因。 |
| 小时候下雨，爸爸就带我去巷口放纸船。 `-t` | 去掉末尾标记，主动保留整条正文。 |
| 我平时出门都坐火车。 `-n` | 跳过整条，不打开档案。下一条恢复默认筛选。 |

**记下来的内容不一定都入书。** `mylifebook.html` 优先选取适合叙述的原话，按主题编排章节和小节，合并相邻短句、补上句末标点、去掉重复段落。程序不调用模型，不虚构经历、因果或感受。只有一段回忆时也能成章。还没有合适的段落时，打开书会先看到封面和提示。

例如，主动保留的项目编号可以在「记忆回顾」里找到，书里可能看不到。想核对原文，可打开同目录的私人底稿 `PERSONA.md`。你可以在末尾的「我的手记」里自由批注。手记只留在底稿，不会自动编入自传或加入检索。请保留上方的自动整理区和 HTML 阅读文件原样。

标记使用小写半角字符。推荐在标记前留一个空格，中文也可直接写成「放纸船。-t」。英文单词后请留空格，避免误把 `model-t` 当作指令。两个标记都在结尾时，`-n` 优先。暂停期间，`-t` 也不会重新打开记录。

**标记只控制 mylifebook 的本机记录。** 你使用的 AI 仍会收到你发出的消息和标记，`-n` 不改变它自己的聊天记录或记忆设置。`-t` 会保留你主动写下的敏感文字，发送前请检查。

## 给自传取名

封面默认显示《我的人生》，不署名。在「设置」里修改书名或署名。也可以在自己的本机终端运行下面的命令。

```sh
python3 ~/.tecillas/runtime/persona-core/scripts/core.py cover
```

按提示输入两行。第一行是书名，最多 24 个字符。第二行是署名，最多 14 个字符。第一行留空恢复《我的人生》，第二行留空恢复匿名。按回车确认后刷新自传页面。

## 在新对话里，找回以前记下的一句话

上次聊天你写过「小时候每逢下雨，爸爸就带我去巷口放纸船。 -t」。几天后换了助手，只记得跟父亲有关。只要两次使用的是同一份本机档案，就能这样找。

1. 在适配的网页或从 **Codex-Tab.command** 启动的终端里，清空草稿，单独输入 `-r`，按 **Tab**。不要按发送。
2. **看到「记忆回顾」窗口后**，输入「父亲 纸船」，按回车。浏览器里点「查看原话」，终端里输入结果序号并回车。长文会先定位到相关页。
3. 查完关闭弹窗，终端中输入 `q` 回车。回来后清除原来的 `-r` 草稿，照常聊天。工具不会替你把查询或原话填入聊天框。

也可以直接点浏览器里的 Tecillas mylifebook 扩展图标、按 **⌥⇧R**（其他系统为 **Alt+Shift+R**），或者在 Mac 双击 **Recall.command**。任一快捷键不可用时，用图标或独立窗口。Claude Code 和其他没有适配快捷键的客户端可以并排使用独立窗口。**普通 Codex 终端的 Tab 可能直接发送草稿。**

查询建议用两三个关键词、一个项目编号如 `NH-2048`，或结果中显示的记忆编号如 `#12`。也可以问「我平时为什么坐火车？」。本机先用关键词、中文相邻字和少量常用别名找到相关记忆，再按编号定位留存的原话。每次最多显示五条。没有结果就换短一点的关键词。不同说法可能搜不到。同一主题的多条自述会分别展示，不能据此推断哪条代表你现在的决定。

可查范围包括主动保存的正文、自动保留的自述和本人已经确认的条目。手写的「我的手记」、没有保留的聊天部分、待确认内容、已被替换和删除的条目均不参与检索。记录暂停时仍能回看已有内容。本机程序不记录搜索历史。**请在回顾窗口输入私人问题。** 直接在聊天框里输入的内容可能被原助手接收或记录。

## 接入常用助手

接入成功后，助手或扩展识别到消息提交时会自动启动本机筛选，无需在每次聊天时调用 Skill。仅把 SKILL.md 放进对话不会启动本机程序。

也可以在解压后的 `persona-core` 目录执行 `python3 install.py`。没有检测到助手配置时默认注册 Codex。要提前注册两款助手和浏览器连接，用 `python3 install.py --client all`。只装一个入口可把 `all` 换成 `codex`、`claude-code` 或 `browser`。想自定义档案位置，安装时加上 `--home` 和本机专用目录的绝对路径。请选用同步文件夹和代码仓库之外的位置。

### 在浏览器里按 Tab

1. 安装后打开 `chrome://extensions` 或 `edge://extensions`，打开开发者模式，点击「加载已解压的扩展程序」。
2. 选择 `~/.tecillas/runtime/persona-core/browser` 文件夹。Mac 上可在选择窗口按 ⇧⌘G 粘贴该路径。
3. 刷新已打开的聊天页。光标放在非空正文末尾，按 **Tab** 补出 ` -t`，确认后照常发送。想跳过可改为 `-n`。有选区、输入法组字、可见候选菜单或已有标记时不会自动追加。

网页适配包括 ChatGPT、Claude、Gemini、DeepSeek、Grok、Muse、Kimi、豆包、Perplexity、Qwen、Z.ai、Mistral 和 Duck.ai。只识别指定域名的聊天框，不在隐身窗口启用。网页改版、语言和输入法可能影响识别。扩展检测到发送动作并看到聊天框清空后才交给本机处理。插件图标出现 `!` 表示本机连接有问题，重跑安装器、重新加载扩展并刷新聊天页。升级网页扩展后也需重新加载。

### 在终端里按 Tab

普通启动的 Codex 和 Claude Code 已能处理手输标记。**普通 Codex 终端的 Tab 可能直接发送草稿。** 需要补全时，安装后从随包的 **Codex-Tab.command** 启动兼容的 Codex CLI，或在工作目录中运行下方命令。

```sh
python3 -B ~/.tecillas/runtime/persona-core/scripts/terminal_tab.py codex
```

在这个入口，Tab 在整条普通草稿末尾补出 ` -t`，不发送。只对本次启动生效，临时占用 Tab 排队和外部编辑器功能。Codex 会短暂创建自己的本地草稿文件。若版本不支持该键位配置，请普通启动并手输后缀。Claude Code 可手输后缀，另有试验入口，将命令末尾的 `codex` 换成 `claude` 后用 Ctrl+G 调用草稿编辑器。它保留 Claude Code 原生 Tab。

### 特殊输入

命令行中的 `ls -t` 会被当作命令。要记下这条命令，可另起一行单写 `-t`。未闭合的代码围栏、空正文或超过 16 MiB 的完整输入事件会跳过。聊天接入只保存文本，不读取聊天附件。不同客户端的输入限制可能更低。

## 你的信息如何处理

- 你发给助手的消息照原有设置处理。mylifebook 默认只在本机从当前输入中识别一部分明确的第一人称自述，不翻查历史对话，不做系统级键盘监听。
- 工具不向 Tecillas、模型服务商或其他第三方发送消息、自传、底稿、查询、使用统计或诊断信息，也不把档案内容或写入提示添加到对话中。
- 自传、底稿和数据库都保存在本机。工具没有云同步或模型读档接口。自传页面可以断网阅读，页面本身不加载外部资源。
- 本机文件可读，封面匿名也不会隐藏正文里的个人信息。原助手、打开文件的浏览器、其他扩展和备份服务各有自己的数据处理方式。请自行管理设备访问、同步和共享设置。

## 暂停、恢复和删除

在书房「设置」中暂停或恢复。要删除某一条，打开「所有回忆」中的「查看 / 编辑」。也可在自己的终端中使用以下命令。

| 操作 | 命令 |
| --- | --- |
| 暂停新增 | `python3 ~/.tecillas/runtime/persona-core/scripts/core.py pause` |
| 恢复记录 | `python3 ~/.tecillas/runtime/persona-core/scripts/core.py resume` |
| 列出条目标识 | `python3 ~/.tecillas/runtime/persona-core/scripts/core.py topics` |
| 删除一条 | `python3 ~/.tecillas/runtime/persona-core/scripts/core.py forget --scope 场景 --key 条目标识` |

删除时请填入上一步查到的场景和条目标识。程序会更新本机数据库、底稿和自传。请刷新已打开的页面。自行抄写的手记、另存的副本以及备份由本人管理。

## 升级和可选设置

从 0.5 至 0.9 系列升级时，运行新版 **Install.command**，安装器会保留已登记的档案位置和暂停状态，用现有档案更新私人底稿、补建回顾索引并生成自传。无需重新发送旧对话。再到浏览器的扩展管理页重新加载 Tecillas mylifebook，刷新聊天页。若加载过解压目录里的旧副本，请改用安装器显示的目录。终端请用新版启动文件。

**如果文件冲突，先保留自己的修改。** 同名的 `mylifebook.html` 或 `PERSONA.md` 并非程序生成、或自动生成的内容被手动改过时，程序会保留冲突文件。请把提示中对应的文件改名留存。安装时遇到冲突，重新运行安装器。已安装的用户可以运行下方命令，从现有数据库重新生成自传和底稿。若改名的是底稿，请把自己写的批注从旧文件复制回新底稿的「我的手记」。

```sh
python3 ~/.tecillas/runtime/persona-core/scripts/core.py card
```

遇到更新失败时，数据库可能已写入，旧页面仍可能显示已删除的文字。处理完冲突后，请重新打开文件核对。

新装时会检查档案位置和权限。Mac 用户可以自行加上 `--require-filevault`，要求每次新增前验证 FileVault。该选项只检查状态，不会替你开启加密。

0.4.0 首次安装因 FileVault 检查失败、尚未创建档案的用户，可以直接重装。已有档案的旧限制会保留。如需解除 0.4.0 的默认限制，可在解压后的目录执行 `python3 install.py --client codex --clear-legacy-filevault`，Claude Code 用户将 `codex` 换成 `claude-code`。若曾单独安装旧版读卡插件、MCP 或其他项目副本，请在相应入口停用旧副本。
