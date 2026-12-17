# Connect your assistant to mylifebook

Install Travel Journal v0.10.0 on the owner's computer first. A host with a local submit hook can send one UTF-8 JSON object over standard input per user submission. Use the runtime registered by the installer. Keep message bodies out of command arguments, environment variables and logs.

```sh
python3 -E -s -S -B "$HOME/.tecillas/runtime/persona-core/scripts/daily_hook.py"
```

```json
{"hook_event_name":"UserPromptSubmit","prompt":"We used to float paper boats in the rain. -t","turn_id":"sample-1","aiLanguage":"en-US"}
```

Send only the current submission, an optional random per-turn ID and an optional language code. Omit history, replies, attachments, accounts and addresses. The event limit is 16 MiB. A quiet exit does not reveal the capture decision.

## Follow AI

- Pass the host's preferred reply language as `aiLanguage` when available. Omit the field when unknown. Never infer it from the contents of a document or a single message. A saved memory can update the last known preference. A skipped or paused turn leaves it alone.
- To sync before opening the journal, use the [language command](../SKILL.md#follow-the-owners-reply-language). This command returns a receipt without archive data. The owner's manual selection always takes priority.
- On supported sites the extension passes the declared chat page language with eligible submissions. Only the search popup falls back to the browser UI language. A page language may differ from the language the assistant writes in.

## Keep reading separate

Only append ` -t` to a nonempty draft when the cursor is at the end, nothing is selected and the IME is idle. Never submit it automatically. Use a separate local window for recall. Keep search terms, results, the book, the private manuscript and Studio requests out of the assistant's context. See the [local guide](../README.md) for setup and the privacy boundary.

# Tecillas mylifebook · 宿主接入

旅行手帐 v0.10.0 沿用 `persona-core` 技术标识。用户仍可使用习惯的云端或本地模型。安装器可以注册 Codex 和 Claude Code 的 `UserPromptSubmit` 钩子，也提供适配网页的 Chromium 扩展本机消息程序。入口和快捷键见[随包说明](../README.md)。

Mac 书房通过 **Studio.command** 独立打开。资料导入、补问、阅览和私人副本导出均由本人完成。不要把书房请求、回答或原文接回助手。

## 接入另一个本机助手

在当前账户安装后，将助手的“用户已提交消息”事件接至下面的本机命令。每条只调用一次，每次通过标准输入传一份 UTF-8 JSON。不要把正文放在命令行参数、环境变量、日志或共享目录里。

```sh
python3 -E -s -S -B "$HOME/.tecillas/runtime/persona-core/scripts/daily_hook.py"
```

```json
{"hook_event_name":"UserPromptSubmit","prompt":"下雨时我们在院子里放纸船。 -t","turn_id":"sample-1","aiLanguage":"zh-CN"}
```

可选的 `aiLanguage` 只传用户在助手端的首选回复语言代码，不确定时省略。普通消息未通过筛选、用户选择 `-n` 或暂停记录时，都不会借此写入偏好。

只传本轮用户输入，建议附上随机的单次提交标识。不要附加历史、回复、附件、账号、网址或目录。完整事件上限 16 MiB。退出码和静默输出不表示已写入。无需授权模型访问私人目录。无法在用户设备上交付提交事件的入口不能仅靠一段对话说明实现离线记录。

如输入组件支持按键处理，只在非空、无选区、光标位于末尾、没有处于输入法组字或候选状态时补出 ` -t`。已有标记时不重复追加，不自动发送。归档另由真实提交事件触发。用合成消息检查默认筛选、手动留存、整条跳过和暂停，并校验下一轮请求中没有先前的档案内容。

## 本机自传和私人底稿

程序在已登记的本机档案目录更新 `mylifebook.html` 和 `PERSONA.md`。前者按主题选编适合叙述的有效条目，后者保留较完整的底稿和用户手记。两者都不应加入助手的工作目录、检索库、模型上下文或工具返回值。不要在消息钩子里打开书、调用回顾或读取文件。

Mac 用户可在本机双击 **Read.command**。程序检查登记位置、磁盘、文件权限和摘要后，只把本机 HTML 路径交给系统打开。摘要可发现意外改动，不具备签名认证能力。页面本身无脚本和外部资源，阅读软件及其扩展遵循各自的设置。

## 双层指针与回顾界面

1. 第一层将规范化检索词对应的摘要值映射到有效的记忆编号与命中字符位置。相邻汉字、单字、英文词、连字符编号和少量固定别名参与匹配。原词优先，罕见词和同一处的多个线索提高排序。索引中的摘要值不提供加密保护。
2. 第二层把记忆编号映射到原有证据编号。取回时同时核验条目状态和证据归属。原话已作为正文保存时只引用正文。本人确认的摘要与证据不同时，列表可以命中摘要，展开显示相应证据。每次展开返回至多 2,048 个 Unicode 码点。

写入和索引共用本机 SQLite 事务。安装器为旧库补建索引，后续只更新变动条目。替换或删除条目时旧指针一并失效。普通的两条独立自述即使互相矛盾，也不会自动归并成一个事实。回顾打开只读连接，不向档案写入查询词、访问次数或当前会话信息。

网页只发提交事件或空的打开窗口请求。后台脚本重新构造提交事件，拒绝网页传来的读取请求。独立扩展窗口直连本机程序，不把结果发回网页。终端界面在预期的本机交互终端内读写。仅当用户在草稿里单独输入 `-r` 后按 Tab，才请求打开空白面板。问题在面板内输入，查询和结果都不写入助手的草稿文件。
