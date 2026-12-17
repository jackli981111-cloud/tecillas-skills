"use strict";
// Profile contents stay in the private studio. No localStorage or cloud draft.
(()=>{
// Only interface strings are looked up. Keep personal content exactly as entered.
const english = {
  "昵称": "Nickname",
  "城市": "City",
  "一句话介绍": "Tagline",
  "关于我": "About me",
  "兴趣爱好": "Interests",
  "想认识的人": "Who I’d like to meet",
  "交友联系方式": "Social contact",
  "照片": "Photo",
  "简历姓名": "Name on résumé",
  "目标岗位": "Target role",
  "邮箱": "Email",
  "电话": "Phone",
  "作品集或个人主页": "Portfolio or website",
  "个人简介": "Summary",
  "证书、语言及其他": "Certifications, languages and more",
  "技能": "Skills",
  "工作经历": "Work experience",
  "项目经历": "Projects",
  "教育经历": "Education",
  "熟练程度": "Proficiency",
  "使用年限": "Time using this skill",
  "成果和例子": "Examples and results",
  "希望大家怎么称呼你？": "What should people call you?",
  "只填城市即可": "City only",
  "用一句话给人留下印象": "Introduce yourself in one sentence",
  "平时喜欢做什么？一个小细节就能让人记住你。": "What do you enjoy? Share a detail someone will remember.",
  "徒步、摄影、咖啡（用顿号或逗号分隔）": "Hiking, photography, coffee (separate with commas)",
  "想一起做什么？也可以写下期待的关系。": "What would you like to do together? What kind of connection are you looking for?",
  "可选，建议用公开的社交账号": "Optional. Consider using a public handle.",
  "希望招聘方看到的姓名": "The name you want employers to see",
  "打算应聘的岗位": "What position are you applying for?",
  "填写可公开的工作邮箱": "A professional email address you can share",
  "电话及区号": "Include your area or country code",
  "作品集、个人主页或 LinkedIn": "Portfolio, website or LinkedIn profile",
  "擅长的工作、做过的项目和带来的变化。请只填能核实的内容。": "Describe your strengths, projects and impact. Include details you can verify.",
  "证书名称、语言水平或奖项，每行一项": "Certifications, language skills or awards, one per line",
  "职位": "Job title",
  "公司或组织": "Company or organization",
  "做了哪些工作？每行写一项成果。": "What did you accomplish? List one result per line.",
  "项目名称": "Project name",
  "担任角色或组织": "Role or organization",
  "做了什么、怎么做的、解决了什么问题？": "What problem did you solve, and how?",
  "专业与学历": "Degree and field of study",
  "学校": "School",
  "课程、奖项或在校项目（可留空）": "Courses, awards or projects (optional)",
  "我": "M",
  "信息卡头像": "Profile photo",
  "正在读取本机信息卡…": "Opening your profile…",
  "已在本机保存。": "Saved on this device.",
  "重新加载": "Reload",
  "保存资料": "Save profile",
  "更换照片": "Replace photo",
  "添加照片": "Add photo",
  "头像请选择 JPG、PNG 或 HEIC 照片。": "Choose a JPG, PNG or HEIC photo.",
  "移除照片": "Remove photo",
  "编辑交友资料": "Edit social profile",
  "编辑求职资料": "Edit résumé profile",
  "只填愿意保留的部分。城市可两边共用，导出时分别勾选。": "Fill in only what you want to keep. Your city is shared across profiles. You choose whether to include it in each export.",
  "取消": "Cancel",
  "私人资料　 /　仅在本机": "Private profile · On this device",
  "从一个称呼开始": "What should we call you?",
  "经历": "Entries",
  "填一次资料，给朋友和招聘方看不同的内容。": "Keep your details here and choose what to share with friends or employers.",
  "管理技能": "Manage skills",
  "交朋友": "Meet people",
  "留一个昵称，写下最近喜欢的事。": "Add your nickname and a recent interest.",
  "做交友卡片": "Create social card",
  "找工作": "Find a job",
  "从目标职位和做过的事开始。": "Start with your target role and a few accomplishments.",
  "生成简历": "Create résumé",
  "从回忆找兴趣": "Find interests in memories",
  "从回忆找技能": "Find skills in memories",
  "工作、项目和教育": "Work, projects and education",
  "按希望对方阅读的顺序排列。每次做简历时，都能单独选取。": "Set the reading order here. Choose which entries to include in each résumé.",
  "手动保存的资料独立于自传，删除原回忆不会删除已确认的资料。导出的文件由你保管。": "Your profile is stored separately from your book. Deleting a memory leaves saved profile details and exported files intact.",
  "清空信息卡和技能": "Clear profile and skills",
  "这会删除所有资料、照片、技能和经历。已另存的文件与原回忆不受影响。": "Delete all profile details, photos, skills and entries? Your memories and exported files will stay intact.",
  "已清空信息卡和技能。": "Profile and skills cleared.",
  "添加": "Add",
  " 年": " years",
  "已调整顺序。": "Order updated.",
  "上移": "Move up",
  "下移": "Move down",
  "编辑": "Edit",
  "技能名称": "Skill",
  "例如 Python、剪辑、项目管理": "Python, editing, project management…",
  "能独立完成、熟练等": "Working knowledge, advanced…",
  "如 3 年或 6 个月": "3 years or 6 months",
  "具体用在什么地方？带来了什么变化？可留空。": "Where did you use this skill, and what changed? (Optional)",
  "交友卡只展示名称。简历可另选熟练程度、年限和成果。": "Social cards show skill names only. Résumés can also include proficiency, experience and results.",
  "时间": "Dates",
  "2022.06 – 至今": "Jun 2022 – Present",
  "具体内容（每行一项）": "Details (one per line)",
  "保存": "Save",
  "删除这项": "Delete entry",
  "只从信息卡中移除这一项，已另存的文件不会改变。": "Remove this entry from your profile? Existing exports will stay intact.",
  "已移除。": "Entry removed.",
  "技能清单　 /　": "Skills · ",
  " 项": "",
  "你能做什么？": "What can you do?",
  "写下技能和一件用它做成的事。交友时展示爱好和特长，求职时可以带上成果。": "Add a skill and a time you used it. Share interests with friends and results with employers.",
  "手动添加技能": "Add skill manually",
  "核对并添加": "Review and add",
  "查看原话": "Show original",
  "根据你写过的话在本机找线索。只带入名称，核对并保存后才加入，不推测年限和水平。": "Suggestions come from your own words on this device. Review each name before saving it. Experience and proficiency stay blank.",
  "暂时没有新线索": "No new suggestions",
  "只识别部分明确表述。你也可以直接填写。": "Only clear statements can become suggestions. You can add your own details anytime.",
  "添加技能": "Add a skill",
  "01　选择本次展示的内容": "01 · Choose what to share",
  "旅行手帐 · 明信片": "Travel journal · Postcard",
  "湖畔 · 青绿": "Lakeside · Teal",
  "晴日 · 暖橙": "Sunshine · Orange",
  "夜色 · 深蓝": "Nightfall · Navy",
  "交友卡片": "Social card",
  "简历": "Résumé",
  "可保存为图片或复制文字，不会代你发送。": "Save an image or copy the text. You decide who receives it.",
  "可导出 PDF、Word 或网页，也能复制文字。": "Export a PDF, Word document or web page, or copy the text.",
  "给自己选个昵称": "Pick a nickname",
  "简历上希望用什么名字？": "What name should appear on your résumé?",
  "先写昵称和一句介绍，也可以加张照片。姓名和求职联系方式不会自动用在这里。": "Add a nickname and a short introduction. A photo is optional. Your résumé name and contact details stay separate.",
  "填好姓名和个人简介，再选择适合这个岗位的技能、项目或经历。": "Add your name and summary, then choose the skills, projects or experience that fit this role.",
  "填写交友资料": "Set up social profile",
  "填写求职资料": "Set up résumé profile",
  "去我的信息卡": "Go to my profile",
  "全选": "Select all",
  "取消选择": "Clear selection",
  "同时带上所选技能的哪些内容？": "Which details should appear with your skills?",
  "编辑工作和教育经历": "Edit work and education",
  "02　样式与预览": "02 · Design and preview",
  "栏目语言": "Heading language",
  "卡片样式": "Card design",
  "只切换栏目名称，请用希望对方读到的语言填写正文。": "Only the headings change. Your own words stay in the language you wrote them in.",
  "预览": "Preview",
  "PNG　 /　文字": "PNG / Text",
  "只展示你选的内容": "You choose what to share",
  "照片、城市和联系方式需要单独选择。选中的技能只显示名称。": "Choose your photo, city and contact details separately. Only skill names appear on the card.",
  "按岗位挑选经历和技能。邮箱、电话和作品集需要单独选择。": "Choose experience and skills for this role. Select email, phone and portfolio separately.",
  "所选内容生成的交友卡片": "Social card preview",
  "请核对这些可能涉及隐私的内容：": "Review these potentially sensitive details — ",
  "。选中后会按原文保留。": ". Selected details will appear as written.",
  "请检查照片中的人脸和背景。复制文字不会带上照片。": "Check the faces and background in your photo. Copying text excludes the photo.",
  "未选联系方式。如果希望对方能联系你，可以勾选邮箱或电话。": "No contact details selected. Include an email or phone number if you want a reply.",
  "我已核对这些内容，可以另存或复制。": "I’ve reviewed this preview and am ready to save or copy it.",
  "请先核对并勾选确认。": "Review the preview and check the confirmation box first.",
  "图片没有生成，请重试。": "Couldn’t create the image. Try again.",
  "选项有变动，请重新预览。": "Your selection changed. Preview it again.",
  "已复制所选文字，请只粘贴到你信任的地方。": "Text copied. Paste it only where you trust the recipient.",
  "已另存到本机。": "Saved on this device.",
  "保存为 PNG": "Save PNG",
  "保存 PDF": "Save PDF",
  "保存 Word": "Save Word",
  "保存网页": "Save HTML",
  "复制文字": "Copy text",
  "用新文件名存到本机「下载」文件夹。修改信息卡不会更新已生成的副本。": "Use a new filename in Downloads. Editing your profile won’t change existing exports.",
  "本次对外内容　 /　": "Selected details · ",
  "查看要复制的文字": "Review text before copying",
  "链接": "Link",
  "邮箱地址": "Email",
  "文件路径": "File path",
  "电话号码": "Phone number",
  "证件号码": "ID number",
  "长号码": "Long number",
  "住址": "Address",
  "姓名": "Name",
  "社交账号": "Social handle",
  "生日": "Birthday",
  "微信号": "WeChat ID",
  "银行卡号": "Bank card",
  "位置": "Location",
  "时间戳": "Timestamp",
  "私密字段": "Private details",
  "人物称呼": "Name",
  "文字过长，请精简后重试。": "This text is too long. Shorten it and try again.",
  "请移除无效的控制字符。": "Remove invalid control characters.",
  "有无法识别的字段，请刷新。": "Unrecognized field. Refresh and try again.",
  "请选一张较小的照片。": "Choose a smaller photo.",
  "照片不可读，请重新选择。": "Choose a different photo.",
  "请刷新后重新编辑资料。": "Refresh and edit the profile again.",
  "技能最多 100 项，每类经历最多 40 条。": "Add up to 100 skills and 40 entries per category.",
  "请填写技能名称，同一项技能只需保留一次。": "Each skill needs a unique name.",
  "请至少填写一个标题、单位或学校。": "Add a title, organization or school.",
  "所选内容有变化，请重新核对。": "Your selection changed. Review it again.",
  "请重新勾选经历或技能。": "Select your entries or skills again.",
  "请选择用途和语言。": "Choose the type of document and the language.",
  "请选择卡片样式。": "Choose a card design.",
  "交友卡不包含工作或教育经历。": "Work and education details can’t appear on a social card.",
  "请填写并选中昵称。可以使用网名。": "Add and select a nickname. A screen name is fine.",
  "再选一项兴趣、介绍或技能，让别人知道怎么和你开场。": "Include an interest, introduction or skill to start a conversation.",
  "请先填写并选中简历姓名。": "Add and select a name for your résumé.",
  "请选中至少一段简介、技能或经历。": "Select a summary, skill or entry.",
  "图片生成失败，请减少卡片内容后重试。": "Reduce the amount of text on your card and try again.",
  "资料已在别处修改，请刷新后重新核对。": "Your profile changed elsewhere. Refresh and review it again.",
  "请确认清空信息卡。": "Confirm that you want to clear your profile.",
  "无法识别这项操作。": "Unknown action.",
  "请重新预览并确认对外内容。": "Preview and confirm the selected details again.",
  "请选择适合这份资料的文件格式。": "Choose a supported file type."
};
const fallbackLanguages=[["en", "English"], ["zh-CN", "简体中文"], ["zh-TW", "繁體中文"], ["ja", "日本語"], ["ko", "한국어"], ["es", "Español"], ["fr", "Français"], ["de", "Deutsch"], ["it", "Italiano"], ["pt-BR", "Português (Brasil)"], ["ru", "Русский"], ["nl", "Nederlands"], ["pl", "Polski"], ["tr", "Türkçe"], ["id", "Bahasa Indonesia"], ["vi", "Tiếng Việt"], ["th", "ไทย"], ["hi", "हिन्दी"], ["ar", "العربية"], ["sv", "Svenska"]];
const keys=["昵称", "城市", "一句话介绍", "关于我", "兴趣爱好", "想认识的人", "交友联系方式", "照片", "简历姓名", "目标岗位", "邮箱", "电话", "作品集或个人主页", "熟练程度", "使用年限", "成果和例子", "保存资料", "添加照片", "编辑交友资料", "编辑求职资料", "取消", "管理技能", "做交友卡片", "生成简历", "添加", "编辑", "保存", "栏目语言", "卡片样式", "预览", "交友卡片", "复制文字", "我已核对这些内容，可以另存或复制。", "只切换栏目名称，请用希望对方读到的语言填写正文。", "个人简介", "技能", "工作经历", "项目经历", "教育经历", "证书、语言及其他", "简历", " 年", "保存为 PNG", "保存 PDF", "保存 Word", "保存网页", "技能清单　 /　", " 项", "职位", "公司或组织", "项目名称", "担任角色或组织", "专业与学历", "学校", "更换照片", "移除照片", "私人资料　 /　仅在本机", "从一个称呼开始", "经历", "交朋友", "找工作", "从回忆找兴趣", "从回忆找技能", "工作、项目和教育", "清空信息卡和技能", "上移", "下移", "技能名称", "时间", "具体内容（每行一项）", "删除这项", "你能做什么？", "手动添加技能", "核对并添加", "查看原话", "暂时没有新线索", "01　选择本次展示的内容", "旅行手帐 · 明信片", "湖畔 · 青绿", "晴日 · 暖橙", "夜色 · 深蓝", "给自己选个昵称", "简历上希望用什么名字？", "去我的信息卡", "全选", "取消选择", "编辑工作和教育经历", "02　样式与预览", "只展示你选的内容", "本次对外内容　 /　", "查看要复制的文字", "填写交友资料", "填写求职资料", "添加技能", "PNG　 /　文字"];
const translations=Object.fromEntries(Object.entries({
  "zh-TW":["暱稱", "城市", "一句話介紹", "關於我", "興趣", "想認識的人", "社交聯絡方式", "相片", "履歷姓名", "目標職位", "電子郵件", "電話", "作品集或網站", "熟練程度", "使用年數", "成果與實例", "儲存資料", "新增相片", "編輯交友資料", "編輯求職資料", "取消", "管理技能", "製作交友卡", "製作履歷", "新增", "編輯", "儲存", "欄目語言", "卡片樣式", "預覽", "交友卡", "複製文字", "已核對內容，可另存或複製。", "只變更標題，內容保留原來的語言。", "個人簡介", "專業技能", "工作經歷", "專案經歷", "學歷", "補充資料", "履歷", "年", "儲存 PNG", "儲存 PDF", "儲存 Word", "儲存 HTML", "專業技能 · ", "", "職位", "公司或組織", "專案名稱", "角色或組織", "科系與學歷", "學校", "更換照片", "移除照片", "私人資料 · 僅在本機", "你希望大家怎麼稱呼你？", "經歷", "交朋友", "找工作", "從回憶找興趣", "從回憶找技能", "工作、專案與教育", "清空資料及技能", "上移", "下移", "技能名稱", "時間", "內容（每行一項）", "刪除這項", "你會做什麼？", "手動新增技能", "確認並新增", "查看原文", "暫無新建議", "01 · 選擇分享內容", "旅行手帳 · 明信片", "湖畔 · 青綠", "晴日 · 暖橙", "夜色 · 深藍", "選個暱稱", "履歷上要用什麼名字？", "前往我的資料", "全選", "取消選取", "編輯工作與教育經歷", "02 · 樣式與預覽", "只顯示你選的內容", "本次分享內容 · ", "查看要複製的文字", "編輯交友資料", "編輯求職資料", "手動新增技能", "PNG"],
  "ja":["ニックネーム", "市区町村", "ひとこと", "自己紹介", "趣味", "会いたい人", "交流用の連絡先", "写真", "履歴書の氏名", "希望職種", "メール", "電話", "ポートフォリオ・サイト", "習熟度", "経験年数", "実績・事例", "プロフィールを保存", "写真を追加", "交流用プロフィールを編集", "求職情報を編集", "キャンセル", "スキル管理", "交流カードを作成", "履歴書を作成", "追加", "編集", "保存", "見出しの言語", "カードのデザイン", "プレビュー", "交流カード", "テキストをコピー", "内容を確認し、保存またはコピーに同意します。", "見出しの言語のみ変わります。本文は翻訳されません。", "自己紹介", "スキル", "職歴", "プロジェクト", "学歴", "その他", "履歴書", "年", "保存 PNG", "保存 PDF", "保存 Word", "保存 HTML", "スキル · ", "", "職種", "会社・団体", "プロジェクト名", "役割・団体", "専攻・学位", "学校", "写真を変更", "写真を削除", "非公開 · この端末のみ", "何と呼ばれたいですか？", "経歴", "友達づくり", "仕事探し", "思い出から趣味を探す", "思い出からスキルを探す", "職歴・プロジェクト・学歴", "プロフィールとスキルを消去", "上へ", "下へ", "スキル名", "期間", "詳細（1行に1項目）", "削除", "得意なことは？", "スキルを手入力", "確認して追加", "原文を表示", "新しい候補はありません", "01 · 共有内容を選ぶ", "旅日記 · 絵はがき", "湖畔 · 青緑", "晴天 · オレンジ", "夜空 · 紺", "ニックネームを選ぶ", "履歴書に載せる名前は？", "プロフィールへ", "すべて選択", "選択を解除", "職歴と学歴を編集", "02 · デザインとプレビュー", "選んだ内容だけを表示", "共有する内容 · ", "コピーする文章を確認", "交流用プロフィールを編集", "求職情報を編集", "スキルを手入力", "PNG"],
  "ko":["별명", "도시", "한 줄 소개", "자기소개", "관심사", "만나고 싶은 사람", "소셜 연락처", "사진", "이력서 이름", "희망 직무", "이메일", "전화번호", "포트폴리오 또는 웹사이트", "숙련도", "경력 기간", "성과와 사례", "프로필 저장", "사진 추가", "소셜 프로필 수정", "구직 프로필 수정", "취소", "기술 관리", "소개 카드 만들기", "이력서 만들기", "추가", "수정", "저장", "항목 언어", "카드 디자인", "미리 보기", "소개 카드", "텍스트 복사", "내용을 확인했으며 저장하거나 복사할 수 있습니다.", "항목 이름만 변경되며 본문은 번역되지 않습니다.", "자기소개", "보유 기술", "경력", "프로젝트", "학력", "추가 정보", "이력서", "년", "저장 PNG", "저장 PDF", "저장 Word", "저장 HTML", "보유 기술 · ", "", "직책", "회사 또는 단체", "프로젝트명", "역할 또는 조직", "전공 및 학위", "학교", "사진 변경", "사진 삭제", "비공개 · 이 기기에만 저장", "어떻게 불러 드릴까요?", "이력", "친구 찾기", "구직", "기억에서 관심사 찾기", "기억에서 기술 찾기", "경력, 프로젝트, 학력", "프로필과 기술 지우기", "위로", "아래로", "기술 이름", "기간", "세부 내용 (한 줄에 하나씩)", "항목 삭제", "어떤 일을 잘하나요?", "기술 직접 추가", "확인 후 추가", "원문 보기", "새 제안 없음", "01 · 공유할 내용 선택", "여행 일기 · 엽서", "호숫가 · 청록", "햇살 · 주황", "밤하늘 · 남색", "별명 선택", "이력서에 어떤 이름을 쓸까요?", "내 프로필", "전체 선택", "선택 해제", "경력과 학력 수정", "02 · 디자인 및 미리보기", "선택한 내용만 표시", "공유할 내용 · ", "복사할 텍스트 확인", "소셜 프로필 수정", "구직 프로필 수정", "기술 직접 추가", "PNG"],
  "es":["Apodo", "Ciudad", "Frase de presentación", "Sobre mí", "Intereses", "A quién quiero conocer", "Contacto social", "Foto", "Nombre en el currículum", "Puesto deseado", "Correo electrónico", "Teléfono", "Portafolio o sitio web", "Nivel", "Experiencia", "Resultados y ejemplos", "Guardar perfil", "Añadir foto", "Editar perfil social", "Editar perfil profesional", "Cancelar", "Gestionar competencias", "Crear tarjeta social", "Crear currículum", "Añadir", "Editar", "Guardar", "Idioma de los títulos", "Diseño de tarjeta", "Vista previa", "Tarjeta social", "Copiar texto", "He revisado el contenido y quiero guardarlo o copiarlo.", "Solo cambian los títulos. El texto conserva su idioma original.", "Perfil profesional", "Competencias", "Experiencia laboral", "Proyectos", "Formación", "Información adicional", "Currículum", " años", "Guardar PNG", "Guardar PDF", "Guardar Word", "Guardar HTML", "Competencias · ", "", "Puesto", "Empresa u organización", "Proyecto", "Rol u organización", "Estudios y título", "Centro", "Cambiar foto", "Quitar foto", "Perfil privado · Solo en este dispositivo", "¿Cómo quieres que te llamen?", "Entradas", "Conocer gente", "Buscar empleo", "Buscar intereses en recuerdos", "Buscar habilidades en recuerdos", "Trabajo, proyectos y estudios", "Borrar perfil y habilidades", "Subir", "Bajar", "Habilidad", "Fechas", "Detalles (uno por línea)", "Eliminar entrada", "¿Qué sabes hacer?", "Añadir habilidad a mano", "Revisar y añadir", "Ver original", "Sin sugerencias nuevas", "01 · Elige qué compartir", "Diario de viaje · Postal", "Lago · Turquesa", "Sol · Naranja", "Noche · Azul marino", "Elige un apodo", "¿Qué nombre irá en el CV?", "Ir a mi perfil", "Seleccionar todo", "Quitar selección", "Editar experiencia y estudios", "02 · Diseño y vista previa", "Solo se muestra lo que eliges", "Selección · ", "Revisar el texto", "Editar perfil social", "Editar perfil profesional", "Añadir habilidad a mano", "PNG"],
  "fr":["Pseudo", "Ville", "Accroche", "À propos de moi", "Centres d’intérêt", "Qui j’aimerais rencontrer", "Coordonnées sociales", "Photo", "Nom sur le CV", "Poste recherché", "E-mail", "Téléphone", "Portfolio ou site web", "Niveau", "Durée d’expérience", "Résultats et exemples", "Enregistrer le profil", "Ajouter une photo", "Modifier le profil social", "Modifier le profil professionnel", "Annuler", "Gérer les compétences", "Créer une carte de présentation", "Créer un CV", "Ajouter", "Modifier", "Enregistrer", "Langue des titres", "Modèle de carte", "Aperçu", "Carte de présentation", "Copier le texte", "J’ai vérifié le contenu et je souhaite l’enregistrer ou le copier.", "Seuls les titres changent. Votre texte conserve sa langue d’origine.", "Profil", "Compétences", "Expérience professionnelle", "Projets", "Formation", "Informations complémentaires", "CV", " ans", "Enregistrer PNG", "Enregistrer PDF", "Enregistrer Word", "Enregistrer HTML", "Compétences · ", "", "Poste", "Entreprise ou organisme", "Projet", "Rôle ou organisme", "Diplôme et spécialité", "Établissement", "Changer de photo", "Retirer la photo", "Profil privé · Sur cet appareil", "Comment vous appeler ?", "Entrées", "Faire des rencontres", "Chercher un emploi", "Retrouver mes intérêts", "Retrouver mes compétences", "Expériences, projets et études", "Effacer profil et compétences", "Monter", "Descendre", "Compétence", "Dates", "Détails (un par ligne)", "Supprimer", "Que savez-vous faire ?", "Ajouter manuellement", "Vérifier et ajouter", "Voir l’original", "Aucune nouvelle suggestion", "01 · Contenu à partager", "Carnet de voyage · Carte postale", "Lac · Turquoise", "Soleil · Orange", "Nuit · Bleu marine", "Choisissez un pseudo", "Quel nom afficher sur le CV ?", "Mon profil", "Tout sélectionner", "Tout désélectionner", "Modifier le parcours", "02 · Style et aperçu", "Seule votre sélection apparaît", "Sélection · ", "Relire le texte", "Modifier le profil social", "Modifier le profil professionnel", "Ajouter manuellement", "PNG"],
  "de":["Spitzname", "Stadt", "Kurzvorstellung", "Über mich", "Interessen", "Wen ich kennenlernen möchte", "Persönlicher Kontakt", "Foto", "Name im Lebenslauf", "Wunschposition", "E-Mail", "Telefon", "Portfolio oder Website", "Niveau", "Erfahrung", "Ergebnisse und Beispiele", "Profil speichern", "Foto hinzufügen", "Persönliches Profil bearbeiten", "Berufsprofil bearbeiten", "Abbrechen", "Kenntnisse verwalten", "Kontaktkarte erstellen", "Lebenslauf erstellen", "Hinzufügen", "Bearbeiten", "Speichern", "Sprache der Überschriften", "Kartendesign", "Vorschau", "Kontaktkarte", "Text kopieren", "Ich habe den Inhalt geprüft und möchte ihn speichern oder kopieren.", "Nur die Überschriften ändern sich. Ihr Text bleibt in der Originalsprache.", "Kurzprofil", "Kenntnisse", "Berufserfahrung", "Projekte", "Ausbildung", "Weitere Angaben", "Lebenslauf", " Jahre", "Speichern PNG", "Speichern PDF", "Speichern Word", "Speichern HTML", "Kenntnisse · ", "", "Position", "Firma oder Organisation", "Projektname", "Rolle oder Organisation", "Abschluss und Fach", "Schule", "Foto ändern", "Foto entfernen", "Privat · Nur auf diesem Gerät", "Wie möchtest du heißen?", "Einträge", "Leute kennenlernen", "Jobsuche", "Interessen aus Erinnerungen", "Fähigkeiten aus Erinnerungen", "Beruf, Projekte und Bildung", "Profil und Fähigkeiten löschen", "Nach oben", "Nach unten", "Fähigkeit", "Zeitraum", "Details (eins pro Zeile)", "Eintrag löschen", "Was kannst du gut?", "Manuell hinzufügen", "Prüfen und hinzufügen", "Original anzeigen", "Keine neuen Vorschläge", "01 · Inhalte wählen", "Reisetagebuch · Postkarte", "See · Türkis", "Sonne · Orange", "Nacht · Dunkelblau", "Wähle einen Spitznamen", "Welcher Name soll in den Lebenslauf?", "Zum Profil", "Alle auswählen", "Auswahl aufheben", "Beruf und Ausbildung bearbeiten", "02 · Design und Vorschau", "Nur ausgewählte Inhalte erscheinen", "Auswahl · ", "Text prüfen", "Persönliches Profil bearbeiten", "Berufsprofil bearbeiten", "Manuell hinzufügen", "PNG"],
  "it":["Soprannome", "Città", "Presentazione breve", "Su di me", "Interessi", "Chi vorrei conoscere", "Contatto sociale", "Foto", "Nome sul curriculum", "Ruolo desiderato", "Email", "Telefono", "Portfolio o sito web", "Livello", "Esperienza", "Risultati ed esempi", "Salva profilo", "Aggiungi foto", "Modifica profilo sociale", "Modifica profilo professionale", "Annulla", "Gestisci competenze", "Crea biglietto di presentazione", "Crea curriculum", "Aggiungi", "Modifica", "Salva", "Lingua dei titoli", "Stile del biglietto", "Anteprima", "Biglietto di presentazione", "Copia testo", "Ho verificato i contenuti e voglio salvarli o copiarli.", "Cambiano solo i titoli. I tuoi testi restano nella lingua originale.", "Profilo", "Competenze", "Esperienza lavorativa", "Progetti", "Formazione", "Altre informazioni", "Curriculum", " anni", "Salva PNG", "Salva PDF", "Salva Word", "Salva HTML", "Competenze · ", "", "Posizione", "Azienda o ente", "Progetto", "Ruolo o ente", "Titolo di studio", "Scuola", "Cambia foto", "Rimuovi foto", "Profilo privato · Su questo dispositivo", "Come vuoi farti chiamare?", "Voci", "Conoscere persone", "Cercare lavoro", "Trova interessi nei ricordi", "Trova competenze nei ricordi", "Lavoro, progetti e studi", "Cancella profilo e competenze", "Sposta su", "Sposta giù", "Competenza", "Date", "Dettagli (uno per riga)", "Elimina voce", "Cosa sai fare?", "Aggiungi manualmente", "Verifica e aggiungi", "Vedi originale", "Nessun nuovo suggerimento", "01 · Scegli cosa condividere", "Diario di viaggio · Cartolina", "Lago · Turchese", "Sole · Arancione", "Notte · Blu", "Scegli un soprannome", "Che nome vuoi sul CV?", "Vai al profilo", "Seleziona tutto", "Deseleziona", "Modifica lavoro e studi", "02 · Stile e anteprima", "Appare solo ciò che scegli", "Selezione · ", "Controlla il testo", "Modifica profilo sociale", "Modifica profilo professionale", "Aggiungi manualmente", "PNG"],
  "pt-BR":["Apelido", "Cidade", "Apresentação breve", "Sobre mim", "Interesses", "Quem quero conhecer", "Contato social", "Foto", "Nome no currículo", "Cargo desejado", "E-mail", "Telefone", "Portfólio ou site", "Nível", "Tempo de experiência", "Resultados e exemplos", "Salvar perfil", "Adicionar foto", "Editar perfil social", "Editar perfil profissional", "Cancelar", "Gerenciar habilidades", "Criar cartão social", "Criar currículo", "Adicionar", "Editar", "Salvar", "Idioma dos títulos", "Estilo do cartão", "Prévia", "Cartão social", "Copiar texto", "Revisei o conteúdo e quero salvar ou copiar.", "Só os títulos mudam. Seu texto continua no idioma original.", "Resumo profissional", "Habilidades", "Experiência profissional", "Projetos", "Formação acadêmica", "Informações adicionais", "Currículo", " anos", "Salvar PNG", "Salvar PDF", "Salvar Word", "Salvar HTML", "Habilidades · ", "", "Cargo", "Empresa ou organização", "Projeto", "Função ou organização", "Curso e diploma", "Instituição", "Trocar foto", "Remover foto", "Perfil privado · Neste dispositivo", "Como quer que chamem você?", "Registros", "Conhecer pessoas", "Buscar emprego", "Buscar interesses nas lembranças", "Buscar habilidades nas lembranças", "Trabalho, projetos e estudos", "Limpar perfil e habilidades", "Subir", "Descer", "Habilidade", "Datas", "Detalhes (um por linha)", "Excluir registro", "O que você sabe fazer?", "Adicionar manualmente", "Conferir e adicionar", "Ver original", "Sem novas sugestões", "01 · Escolha o que compartilhar", "Diário de viagem · Cartão-postal", "Lago · Verde-azulado", "Sol · Laranja", "Noite · Azul-marinho", "Escolha um apelido", "Qual nome vai no currículo?", "Meu perfil", "Selecionar tudo", "Limpar seleção", "Editar experiência e formação", "02 · Estilo e prévia", "Só aparece o que você escolher", "Seleção · ", "Conferir texto", "Editar perfil social", "Editar perfil profissional", "Adicionar manualmente", "PNG"],
  "ru":["Псевдоним", "Город", "Кратко обо мне", "Обо мне", "Интересы", "С кем хочу познакомиться", "Контакты для общения", "Фото", "Имя в резюме", "Желаемая должность", "Почта", "Телефон", "Портфолио или сайт", "Уровень", "Стаж", "Результаты и примеры", "Сохранить профиль", "Добавить фото", "Изменить личный профиль", "Изменить рабочий профиль", "Отмена", "Управление навыками", "Создать визитку", "Создать резюме", "Добавить", "Изменить", "Сохранить", "Язык заголовков", "Оформление", "Предпросмотр", "Визитка", "Копировать текст", "Я проверил(а) текст и хочу сохранить или скопировать его.", "Меняются только заголовки. Язык исходного текста сохранится.", "Обо мне", "Навыки", "Опыт работы", "Проекты", "Образование", "Дополнительная информация", "Резюме", " лет", "Сохранить PNG", "Сохранить PDF", "Сохранить Word", "Сохранить HTML", "Навыки · ", "", "Должность", "Компания или организация", "Проект", "Роль или организация", "Специальность и степень", "Учебное заведение", "Заменить фото", "Убрать фото", "Личный профиль · На устройстве", "Как к вам обращаться?", "Записи", "Знакомства", "Поиск работы", "Найти интересы в воспоминаниях", "Найти навыки в воспоминаниях", "Работа, проекты и учёба", "Очистить профиль и навыки", "Выше", "Ниже", "Навык", "Период", "Подробности (по одной на строку)", "Удалить запись", "Что вы умеете?", "Добавить вручную", "Проверить и добавить", "Показать оригинал", "Новых предложений нет", "01 · Выберите данные", "Дневник путешествий · Открытка", "Озеро · Бирюзовый", "Солнце · Оранжевый", "Ночь · Синий", "Выберите псевдоним", "Какое имя указать в резюме?", "Мой профиль", "Выбрать всё", "Снять выделение", "Изменить опыт и образование", "02 · Оформление и просмотр", "Только выбранные данные", "Выбранные данные · ", "Проверить текст", "Изменить личный профиль", "Изменить рабочий профиль", "Добавить вручную", "PNG"],
  "nl":["Bijnaam", "Stad", "Korte introductie", "Over mij", "Interesses", "Wie ik wil ontmoeten", "Sociaal contact", "Foto", "Naam op cv", "Gewenste functie", "E-mail", "Telefoon", "Portfolio of website", "Niveau", "Ervaring", "Resultaten en voorbeelden", "Profiel opslaan", "Foto toevoegen", "Sociaal profiel bewerken", "Werkprofiel bewerken", "Annuleren", "Vaardigheden beheren", "Contactkaart maken", "Cv maken", "Toevoegen", "Bewerken", "Opslaan", "Taal van koppen", "Kaartontwerp", "Voorbeeld", "Contactkaart", "Tekst kopiëren", "Ik heb de inhoud gecontroleerd en wil die opslaan of kopiëren.", "Alleen de koppen veranderen. Je tekst blijft in de oorspronkelijke taal.", "Profiel", "Vaardigheden", "Werkervaring", "Projecten", "Opleiding", "Aanvullende informatie", "Cv", " jaar", "Opslaan PNG", "Opslaan PDF", "Opslaan Word", "Opslaan HTML", "Vaardigheden · ", "", "Functie", "Bedrijf of organisatie", "Project", "Rol of organisatie", "Graad en opleiding", "School", "Foto wijzigen", "Foto verwijderen", "Privéprofiel · Op dit apparaat", "Hoe wil je genoemd worden?", "Items", "Mensen ontmoeten", "Werk zoeken", "Interesses uit herinneringen", "Vaardigheden uit herinneringen", "Werk, projecten en opleiding", "Profiel en vaardigheden wissen", "Omhoog", "Omlaag", "Vaardigheid", "Periode", "Details (één per regel)", "Verwijderen", "Wat kun je goed?", "Handmatig toevoegen", "Controleren en toevoegen", "Origineel tonen", "Geen nieuwe suggesties", "01 · Kies wat je deelt", "Reisdagboek · Ansichtkaart", "Meer · Turkoois", "Zon · Oranje", "Nacht · Marineblauw", "Kies een bijnaam", "Welke naam komt op je cv?", "Mijn profiel", "Alles selecteren", "Selectie wissen", "Werk en opleiding bewerken", "02 · Ontwerp en voorbeeld", "Alleen je selectie verschijnt", "Selectie · ", "Tekst controleren", "Sociaal profiel bewerken", "Werkprofiel bewerken", "Handmatig toevoegen", "PNG"],
  "pl":["Pseudonim", "Miasto", "Krótkie przedstawienie", "O mnie", "Zainteresowania", "Kogo chcę poznać", "Kontakt prywatny", "Zdjęcie", "Imię i nazwisko w CV", "Stanowisko", "E-mail", "Telefon", "Portfolio lub strona", "Poziom", "Staż", "Wyniki i przykłady", "Zapisz profil", "Dodaj zdjęcie", "Edytuj profil prywatny", "Edytuj profil zawodowy", "Anuluj", "Zarządzaj umiejętnościami", "Utwórz wizytówkę", "Utwórz CV", "Dodaj", "Edytuj", "Zapisz", "Język nagłówków", "Styl wizytówki", "Podgląd", "Wizytówka", "Kopiuj tekst", "Po sprawdzeniu treści chcę ją zapisać lub skopiować.", "Zmieniają się tylko nagłówki. Tekst pozostaje w oryginalnym języku.", "Profil zawodowy", "Umiejętności", "Doświadczenie zawodowe", "Projekty", "Wykształcenie", "Dodatkowe informacje", "CV", " lat", "Zapisz PNG", "Zapisz PDF", "Zapisz Word", "Zapisz HTML", "Umiejętności · ", "", "Stanowisko", "Firma lub organizacja", "Projekt", "Rola lub organizacja", "Kierunek i tytuł", "Szkoła", "Zmień zdjęcie", "Usuń zdjęcie", "Profil prywatny · Na tym urządzeniu", "Jak się do Ciebie zwracać?", "Wpisy", "Poznaj ludzi", "Szukaj pracy", "Znajdź zainteresowania we wspomnieniach", "Znajdź umiejętności we wspomnieniach", "Praca, projekty i edukacja", "Wyczyść profil i umiejętności", "W górę", "W dół", "Umiejętność", "Daty", "Szczegóły (po jednym w wierszu)", "Usuń wpis", "Co umiesz robić?", "Dodaj ręcznie", "Sprawdź i dodaj", "Pokaż oryginał", "Brak nowych sugestii", "01 · Wybierz treść", "Dziennik podróży · Pocztówka", "Jezioro · Turkus", "Słońce · Pomarańcz", "Noc · Granat", "Wybierz pseudonim", "Jakie imię podać w CV?", "Mój profil", "Zaznacz wszystko", "Wyczyść wybór", "Edytuj pracę i edukację", "02 · Styl i podgląd", "Widać tylko Twój wybór", "Wybrane dane · ", "Sprawdź tekst", "Edytuj profil prywatny", "Edytuj profil zawodowy", "Dodaj ręcznie", "PNG"],
  "tr":["Takma ad", "Şehir", "Kısa tanıtım", "Hakkımda", "İlgi alanları", "Tanışmak istediklerim", "Sosyal iletişim", "Fotoğraf", "Özgeçmişteki ad", "Hedef pozisyon", "E-posta", "Telefon", "Portföy veya web sitesi", "Seviye", "Deneyim", "Sonuçlar ve örnekler", "Profili kaydet", "Fotoğraf ekle", "Sosyal profili düzenle", "Kariyer profilini düzenle", "İptal", "Becerileri yönet", "Tanıtım kartı oluştur", "Özgeçmiş oluştur", "Ekle", "Düzenle", "Kaydet", "Başlık dili", "Kart tasarımı", "Önizleme", "Tanıtım kartı", "Metni kopyala", "İçeriği kontrol ettim, kaydetmek veya kopyalamak istiyorum.", "Yalnızca başlıklar değişir. Metniniz yazdığınız dilde kalır.", "Özet", "Beceriler", "İş deneyimi", "Projeler", "Eğitim", "Ek bilgiler", "Özgeçmiş", " yıl", "Kaydet PNG", "Kaydet PDF", "Kaydet Word", "Kaydet HTML", "Beceriler · ", "", "Unvan", "Şirket veya kurum", "Proje", "Rol veya kurum", "Bölüm ve derece", "Okul", "Fotoğrafı değiştir", "Fotoğrafı kaldır", "Özel profil · Bu cihazda", "Size nasıl hitap edelim?", "Kayıtlar", "Yeni insanlarla tanış", "İş ara", "Anılardan ilgi alanı bul", "Anılardan beceri bul", "İş, projeler ve eğitim", "Profili ve becerileri temizle", "Yukarı", "Aşağı", "Beceri", "Tarihler", "Ayrıntılar (her satıra bir tane)", "Kaydı sil", "Neler yapabilirsiniz?", "Elle ekle", "Kontrol et ve ekle", "Aslını göster", "Yeni öneri yok", "01 · Paylaşacaklarını seç", "Gezi günlüğü · Kartpostal", "Göl · Turkuaz", "Güneş · Turuncu", "Gece · Lacivert", "Takma ad seç", "Özgeçmişte hangi ad olsun?", "Profilim", "Tümünü seç", "Seçimi temizle", "İş ve eğitimi düzenle", "02 · Tasarım ve önizleme", "Yalnızca seçilenler görünür", "Seçilenler · ", "Metni kontrol et", "Sosyal profili düzenle", "Kariyer profilini düzenle", "Elle ekle", "PNG"],
  "id":["Nama panggilan", "Kota", "Perkenalan singkat", "Tentang saya", "Minat", "Yang ingin saya temui", "Kontak sosial", "Foto", "Nama di CV", "Posisi tujuan", "Email", "Telepon", "Portofolio atau situs", "Tingkat", "Pengalaman", "Hasil dan contoh", "Simpan profil", "Tambah foto", "Edit profil sosial", "Edit profil kerja", "Batal", "Kelola keahlian", "Buat kartu perkenalan", "Buat CV", "Tambah", "Edit", "Simpan", "Bahasa judul", "Desain kartu", "Pratinjau", "Kartu perkenalan", "Salin teks", "Saya sudah memeriksa dan siap menyimpan atau menyalin konten.", "Hanya judul yang berubah. Teks tetap dalam bahasa asli.", "Profil", "Keahlian", "Pengalaman kerja", "Proyek", "Pendidikan", "Informasi tambahan", "Daftar riwayat hidup", " tahun", "Simpan PNG", "Simpan PDF", "Simpan Word", "Simpan HTML", "Keahlian · ", "", "Jabatan", "Perusahaan atau organisasi", "Proyek", "Peran atau organisasi", "Gelar dan jurusan", "Sekolah", "Ganti foto", "Hapus foto", "Profil pribadi · Di perangkat ini", "Apa nama panggilan Anda?", "Entri", "Cari teman", "Cari kerja", "Cari minat dari kenangan", "Cari keahlian dari kenangan", "Pekerjaan, proyek, dan pendidikan", "Hapus profil dan keahlian", "Naik", "Turun", "Keahlian", "Tanggal", "Detail (satu per baris)", "Hapus entri", "Apa keahlian Anda?", "Tambah manual", "Periksa dan tambah", "Lihat asli", "Belum ada saran baru", "01 · Pilih isi", "Jurnal perjalanan · Kartu pos", "Danau · Toska", "Mentari · Jingga", "Malam · Biru tua", "Pilih nama panggilan", "Nama apa yang ditulis di CV?", "Profil saya", "Pilih semua", "Batal pilih", "Edit pekerjaan dan pendidikan", "02 · Desain dan pratinjau", "Hanya pilihan Anda yang tampil", "Pilihan · ", "Periksa teks", "Edit profil sosial", "Edit profil kerja", "Tambah manual", "PNG"],
  "vi":["Biệt danh", "Thành phố", "Giới thiệu ngắn", "Về tôi", "Sở thích", "Người muốn gặp", "Liên hệ cá nhân", "Ảnh", "Tên trong CV", "Vị trí mong muốn", "Email", "Điện thoại", "Hồ sơ hoặc trang web", "Trình độ", "Kinh nghiệm", "Kết quả và ví dụ", "Lưu hồ sơ", "Thêm ảnh", "Sửa hồ sơ cá nhân", "Sửa hồ sơ nghề nghiệp", "Hủy", "Quản lý kỹ năng", "Tạo thẻ giới thiệu", "Tạo CV", "Thêm", "Sửa", "Lưu", "Ngôn ngữ tiêu đề", "Kiểu thẻ", "Xem trước", "Thẻ giới thiệu", "Sao chép văn bản", "Tôi đã kiểm tra và muốn lưu hoặc sao chép nội dung.", "Chỉ tiêu đề thay đổi. Nội dung giữ nguyên ngôn ngữ ban đầu.", "Giới thiệu", "Kỹ năng", "Kinh nghiệm làm việc", "Dự án", "Học vấn", "Thông tin bổ sung", "CV", " năm", "Lưu PNG", "Lưu PDF", "Lưu Word", "Lưu HTML", "Kỹ năng · ", "", "Chức danh", "Công ty hoặc tổ chức", "Tên dự án", "Vai trò hoặc tổ chức", "Chuyên ngành và bằng cấp", "Trường", "Đổi ảnh", "Xóa ảnh", "Hồ sơ riêng · Trên thiết bị này", "Bạn muốn được gọi là gì?", "Mục", "Kết bạn", "Tìm việc", "Tìm sở thích từ kỷ niệm", "Tìm kỹ năng từ kỷ niệm", "Công việc, dự án và học vấn", "Xóa hồ sơ và kỹ năng", "Lên", "Xuống", "Kỹ năng", "Thời gian", "Chi tiết (mỗi dòng một ý)", "Xóa mục", "Bạn làm tốt việc gì?", "Thêm thủ công", "Kiểm tra và thêm", "Xem bản gốc", "Không có gợi ý mới", "01 · Chọn nội dung", "Nhật ký du lịch · Bưu thiếp", "Hồ · Xanh ngọc", "Nắng · Cam", "Đêm · Xanh đậm", "Chọn biệt danh", "Dùng tên gì trên CV?", "Hồ sơ của tôi", "Chọn tất cả", "Bỏ chọn", "Sửa công việc và học vấn", "02 · Thiết kế và xem trước", "Chỉ hiện nội dung đã chọn", "Đã chọn · ", "Xem lại văn bản", "Sửa hồ sơ cá nhân", "Sửa hồ sơ nghề nghiệp", "Thêm thủ công", "PNG"],
  "th":["ชื่อเล่น", "เมือง", "แนะนำตัวสั้น ๆ", "เกี่ยวกับฉัน", "ความสนใจ", "คนที่อยากพบ", "ช่องทางติดต่อ", "รูปถ่าย", "ชื่อในประวัติ", "ตำแหน่งที่ต้องการ", "อีเมล", "โทรศัพท์", "ผลงานหรือเว็บไซต์", "ระดับทักษะ", "ประสบการณ์", "ผลงานและตัวอย่าง", "บันทึกโปรไฟล์", "เพิ่มรูป", "แก้ไขข้อมูลส่วนตัว", "แก้ไขข้อมูลสมัครงาน", "ยกเลิก", "จัดการทักษะ", "สร้างบัตรแนะนำตัว", "สร้างประวัติการทำงาน", "เพิ่ม", "แก้ไข", "บันทึก", "ภาษาหัวข้อ", "รูปแบบบัตร", "ดูตัวอย่าง", "บัตรแนะนำตัว", "คัดลอกข้อความ", "ตรวจสอบเนื้อหาแล้วและพร้อมบันทึกหรือคัดลอก", "เปลี่ยนเฉพาะหัวข้อ ข้อความของคุณยังคงเป็นภาษาเดิม", "ประวัติย่อ", "ทักษะ", "ประสบการณ์ทำงาน", "โครงการ", "การศึกษา", "ข้อมูลเพิ่มเติม", "ประวัติการทำงาน", " ปี", "บันทึก PNG", "บันทึก PDF", "บันทึก Word", "บันทึก HTML", "ทักษะ · ", "", "ตำแหน่ง", "บริษัทหรือองค์กร", "ชื่อโครงการ", "บทบาทหรือองค์กร", "สาขาและวุฒิ", "สถานศึกษา", "เปลี่ยนรูป", "ลบรูป", "โปรไฟล์ส่วนตัว · ในอุปกรณ์นี้", "อยากให้เรียกคุณว่าอะไร", "รายการ", "หาเพื่อน", "หางาน", "ค้นหาความสนใจจากความทรงจำ", "ค้นหาทักษะจากความทรงจำ", "งาน โครงการ และการศึกษา", "ล้างโปรไฟล์และทักษะ", "ขึ้น", "ลง", "ทักษะ", "ช่วงเวลา", "รายละเอียด (บรรทัดละข้อ)", "ลบรายการ", "คุณถนัดอะไร", "เพิ่มเอง", "ตรวจสอบและเพิ่ม", "ดูต้นฉบับ", "ไม่มีคำแนะนำใหม่", "01 · เลือกสิ่งที่จะแชร์", "บันทึกเดินทาง · โปสการ์ด", "ริมทะเลสาบ · เขียวอมฟ้า", "แสงแดด · ส้ม", "กลางคืน · กรมท่า", "เลือกชื่อเล่น", "ใช้ชื่ออะไรในเรซูเม่", "โปรไฟล์ของฉัน", "เลือกทั้งหมด", "ล้างการเลือก", "แก้ไขงานและการศึกษา", "02 · รูปแบบและตัวอย่าง", "แสดงเฉพาะที่เลือก", "รายการที่เลือก · ", "ตรวจข้อความ", "แก้ไขข้อมูลส่วนตัว", "แก้ไขข้อมูลสมัครงาน", "เพิ่มเอง", "PNG"],
  "hi":["उपनाम", "शहर", "छोटा परिचय", "मेरे बारे में", "रुचियाँ", "किससे मिलना है", "सामाजिक संपर्क", "फ़ोटो", "बायोडाटा में नाम", "वांछित पद", "ईमेल", "फ़ोन", "पोर्टफ़ोलियो या वेबसाइट", "स्तर", "अनुभव", "नतीजे और उदाहरण", "प्रोफ़ाइल सहेजें", "फ़ोटो जोड़ें", "निजी प्रोफ़ाइल बदलें", "पेशेवर प्रोफ़ाइल बदलें", "रद्द करें", "कौशल प्रबंधित करें", "परिचय कार्ड बनाएँ", "बायोडाटा बनाएँ", "जोड़ें", "बदलें", "सहेजें", "शीर्षकों की भाषा", "कार्ड डिज़ाइन", "पूर्वावलोकन", "परिचय कार्ड", "टेक्स्ट कॉपी करें", "मैंने सामग्री देख ली है और इसे सहेजने या कॉपी करने के लिए तैयार हूँ।", "सिर्फ़ शीर्षक बदलेंगे। मूल सामग्री की भाषा वही रहेगी।", "परिचय", "कौशल", "कार्य अनुभव", "परियोजनाएँ", "शिक्षा", "अतिरिक्त जानकारी", "बायोडाटा", " वर्ष", "सहेजें PNG", "सहेजें PDF", "सहेजें Word", "सहेजें HTML", "कौशल · ", "", "पद", "कंपनी या संस्था", "प्रोजेक्ट", "भूमिका या संस्था", "डिग्री और विषय", "शिक्षण संस्थान", "फ़ोटो बदलें", "फ़ोटो हटाएँ", "निजी प्रोफ़ाइल · इस डिवाइस पर", "आपको किस नाम से पुकारें?", "प्रविष्टियाँ", "लोगों से मिलें", "नौकरी खोजें", "यादों से रुचियाँ खोजें", "यादों से कौशल खोजें", "काम, प्रोजेक्ट और शिक्षा", "प्रोफ़ाइल और कौशल मिटाएँ", "ऊपर", "नीचे", "कौशल", "तारीखें", "विवरण (हर पंक्ति में एक)", "प्रविष्टि मिटाएँ", "आप क्या कर सकते हैं?", "खुद जोड़ें", "जाँचकर जोड़ें", "मूल देखें", "कोई नया सुझाव नहीं", "01 · क्या साझा करना है चुनें", "यात्रा डायरी · पोस्टकार्ड", "झील · फ़िरोज़ी", "धूप · नारंगी", "रात · गहरा नीला", "उपनाम चुनें", "रिज़्यूमे पर कौन सा नाम लिखें?", "मेरी प्रोफ़ाइल", "सभी चुनें", "चयन हटाएँ", "काम और शिक्षा बदलें", "02 · डिज़ाइन और झलक", "सिर्फ़ चुनी हुई जानकारी दिखेगी", "चुनी जानकारी · ", "पाठ जाँचें", "निजी प्रोफ़ाइल बदलें", "पेशेवर प्रोफ़ाइल बदलें", "खुद जोड़ें", "PNG"],
  "ar":["الاسم المستعار", "المدينة", "نبذة قصيرة", "نبذة عني", "الاهتمامات", "من أودّ التعرف إليه", "وسيلة التواصل", "الصورة", "الاسم في السيرة الذاتية", "الوظيفة المستهدفة", "البريد الإلكتروني", "الهاتف", "ملف الأعمال أو الموقع", "المستوى", "مدة الخبرة", "النتائج والأمثلة", "حفظ الملف", "إضافة صورة", "تعديل الملف الاجتماعي", "تعديل الملف المهني", "إلغاء", "إدارة المهارات", "إنشاء بطاقة تعارف", "إنشاء سيرة ذاتية", "إضافة", "تعديل", "حفظ", "لغة العناوين", "تصميم البطاقة", "معاينة", "بطاقة تعارف", "نسخ النص", "راجعت المحتوى وأوافق على حفظه أو نسخه.", "تتغير العناوين فقط ويبقى النص بلغته الأصلية.", "نبذة عني", "المهارات", "الخبرة العملية", "المشاريع", "التعليم", "معلومات إضافية", "السيرة الذاتية", " سنوات", "حفظ PNG", "حفظ PDF", "حفظ Word", "حفظ HTML", "المهارات · ", "", "المسمى الوظيفي", "الشركة أو المؤسسة", "اسم المشروع", "الدور أو المؤسسة", "الشهادة والتخصص", "المؤسسة التعليمية", "تغيير الصورة", "إزالة الصورة", "ملف خاص · على هذا الجهاز", "بأي اسم نناديك؟", "السجلات", "تعارف", "البحث عن عمل", "استخرج الاهتمامات من الذكريات", "استخرج المهارات من الذكريات", "العمل والمشاريع والتعليم", "مسح الملف والمهارات", "لأعلى", "لأسفل", "المهارة", "الفترة", "التفاصيل (كل بند في سطر)", "حذف السجل", "ماذا تجيد؟", "إضافة يدويًا", "مراجعة وإضافة", "عرض الأصل", "لا اقتراحات جديدة", "01 · اختر ما تشاركه", "يوميات سفر · بطاقة بريدية", "البحيرة · فيروزي", "الشمس · برتقالي", "الليل · كحلي", "اختر اسمًا مستعارًا", "ما الاسم الذي سيظهر في السيرة؟", "ملفي الشخصي", "تحديد الكل", "إلغاء التحديد", "تعديل العمل والتعليم", "02 · التصميم والمعاينة", "تظهر اختياراتك فقط", "البيانات المختارة · ", "مراجعة النص", "تعديل الملف الاجتماعي", "تعديل الملف المهني", "إضافة يدويًا", "PNG"],
  "sv":["Smeknamn", "Stad", "Kort presentation", "Om mig", "Intressen", "Vem jag vill träffa", "Social kontakt", "Foto", "Namn på CV", "Önskad tjänst", "E-post", "Telefon", "Portfolio eller webbplats", "Nivå", "Erfarenhet", "Resultat och exempel", "Spara profil", "Lägg till foto", "Redigera social profil", "Redigera yrkesprofil", "Avbryt", "Hantera kompetenser", "Skapa kontaktkort", "Skapa CV", "Lägg till", "Redigera", "Spara", "Rubrikspråk", "Kortdesign", "Förhandsvisa", "Kontaktkort", "Kopiera text", "Jag har granskat innehållet och vill spara eller kopiera det.", "Bara rubrikerna ändras. Din text behåller sitt ursprungliga språk.", "Profil", "Kompetenser", "Arbetslivserfarenhet", "Projekt", "Utbildning", "Övriga uppgifter", "CV", " år", "Spara PNG", "Spara PDF", "Spara Word", "Spara HTML", "Kompetenser · ", "", "Befattning", "Företag eller organisation", "Projekt", "Roll eller organisation", "Examen och ämne", "Skola", "Byt foto", "Ta bort foto", "Privat profil · På enheten", "Vad vill du bli kallad?", "Poster", "Träffa människor", "Söka jobb", "Hitta intressen i minnen", "Hitta färdigheter i minnen", "Arbete, projekt och utbildning", "Rensa profil och färdigheter", "Upp", "Ned", "Färdighet", "Datum", "Detaljer (en per rad)", "Ta bort post", "Vad kan du?", "Lägg till manuellt", "Granska och lägg till", "Visa original", "Inga nya förslag", "01 · Välj vad du vill dela", "Resedagbok · Vykort", "Sjö · Turkos", "Solsken · Orange", "Natt · Marinblå", "Välj smeknamn", "Vilket namn ska stå på ditt CV?", "Min profil", "Markera alla", "Avmarkera", "Redigera arbete och utbildning", "02 · Design och förhandsvisning", "Bara ditt urval visas", "Valda uppgifter · ", "Granska text", "Redigera social profil", "Redigera yrkesprofil", "Lägg till manuellt", "PNG"]
}).map(([code,row])=>[code,Object.fromEntries(keys.map((k,i)=>[k,row[i]]))]));
window.createPersonalPages = api => {
 const {el,div,row,stack,card,grid,spread,sm,note,tag,accent,h,h3,p,brief,more,btn,light,ghost,field,
        input,area,check,choose,close,modal,verify,empty,tell,error,view,rpc:request,go,lookup}=api;
 function mount(route){
 const locale=window.MLB?.lang||'en';
 const glue=/^(zh|ja)/.test(locale)?'':' ';
 const separator=locale==='ar'?'، ':glue?', ':'、';
 const tr=key=>{
   if(locale==='zh-CN'||locale==='zh')return key;
   const override=translations[locale]?.[key]; if(override!==undefined)return override;
   const common=window.MLB?.t?.(key);
   return (common && common!==key)?common:(english[key]??key)
 };
 async function rpc(...args){try{return await request(...args)}catch(e){throw new Error(tr(e.message))}}
 const action=(verb,group)=>tr(verb)+glue+(locale==='en'?{skills:'skill',experience:'work experience',projects:'project',education:'education'}[group]:labels[group]);
 const labels={
  nickname:tr('昵称'),city:tr('城市'),tagline:tr('一句话介绍'),bio:tr('关于我'),interests:tr('兴趣爱好'),looking:tr('想认识的人'),contact:tr('交友联系方式'),photo:tr('照片'),
  name:tr('简历姓名'),role:tr('目标岗位'),email:tr('邮箱'),phone:tr('电话'),site:tr('作品集或个人主页'),summary:tr('个人简介'),extras:tr('证书、语言及其他'),
  skills:tr('技能'),experience:tr('工作经历'),projects:tr('项目经历'),education:tr('教育经历'),level:tr('熟练程度'),years:tr('使用年限'),proof:tr('成果和例子')};
 const fields={
  nickname:[tr('希望大家怎么称呼你？'),45],city:[tr('只填城市即可'),80],tagline:[tr('用一句话给人留下印象'),100],
  bio:[tr('平时喜欢做什么？一个小细节就能让人记住你。'),500,4],interests:[tr('徒步、摄影、咖啡（用顿号或逗号分隔）'),200,2],
  looking:[tr('想一起做什么？也可以写下期待的关系。'),240,3],contact:[tr('可选，建议用公开的社交账号'),120],
  name:[tr('希望招聘方看到的姓名'),80],role:[tr('打算应聘的岗位'),140],email:[tr('填写可公开的工作邮箱'),180],
  phone:[tr('电话及区号'),48],site:[tr('作品集、个人主页或 LinkedIn'),300],
  summary:[tr('擅长的工作、做过的项目和带来的变化。请只填能核实的内容。'),1400,4],extras:[tr('证书名称、语言水平或奖项，每行一项'),1200,3]};
 const base=['nickname','city','tagline','bio','interests','looking','contact'];
 const job=['name','role','city','email','phone','site','summary','extras'];
 const groups=['experience','projects','education'];
 const headings={experience:[tr('职位'),tr('公司或组织'),tr('做了哪些工作？每行写一项成果。')],
  projects:[tr('项目名称'),tr('担任角色或组织'),tr('做了什么、怎么做的、解决了什么问题？')],
  education:[tr('专业与学历'),tr('学校'),tr('课程、奖项或在校项目（可留空）')]};
 function control(id,value){
  const [hint,limit,lines]=fields[id],box=lines?area(hint,value,lines,limit):input(hint,value,limit);
  box.name=id;return box
 }
 const pillars=(name,count)=>div('pc-count',el('b','',String(count)),sm(name));
 const avatar=d=>{if(!d.photo)return div('pc-avatar pc-monogram',Array.from(d.nickname||d.name||tr('我'))[0]);
  const img=el('img','pc-avatar');img.alt=tr('信息卡头像');img.src=d.photo;return img};
  const root=div('stack pc-shell',sm(tr('正在读取本机信息卡…')));view.append(root);
  let rev,data;
  async function put(patch,message=tr('已在本机保存。')){
   const saved=await rpc('profilePut',{revision:rev,profile:{...data,...patch}});
   rev=saved.revision;data=saved.profile;close();paint();tell(message)
  }
  function paint(){
   if(!root.isConnected)return;
   root.replaceChildren();
   if(route==='profile')profile();
   else if(route==='skills')skills();
   else edition(route==='social')
  }
  async function load(){
   const got=await rpc('profileRead');
   if(!root.isConnected)return;
   rev=got.revision;data=got.profile;paint()
  }
  load().catch(e=>{if(root.isConnected)root.replaceChildren(note(e.message),light(tr('重新加载'),load))});
  function editInfo(social,initial={}){
   const keys=social?base:job,v={},panels=[];
   let photo=data.photo;
   for(const key of keys)v[key]=control(key,initial[key]??data[key]);
   function pair(a,b){return grid(field(labels[a],v[a]),field(labels[b],v[b]))}
   const save=btn(tr('保存资料'),async()=>{
     const patch=Object.fromEntries(keys.map(k=>[k,v[k].value]));
     if(social)patch.photo=photo;
     await put(patch)
   });
   if(social){
    const face=row();
    function paintPhoto(){
     face.replaceChildren(avatar({photo,nickname:v.nickname.value}),light(photo?tr('更换照片'):tr('添加照片'),async()=>{
      const result=await rpc('pickMedia');if(result.cancelled)return;
      if(result.mime!=='image/jpeg')throw new Error(tr('头像请选择 JPG、PNG 或 HEIC 照片。'));
      photo='data:image/jpeg;base64,'+result.data;paintPhoto();
     }));
     if(photo)face.append(ghost(tr('移除照片'),()=>{photo='';paintPhoto()}))
    }
    paintPhoto();
    panels.push(face,pair('nickname','city'),field(labels.tagline,v.tagline),field(labels.bio,v.bio),
      field(labels.interests,v.interests),field(labels.looking,v.looking),field(labels.contact,v.contact))
   }else panels.push(pair('name','role'),pair('city','email'),pair('phone','site'),field(labels.summary,v.summary),field(labels.extras,v.extras));
   modal(social?tr('编辑交友资料'):tr('编辑求职资料'),sm(tr('只填愿意保留的部分。城市可两边共用，导出时分别勾选。')),...panels,
    div('sticky',row(save,ghost(tr('取消'),close))))
  }
  function profile(){
   const who=data.nickname||data.name;
   root.append(div('hero pc-intro',spread(row(avatar(data),stack(accent(tr('私人资料　 /　仅在本机')),h(who||tr('从一个称呼开始')))),
    row(pillars(tr('技能'),data.skills.length),pillars(tr('经历'),groups.reduce((n,g)=>n+data[g].length,0)))),
    p(data.tagline||tr('填一次资料，给朋友和招聘方看不同的内容。')),
    row(light(tr('编辑交友资料'),()=>editInfo(true)),light(tr('编辑求职资料'),()=>editInfo(false)),btn(tr('管理技能'),()=>go('skills'),'line'))));
   const summary=(title,keys,desc,label,to)=>{
    const lines=keys.filter(k=>data[k]).map(k=>div('pc-pair',sm(labels[k]),div('quote',brief(data[k],106))));
    return card(accent(title),...(lines.length?lines:[p(desc)]),row(light(label,()=>go(to))))
   };
   root.append(grid(summary(tr('交朋友'),['nickname','interests','looking'],tr('留一个昵称，写下最近喜欢的事。'),tr('做交友卡片'),'social'),
    summary(tr('找工作'),['name','role','summary'],tr('从目标职位和做过的事开始。'),tr('生成简历'),'resume')),
    row(light(tr('从回忆找兴趣'),()=>ideas('interest')),light(tr('从回忆找技能'),()=>ideas('skill'))),
    h(tr('工作、项目和教育')),sm(tr('按希望对方阅读的顺序排列。每次做简历时，都能单独选取。')));
   for(const group of groups)collection(group);
   const foot=stack(sm(tr('手动保存的资料独立于自传，删除原回忆不会删除已确认的资料。导出的文件由你保管。')));
   if(rev)foot.append(btn(tr('清空信息卡和技能'),()=>verify(foot,tr('这会删除所有资料、照片、技能和经历。已另存的文件与原回忆不受影响。'),async()=>{
     const cleared=await rpc('profileClear',{revision:rev,confirmed:true});
     rev=cleared.revision;data=cleared.profile;paint();tell(tr('已清空信息卡和技能。'))
   }),'warn'));
   root.append(foot)
  }
  function collection(group){
   const arr=data[group],isSkill=group==='skills';
   const panel=card(spread(h3(labels[group]+'　'+arr.length),light(action('添加',group),()=>editRow(group))));
   arr.forEach((r,i)=>{
    const title=isSkill?r.name:r.title||r.org;
    const detail=isSkill?r.proof:r.detail;
    const info=isSkill?[r.level,r.years&&(/^\d+(\.\d+)?$/.test(r.years)?r.years+(locale==='en'&&r.years==='1'?' year':tr(' 年')):r.years)]:[r.title&&r.org,r.period];
    const change=async delta=>{
      const next=arr.slice();[next[i+delta],next[i]]=[next[i],next[i+delta]];
      await put({[group]:next},tr('已调整顺序。'))
    };
    panel.append(div('sep'),spread(row(h3(title),...info.filter(Boolean).map(tag)),
     row(i>0?ghost(tr('上移'),()=>change(-1)):null,i<arr.length-1?ghost(tr('下移'),()=>change(1)):null,
     light(tr('编辑'),()=>editRow(group,i)))));
    if(detail)panel.append(div('quote thin',detail))
   });
   root.append(panel)
  }
  function editRow(group,index=-1,idea=''){
   const arr=data[group],current=arr[index]||{},skill=group==='skills';
   const form=stack(),v={};
   function get(key,label,hint,limit,n=0){
     const value=current[key]||(key==='name'?idea:'');
     const box=n?area(hint,value,n,limit):input(hint,value,limit);box.name=key;v[key]=box;return field(label,box)
   }
   if(skill)form.append(get('name',tr('技能名称'),tr('例如 Python、剪辑、项目管理'),80),
     grid(get('level',tr('熟练程度'),tr('能独立完成、熟练等'),48),get('years',tr('使用年限'),tr('如 3 年或 6 个月'),40)),
     get('proof',tr('成果和例子'),tr('具体用在什么地方？带来了什么变化？可留空。'),600,4),
     sm(tr('交友卡只展示名称。简历可另选熟练程度、年限和成果。')));
   else {
    const [a,b,c]=headings[group];
    form.append(grid(get('title',a,a,150),get('org',b,b,180)),get('period',tr('时间'),tr('2022.06 – 至今'),90),
     get('detail',tr('具体内容（每行一项）'),c,3600,6))
   }
   const bar=row(btn(action('保存',group),async()=>{
    const entry=Object.fromEntries(Object.entries(v).map(([k,t])=>[k,t.value]));
    const next=arr.slice();next[index>=0?index:arr.length]=entry;await put({[group]:next})
   }),ghost(tr('取消'),close));
   if(index>=0)bar.append(btn(tr('删除这项'),()=>verify(form,tr('只从信息卡中移除这一项，已另存的文件不会改变。'),async()=>{
    await put({[group]:arr.filter((_,j)=>j!==index)},tr('已移除。'))
   }),'warn'));
   modal(action(index>=0?'编辑':'添加',group),form,div('sticky',bar))
  }
  function skills(){
   root.append(div('hero',accent(tr('技能清单　 /　')+data.skills.length+tr(' 项')),h(tr('你能做什么？')),
    p(tr('写下技能和一件用它做成的事。交友时展示爱好和特长，求职时可以带上成果。')),
    row(light(tr('手动添加技能'),()=>editRow('skills')),btn(tr('从回忆找技能'),()=>ideas('skill'),'line'))));
   collection('skills');
   root.append(row(light(tr('做交友卡片'),()=>go('social')),light(tr('生成简历'),()=>go('resume'))))
  }
  async function ideas(kind){
   const skill=kind==='skill';
   const {ideas}=await rpc('profileSuggest');
   const existing=skill?data.skills.map(s=>s.name):data.interests.split(/[,，、،;；؛\n]/);
   const found=ideas.filter(a=>a.kind===kind&&!existing.some(b=>b.trim().toLowerCase()===a.name.toLowerCase()));
   const list=stack();
   for(const a of found){
    const story=lookup(a.source);
    if(!story||story.hidden||story.quiz)continue;
    list.append(card(spread(h3(a.name),light(tr('核对并添加'),()=>skill?editRow('skills',-1,a.name):
     editInfo(true,{interests:[data.interests,a.name].filter(Boolean).join(separator)}))),
     more(tr('查看原话'),div('quote',story.text))))
   }
   modal(skill?tr('从回忆找技能'):tr('从回忆找兴趣'),
    sm(tr('根据你写过的话在本机找线索。只带入名称，核对并保存后才加入，不推测年限和水平。')),
    list.childElementCount?list:empty(tr('暂时没有新线索'),tr('只识别部分明确表述。你也可以直接填写。'),
      light(skill?tr('添加技能'):tr('编辑交友资料'),()=>skill?editRow('skills'):editInfo(true))))
  }
  function edition(social){
   const mode=social?'social':'resume';
   const selector=stack(),preview=div('stack pc-proof'),options=card(accent(tr('01　选择本次展示的内容')));
   const keys=social?base.concat('photo'):job;
   const identity=social?'nickname':'name';
   const goBase=light(social?tr('编辑交友资料'):tr('编辑求职资料'),()=>editInfo(social));
   const lang=choose(window.MLB?.languages||fallbackLanguages,locale);
   const theme=choose([['journal',tr('旅行手帐 · 明信片')],['lake',tr('湖畔 · 青绿')],['sun',tr('晴日 · 暖橙')],['ink',tr('夜色 · 深蓝')]],'journal');
   const section=social?tr('交友卡片'):tr('简历');
   const previewLabel=locale==='en'?(social?'Preview social card':'Preview résumé'):tr('预览')+glue+section;
   root.append(spread(sm(social?tr('可保存为图片或复制文字，不会代你发送。'):tr('可导出 PDF、Word 或网页，也能复制文字。')),goBase));
   if(!data[identity]){
    root.append(empty(social?tr('给自己选个昵称'):tr('简历上希望用什么名字？'),
      social?tr('先写昵称和一句介绍，也可以加张照片。姓名和求职联系方式不会自动用在这里。'):
      tr('填好姓名和个人简介，再选择适合这个岗位的技能、项目或经历。'),
      btn(social?tr('填写交友资料'):tr('填写求职资料'),()=>editInfo(social)),light(tr('去我的信息卡'),()=>go('profile'))));return
   }
   const picks=Object.create(null),subfields=Object.create(null),lists={};
   for(const k of keys){
    if(!data[k])continue;
    const [label,box]=check('',!['city','email','phone','site','contact','photo'].includes(k));
    label.classList.add('pc-field');
    box.name=k;label.append(stack(h3(labels[k]),k==='photo'?avatar(data):sm(brief(data[k],120))));
    picks[k]=box;options.append(label)
   }
   selector.append(options);
   for(const group of (social?['skills']:['skills',...groups])){
    const arr=data[group];
    if(!arr.length)continue;
    const pane=card(h3(labels[group])),list=stack();lists[group]=[];
    for(const r of arr){
     const [label,box]=check('',false);
     const title=r.name||[r.title,r.org,r.period].filter(Boolean).join(' · ');
     label.classList.add('pc-field');label.append(stack(p(title),r.detail?sm(brief(r.detail,90)):null));
     list.append(label);lists[group].push(box)
    }
    const toggle=(on)=>{for(const b of lists[group])b.checked=on;invalidate()};
    pane.append(row(ghost(tr('全选'),()=>toggle(true)),ghost(tr('取消选择'),()=>toggle(false))),list);
    if(group==='skills'&&!social){
     pane.append(sm(tr('同时带上所选技能的哪些内容？')));
     for(const k of ['level','years','proof']){
      const [label,box]=check(labels[k],false);subfields[k]=box;pane.append(label)
     }
    }
    selector.append(pane)
   }
   selector.append(row(ghost(tr('管理技能'),()=>go('skills')),social?null:ghost(tr('编辑工作和教育经历'),()=>go('profile'))));
   const settings=card(accent(tr('02　样式与预览')),field(tr('栏目语言'),lang),social?field(tr('卡片样式'),theme):null,
      sm(tr('只切换栏目名称，请用希望对方读到的语言填写正文。')));
   selector.append(settings);
   const click=btn(previewLabel,show);
   selector.append(div('pc-float',click));
   root.append(div('pc-columns',selector,preview));
   let last=0;
   function invalidate(){
    last++;preview.replaceChildren(div('pc-blank',accent(social?tr('PNG　 /　文字'):'PDF　 /　Word　 /　HTML'),
     h(tr('只展示你选的内容')),p(social?tr('照片、城市和联系方式需要单独选择。选中的技能只显示名称。'):tr('按岗位挑选经历和技能。邮箱、电话和作品集需要单独选择。')),
     light(previewLabel,show)))
   }
   selector.addEventListener('change',invalidate);
   invalidate();
   const checked=all=>Object.keys(all).filter(k=>all[k].checked);
   async function show(){
    const request={revision:rev,mode,lang:lang.value,theme:theme.value,fields:checked(picks),skillFields:checked(subfields),
     groups:Object.fromEntries(Object.entries(lists).map(([name,boxes])=>[name,boxes.flatMap((b,i)=>b.checked?[i]:[])]))};
    const ticket=++last;
    const result=await rpc('profileScan',request);
    if(!root.isConnected||ticket!==last)return;
    const parts=[],canvas=social?await window.drawSocialCard(result.preview):null;
    if(!root.isConnected||ticket!==last)return;
    const f=result.preview;
    if(canvas){
     canvas.className='pc-poster';canvas.setAttribute('aria-label',tr('所选内容生成的交友卡片'));
     parts.push(canvas)
    }else{
     const paper=div('pc-paper');paper.lang=lang.value;paper.dir=lang.value==='ar'?'rtl':'ltr';
     for(const line of result.lines)paper.append(div('pc-'+line.style, line.text, line.meta?el('span','',line.meta):null,
       line.date?el('small','',line.date):null));
     parts.push(paper)
    }
    if(result.warnings.length)parts.push(note(tr('请核对这些可能涉及隐私的内容：')+result.warnings.map(tr).join(separator)+tr('。选中后会按原文保留。')));
    if(social&&f.photo)parts.push(sm(tr('请检查照片中的人脸和背景。复制文字不会带上照片。')));
    if(!social&&!f.email&&!f.phone&&!f.site)parts.push(note(tr('未选联系方式。如果希望对方能联系你，可以勾选邮箱或电话。')));
    const [ok,box]=check(tr('我已核对这些内容，可以另存或复制。'));
    const actions=row();
    async function publish(format){
     if(ticket!==last||!box.checked)throw new Error(tr('请先核对并勾选确认。'));
     const args={...request,confirmed:true,format,stamp:result.stamp};
     if(format==='png'){
      const uri=await window.socialCardPNG(canvas);
      if(!uri.startsWith('data:image/png;base64,'))throw new Error(tr('图片没有生成，请重试。'));
      args.image=uri.slice(uri.indexOf(',')+1)
     }
     if(!root.isConnected||ticket!==last||!box.checked)throw new Error(tr('选项有变动，请重新预览。'));
     const out=await rpc('profileExport',args);
     if(out.saved)tell(format==='copy'?tr('已复制所选文字，请只粘贴到你信任的地方。'):tr('已另存到本机。'))
    }
    for(const [kind,title] of (social?[['png',tr('保存为 PNG')]]:[['pdf',tr('保存 PDF')],['docx',tr('保存 Word')],['html',tr('保存网页')]]))
     actions.append(btn(title,()=>publish(kind)));
    actions.append(light(tr('复制文字'),()=>publish('copy')));
    const lock=()=>actions.querySelectorAll('button').forEach(button=>button.disabled=!box.checked);
    box.addEventListener('change',lock);lock();
    const controls=card(ok,actions,sm(tr('用新文件名存到本机「下载」文件夹。修改信息卡不会更新已生成的副本。')));
    preview.replaceChildren(accent(tr('本次对外内容　 /　')+section),...parts,more(tr('查看要复制的文字'),div('quote',result.plain)),controls);
    preview.scrollIntoView({block:'start'})
   }
  }
 }
 return Object.fromEntries(['profile','skills','social','resume'].map(page=>[page,()=>mount(page)]))
};
})();
