"""Local print-edition vocabulary. These labels never alter authored text or stable bookmarks."""
from typing import NamedTuple


class BookLabels(NamedTuple):
    life: str
    memoir: str
    contents: str
    empty: str
    hint: str
    chapters: str
    topics: str
    start: str
    chapter_no: str
    next_chapter: str
    cover: str
    story: str
    collection: str
    timeline: str
    family: str
    comparison: str
    memories: str
    undated: str
    pair: str
    letter: str
    entry: str
    dear: str
    part: str
    following: str
    hidden: str
    photo: str
    audio: str


# Cover and navigation (11), selected-edition copy (13), masking and media (3).
LABELS = {
    "en": BookLabels(*(
        "My Life|A memoir|Contents|Your first page is waiting.|Share a memory in a connected chat and add -t at the end. Open this book again to read it.|Chapters|Topics|Start reading|Chapter {}|Next chapter|Back to cover|"
        "My Story|Selected memories|A timeline|For my family|Then and now|Memories|Date unknown|Two memories|Letter {}|Story {}|Dear family|Memory {}|Next story|"
        "[redacted]|Photo accompanying this memory|Listen to the recording").split("|")),
    "zh-CN": BookLabels(*(
        "我的人生|自传|目录|这本书里还没有内容。|在已接入的聊天里说一件自己的事，末尾加上 -t 再发送。重新打开这本书，就能看到保存的故事。|章|个主题|从第一章读起|第{}章|下一章|回到封面|"
        "我的故事|回忆选集|按时间讲|致我的家人|回头看变化|段回忆|时间未定|两段回忆|第 {} 封信|第 {} 篇|亲爱的家人|片段 {}|下一篇|"
        "〔已隐去〕|随文照片|听原声").split("|")),
    "zh-TW": BookLabels(*(
        "我的人生|自傳|目錄|這本書還沒有內容。|在已連結的聊天中分享一段回憶，在句末加上 -t 再傳送。重新打開這本書，就能讀到剛才的故事。|章|個主題|從第一章讀起|第{}章|下一章|回到封面|"
        "我的故事|回憶選集|依時間順序|給我的家人|回顧改變|段回憶|時間未定|兩段回憶|第 {} 封信|第 {} 篇|親愛的家人|片段 {}|下一篇|"
        "〔已隱藏〕|隨文照片|聆聽錄音").split("|")),
    "ja": BookLabels(*(
        "私の人生|自伝|目次|最初のページはまだ白紙です。|連携したチャットで思い出を書き、末尾に -t を付けて送信してください。本を開き直すと、その思い出が読めます。|章|テーマ|読み始める|第{}章|次の章|表紙に戻る|"
        "私の物語|思い出の選集|時系列で読む|家族へ|あの頃と今|思い出|日付不明|二つの思い出|{} 通目の手紙|第{}話|家族のみんなへ|思い出 {}|次の話|"
        "〔非表示〕|思い出の写真|録音を聴く").split("|")),
    "ko": BookLabels(*(
        "나의 인생|자서전|목차|아직 첫 페이지가 비어 있습니다.|연결된 채팅에 추억을 쓰고 끝에 -t를 붙여 보내세요. 책을 다시 열면 저장된 이야기를 읽을 수 있어요.|장|주제|읽기 시작|제{}장|다음 장|표지로|"
        "나의 이야기|추억 모음|시간순으로|가족에게|그때와 지금|추억|날짜 미상|두 가지 추억|편지 {}|이야기 {}|사랑하는 가족에게|추억 {}|다음 이야기|"
        "[가림]|추억 사진|녹음 듣기").split("|")),
    "es": BookLabels(*(
        "Mi vida|Memorias|Índice|Tu primera página está en blanco.|Cuenta un recuerdo en un chat conectado y añade -t al final. Vuelve a abrir el libro para leerlo.|Capítulos|Temas|Empezar a leer|Capítulo {}|Capítulo siguiente|Volver a la portada|"
        "Mi historia|Recuerdos escogidos|En orden cronológico|Para mi familia|Antes y ahora|Recuerdos|Sin fecha|Dos recuerdos|Carta {}|Relato {}|Querida familia|Recuerdo {}|Siguiente relato|"
        "[oculto]|Foto del recuerdo|Escuchar la grabación").split("|")),
    "fr": BookLabels(*(
        "Ma vie|Mémoires|Sommaire|La première page est encore blanche.|Racontez un souvenir dans une conversation liée et ajoutez -t à la fin. Rouvrez le livre pour le lire.|Chapitres|Thèmes|Commencer|Chapitre {}|Chapitre suivant|Couverture|"
        "Mon histoire|Souvenirs choisis|Au fil du temps|À ma famille|Hier et aujourd’hui|Souvenirs|Sans date|Deux souvenirs|Lettre {}|Récit {}|Chère famille|Souvenir {}|Récit suivant|"
        "[masqué]|Photo du souvenir|Écouter l’enregistrement").split("|")),
    "de": BookLabels(*(
        "Mein Leben|Erinnerungen|Inhalt|Die erste Seite ist noch leer.|Erzähle in einem verbundenen Chat von einer Erinnerung und füge am Ende -t hinzu. Öffne das Buch erneut, um sie zu lesen.|Kapitel|Themen|Lesen|Kapitel {}|Nächstes Kapitel|Zum Einband|"
        "Meine Geschichte|Ausgewählte Erinnerungen|Im Lauf der Zeit|Für meine Familie|Damals und heute|Erinnerungen|Ohne Datum|Zwei Erinnerungen|Brief {}|Geschichte {}|Liebe Familie|Erinnerung {}|Nächste Geschichte|"
        "[verdeckt]|Foto zur Erinnerung|Aufnahme anhören").split("|")),
    "it": BookLabels(*(
        "La mia vita|Memorie|Indice|La prima pagina è ancora vuota.|Racconta un ricordo in una chat collegata e aggiungi -t alla fine. Riapri il libro per leggerlo.|Capitoli|Temi|Inizia a leggere|Capitolo {}|Capitolo successivo|Copertina|"
        "La mia storia|Ricordi scelti|In ordine di tempo|Alla mia famiglia|Ieri e oggi|Ricordi|Senza data|Due ricordi|Lettera {}|Racconto {}|Cara famiglia|Ricordo {}|Racconto successivo|"
        "[nascosto]|Foto del ricordo|Ascolta la registrazione").split("|")),
    "pt-BR": BookLabels(*(
        "Minha vida|Memórias|Sumário|A primeira página ainda está em branco.|Conte uma lembrança em uma conversa conectada e acrescente -t ao final. Abra o livro de novo para ler.|Capítulos|Temas|Começar a ler|Capítulo {}|Próximo capítulo|Voltar à capa|"
        "Minha história|Lembranças escolhidas|Em ordem cronológica|Para minha família|Antes e agora|Lembranças|Sem data|Duas lembranças|Carta {}|História {}|Querida família|Lembrança {}|Próxima história|"
        "[oculto]|Foto da lembrança|Ouvir a gravação").split("|")),
    "ru": BookLabels(*(
        "Моя жизнь|Мемуары|Содержание|Первая страница пока пуста.|Поделитесь воспоминанием в подключённом чате и добавьте в конце -t. Снова откройте книгу, чтобы прочитать его.|Главы|Темы|Начать чтение|Глава {}|Следующая глава|К обложке|"
        "Моя история|Избранные воспоминания|По порядку лет|Моей семье|Тогда и сейчас|Воспоминания|Без даты|Два воспоминания|Письмо {}|Рассказ {}|Дорогие мои|Воспоминание {}|Следующий рассказ|"
        "[скрыто]|Фотография к рассказу|Слушать запись").split("|")),
    "nl": BookLabels(*(
        "Mijn leven|Memoires|Inhoud|De eerste pagina is nog leeg.|Deel een herinnering in een gekoppelde chat en zet -t aan het einde. Open dit boek opnieuw om je verhaal te lezen.|Hoofdstukken|Onderwerpen|Begin met lezen|Hoofdstuk {}|Volgend hoofdstuk|Naar de omslag|"
        "Mijn verhaal|Gekozen herinneringen|In tijdsvolgorde|Voor mijn familie|Toen en nu|Herinneringen|Geen datum|Twee herinneringen|Brief {}|Verhaal {}|Lieve familie|Herinnering {}|Volgend verhaal|"
        "[afgeschermd]|Foto bij het verhaal|Opname beluisteren").split("|")),
    "pl": BookLabels(*(
        "Moje życie|Wspomnienia|Spis treści|Pierwsza strona jest pusta.|Opisz wspomnienie na połączonym czacie i dodaj -t na końcu. Otwórz książkę ponownie, aby je przeczytać.|Rozdziały|Tematy|Zacznij czytać|Rozdział {}|Następny rozdział|Do okładki|"
        "Moja historia|Wybrane wspomnienia|Chronologicznie|Dla mojej rodziny|Wtedy i dziś|Wspomnienia|Bez daty|Dwa wspomnienia|List {}|Historia {}|Kochani|Wspomnienie {}|Następna historia|"
        "[ukryto]|Zdjęcie do wspomnienia|Odtwórz nagranie").split("|")),
    "tr": BookLabels(*(
        "Hayatım|Anılarım|İçindekiler|İlk sayfa henüz boş.|Bağlı bir sohbette bir anınızı anlatın ve sonuna -t ekleyin. Okumak için kitabı yeniden açın.|Bölümler|Konular|Okumaya başla|Bölüm {}|Sonraki bölüm|Kapağa dön|"
        "Hikâyem|Seçme anılar|Tarih sırasıyla|Aileme|O zaman ve şimdi|Anılar|Tarihsiz|İki anı|Mektup {}|Hikâye {}|Sevgili ailem|Anı {}|Sonraki hikâye|"
        "[gizlendi]|Anı fotoğrafı|Kaydı dinle").split("|")),
    "id": BookLabels(*(
        "Hidupku|Memoar|Daftar isi|Halaman pertama masih kosong.|Ceritakan sebuah kenangan di obrolan yang terhubung dan tambahkan -t di akhir. Buka kembali buku ini untuk membacanya.|Bab|Topik|Mulai membaca|Bab {}|Bab berikutnya|Ke sampul|"
        "Kisahku|Kenangan pilihan|Urutan waktu|Untuk keluargaku|Dulu dan kini|Kenangan|Tanpa tanggal|Dua kenangan|Surat {}|Kisah {}|Keluargaku tersayang|Kenangan {}|Kisah berikutnya|"
        "[disamarkan]|Foto kenangan|Dengarkan rekaman").split("|")),
    "vi": BookLabels(*(
        "Cuộc đời tôi|Hồi ký|Mục lục|Trang đầu tiên vẫn còn trống.|Kể một kỷ niệm trong cuộc trò chuyện đã kết nối và thêm -t ở cuối. Mở lại cuốn sách để đọc.|Chương|Chủ đề|Bắt đầu đọc|Chương {}|Chương tiếp|Về trang bìa|"
        "Câu chuyện của tôi|Kỷ niệm chọn lọc|Theo thời gian|Gửi gia đình tôi|Xưa và nay|Kỷ niệm|Chưa rõ ngày|Hai kỷ niệm|Lá thư {}|Câu chuyện {}|Gia đình thân yêu|Kỷ niệm {}|Câu chuyện tiếp|"
        "[đã ẩn]|Ảnh kỷ niệm|Nghe bản ghi âm").split("|")),
    "th": BookLabels(*(
        "ชีวิตของฉัน|บันทึกชีวิต|สารบัญ|หน้าแรกยังว่างอยู่|เล่าความทรงจำในแชตที่เชื่อมต่อไว้แล้วเติม -t ต่อท้าย จากนั้นเปิดหนังสืออีกครั้งเพื่ออ่าน|บท|หัวข้อ|เริ่มอ่าน|บทที่ {}|บทถัดไป|กลับไปที่ปก|"
        "เรื่องของฉัน|ความทรงจำที่เลือก|ตามลำดับเวลา|ถึงครอบครัว|วันนั้นกับวันนี้|ความทรงจำ|ไม่ทราบวันที่|สองความทรงจำ|จดหมายฉบับที่ {}|เรื่องที่ {}|ถึงครอบครัวที่รัก|ความทรงจำที่ {}|เรื่องถัดไป|"
        "[ปกปิดแล้ว]|ภาพความทรงจำ|ฟังเสียงบันทึก").split("|")),
    "hi": BookLabels(*(
        "मेरा जीवन|संस्मरण|विषय सूची|पहला पन्ना अभी खाली है।|जुड़ी हुई चैट में कोई याद लिखें और अंत में -t जोड़ें। पढ़ने के लिए किताब फिर से खोलें।|अध्याय|विषय|पढ़ना शुरू करें|अध्याय {}|अगला अध्याय|मुखपृष्ठ पर लौटें|"
        "मेरी कहानी|चुनी हुई यादें|समय के क्रम में|मेरे परिवार के लिए|तब और अब|यादें|तारीख़ अज्ञात|दो यादें|पत्र {}|कहानी {}|प्रिय परिवार|याद {}|अगली कहानी|"
        "[छिपाया गया]|याद से जुड़ी तस्वीर|रिकॉर्डिंग सुनें").split("|")),
    "ar": BookLabels(*(
        "حياتي|مذكرات|الفهرس|لا تزال الصفحة الأولى فارغة.|اكتب ذكرى في محادثة متصلة وأضف \u2066-t\u2069 في النهاية. افتح الكتاب مرة أخرى لقراءتها.|الفصول|المواضيع|ابدأ القراءة|الفصل {}|الفصل التالي|العودة إلى الغلاف|"
        "قصتي|ذكريات مختارة|حسب التسلسل الزمني|إلى عائلتي|بين الأمس واليوم|الذكريات|التاريخ غير معروف|ذكريان|الرسالة {}|القصة {}|عائلتي العزيزة|الذكرى {}|القصة التالية|"
        "[محجوب]|صورة الذكرى|استمع إلى التسجيل").split("|")),
    "sv": BookLabels(*(
        "Mitt liv|Memoarer|Innehåll|Första sidan är fortfarande tom.|Skriv ett minne i en ansluten chatt och lägg till -t på slutet. Öppna boken igen för att läsa det.|Kapitel|Ämnen|Börja läsa|Kapitel {}|Nästa kapitel|Till omslaget|"
        "Min berättelse|Utvalda minnen|I tidsordning|Till min familj|Då och nu|Minnen|Utan datum|Två minnen|Brev {}|Berättelse {}|Kära familj|Minne {}|Nästa berättelse|"
        "[dolt]|Foto från minnet|Lyssna på inspelningen").split("|")),
}

# Stable keys are shared with recap and existing generated bookmarks. Each cell
# is a fixed display heading, never a string to replace in somebody's memory.
CHAPTER_KEYS = ("roots", "journey", "work", "people", "days", "choices", "pages", "future")
_CHAPTERS = {
    "en": "Childhood|Places I’ve been|My working life|Family and friends|Everyday life|What matters to me|Other memories|Looking ahead",
    "zh-CN": "小时候|去过的地方|做过的工作|家人和朋友|日常生活|我看重什么|其他回忆|以后的打算",
    "zh-TW": "小時候|去過的地方|做過的工作|家人和朋友|日常生活|我重視什麼|其他回憶|未來的打算",
    "ja": "子どもの頃|訪れた場所|これまでの仕事|家族と友人|日々の暮らし|大切にしていること|その他の思い出|これからのこと",
    "ko": "어린 시절|가 본 곳|내가 해 온 일|가족과 친구|일상|소중히 여기는 것|다른 추억|앞으로의 계획",
    "es": "Mi infancia|Lugares que visité|Mi vida laboral|Familia y amigos|Mi día a día|Lo que me importa|Otros recuerdos|Planes de futuro",
    "fr": "Mon enfance|Lieux visités|Ma vie professionnelle|Famille et amis|Mon quotidien|Ce qui compte pour moi|Autres souvenirs|Mes projets",
    "de": "Meine Kindheit|Orte meiner Reisen|Mein Berufsleben|Familie und Freunde|Mein Alltag|Was mir wichtig ist|Weitere Erinnerungen|Meine Pläne",
    "it": "La mia infanzia|Luoghi visitati|Il mio lavoro|Famiglia e amici|La vita di ogni giorno|Ciò che conta per me|Altri ricordi|Progetti futuri",
    "pt-BR": "Minha infância|Lugares que visitei|Minha vida profissional|Família e amigos|Meu dia a dia|O que importa para mim|Outras lembranças|Planos para o futuro",
    "ru": "Моё детство|Мои поездки|Моя работа|Семья и друзья|Мои будни|Что мне важно|Другие воспоминания|Планы на будущее",
    "nl": "Mijn jeugd|Waar ik geweest ben|Mijn werk|Familie en vrienden|Het dagelijks leven|Wat ik belangrijk vind|Andere herinneringen|Mijn plannen",
    "pl": "Dzieciństwo|Odwiedzone miejsca|Moja praca|Rodzina i przyjaciele|Codzienne życie|Co jest dla mnie ważne|Inne wspomnienia|Plany na przyszłość",
    "tr": "Çocukluğum|Gittiğim yerler|İş hayatım|Ailem ve arkadaşlarım|Günlük hayatım|Değer verdiklerim|Diğer anılarım|Gelecek planlarım",
    "id": "Masa kecilku|Tempat yang kukunjungi|Pekerjaanku|Keluarga dan teman|Keseharianku|Hal yang penting bagiku|Kenangan lain|Rencana ke depan",
    "vi": "Tuổi thơ|Những nơi đã đến|Công việc của tôi|Gia đình và bạn bè|Cuộc sống thường ngày|Điều tôi coi trọng|Kỷ niệm khác|Dự định tương lai",
    "th": "วัยเด็ก|สถานที่ที่เคยไป|ชีวิตการทำงาน|ครอบครัวและเพื่อน|ชีวิตประจำวัน|สิ่งที่ฉันให้ความสำคัญ|ความทรงจำอื่น ๆ|แผนในอนาคต",
    "hi": "मेरा बचपन|मेरी यात्राएँ|मेरा काम|परिवार और दोस्त|रोज़मर्रा की ज़िंदगी|मेरे लिए क्या ज़रूरी है|दूसरी यादें|आगे की योजनाएँ",
    "ar": "طفولتي|أماكن زرتها|حياتي المهنية|العائلة والأصدقاء|حياتي اليومية|ما يهمني|ذكريات أخرى|خططي للمستقبل",
    "sv": "Min barndom|Platser jag besökt|Mitt arbetsliv|Familj och vänner|Min vardag|Det som är viktigt för mig|Andra minnen|Mina planer",
}
CHAPTERS = {lang: dict(zip(CHAPTER_KEYS, names.split("|"))) for lang, names in _CHAPTERS.items()}

# The first row of each group uses the original section IDs, in memoir.TOPICS
# order, with the duplicate paper boats section listed once.
_TOPIC_ROWS = {
    "zh-CN": (
        "纸船|家里的声音|上学的时候|小时候吃的东西|院子里|父亲|母亲|老家|小时候的事|"
        "火车上|坐飞机|住过的地方|海边|坐船|行李|出门在外|"
        "第一份工作|修东西|自己做生意|采访和录音|同事和搭档|离开一份工作|工作里的事|"
        "外公|外婆|爷爷|奶奶|我和女儿|我和儿子|和孩子在一起|我和爸爸|我和妈妈|我和爱人|我和朋友|我的老师|身边的人|"
        "早上|周末|厨房里|一日三餐|咖啡|走路和跑步|球场上|拍照|看书和写字|我听见的声音|晚上|我的日常|"
        "怎么处理旧东西|答应过的事|我做的决定|我的底线|怎么和人相处|我看重的事|"
        "上学的事|旧照片|写信和收信|我还记得的事|我想留下什么|写给你的话|再见面的时候|还想去的地方|我的愿望"),
    "en": (
        "Paper boats|Sounds of home|School days|Childhood meals|In the yard|My father|My mother|Back home|Growing up|"
        "On the train|Flying|Places I’ve lived|By the sea|By boat|What I packed|Away from home|"
        "My first job|Fixing things|Starting a business|Interviews and recordings|The people I worked with|Leaving a job|At work|"
        "Mum’s father|Mum’s mother|Dad’s father|Dad’s mother|My daughter and me|My son and me|Time with the children|Dad and me|Mum and me|My partner and me|My friends and me|My teachers|People in my life|"
        "Mornings|Weekends|In the kitchen|Mealtimes|Coffee|Walking and running|On the course|Taking photos|Reading and writing|Sounds I remember|Evenings|My routine|"
        "What I kept|Promises I made|Decisions I made|My boundaries|Getting along|My priorities|"
        "My studies|Old photos|Letters|What I still remember|What I hope to leave behind|A note for you|When we meet again|Places I still want to visit|My hopes"),
    "zh-TW": (
        "紙船|家裡的聲音|上學的時候|小時候吃的東西|院子裡|父親|母親|老家|小時候的事|"
        "火車上|搭飛機|住過的地方|海邊|搭船|行李|出門在外|"
        "第一份工作|修東西|自己做生意|採訪和錄音|同事與夥伴|離開一份工作|工作裡的事|"
        "外公|外婆|爺爺|奶奶|我和女兒|我和兒子|和孩子在一起|我和爸爸|我和媽媽|我和另一半|我和朋友|我的老師|身邊的人|"
        "早上|週末|廚房裡|一日三餐|咖啡|走路和跑步|球場上|拍照|看書和寫字|我聽見的聲音|晚上|我的日常|"
        "怎麼處理舊東西|答應過的事|我做的決定|我的底線|怎麼和人相處|我重視的事|"
        "上學的事|舊照片|寫信和收信|我還記得的事|我想留下什麼|寫給你的話|再見面的時候|還想去的地方|我的願望"),
    "ja": (
        "紙の船|家の音|学校の日々|子どもの頃の食事|庭で|父|母|ふるさと|幼い頃|"
        "列車の中|飛行機で|暮らした場所|海辺|船で|荷物|旅先で|"
        "初めての仕事|修理|独立開業|取材と録音|同僚と仲間|仕事を辞めた時|職場で|"
        "母方の祖父|母方の祖母|父方の祖父|父方の祖母|娘と私|息子と私|子どもたちと|父と私|母と私|パートナーと私|友人と私|先生たち|身近な人たち|"
        "朝|週末|台所|食卓|コーヒー|散歩とランニング|球場で|写真を撮る|読書と執筆|心に残る音|夜|いつもの一日|"
        "古い物の行方|約束|自分で決めたこと|譲れないこと|人との付き合い|大切なこと|"
        "学びの日々|古い写真|手紙|今も覚えていること|残したいもの|あなたへ|再会の日|行ってみたい場所|私の願い"),
    "ko": (
        "종이배|집에서 들리던 소리|학창 시절|어릴 때 먹던 음식|마당에서|아버지|어머니|고향|어린 날|"
        "기차에서|비행기 여행|살았던 곳|바닷가|배를 타고|짐 꾸리기|여행지에서|"
        "첫 직장|수리|창업|인터뷰와 녹음|직장 동료|퇴사|일터에서|"
        "외할아버지|외할머니|친할아버지|친할머니|딸과 나|아들과 나|아이들과 함께|아빠와 나|엄마와 나|동반자와 나|친구와 나|선생님|주변 사람들|"
        "아침|주말|부엌에서|식사 시간|커피|걷기와 달리기|경기장에서|사진 찍기|독서와 글쓰기|기억에 남는 소리|저녁|나의 하루|"
        "오래된 물건|약속|내가 내린 결정|내가 지키는 선|사람들과 어울리기|소중한 일|"
        "공부하던 시절|옛 사진|편지|아직 기억나는 일|남기고 싶은 것|너에게|다시 만날 때|가 보고 싶은 곳|나의 바람"),
    "es": (
        "Barcos de papel|Sonidos de casa|La escuela|Comidas de infancia|En el patio|Mi padre|Mi madre|Mis raíces|Primeros años|"
        "En tren|En avión|Donde viví|Junto al mar|En barco|Mi equipaje|Lejos de casa|"
        "Mi primer trabajo|Reparaciones|Mi propio negocio|Entrevistas y grabaciones|Compañeros de trabajo|Dejar un trabajo|En el trabajo|"
        "Abuelo materno|Abuela materna|Abuelo paterno|Abuela paterna|Mi hija y yo|Mi hijo y yo|Con los niños|Papá y yo|Mamá y yo|Mi pareja y yo|Mis amigos y yo|Mis maestros|Gente cercana|"
        "Mañanas|Fines de semana|En la cocina|A la mesa|Café|Caminar y correr|En el campo|Fotografía|Leer y escribir|Sonidos que recuerdo|Noches|Mi rutina|"
        "Los objetos de antes|Mis promesas|Mis decisiones|Mis límites|La convivencia|Mis prioridades|"
        "Mis estudios|Fotos antiguas|Cartas|Lo que recuerdo|Mi legado|Para ti|Al volver a vernos|Viajes pendientes|Mis deseos"),
    "fr": (
        "Bateaux en papier|Les sons de la maison|L’école|Les repas de mon enfance|Dans la cour|Mon père|Ma mère|Chez moi|Mes jeunes années|"
        "En train|En avion|Mes anciens chez-moi|Au bord de la mer|En bateau|Mes bagages|Loin de chez moi|"
        "Mon premier emploi|Les réparations|Mon entreprise|Entretiens et enregistrements|Mes collègues|Quitter un emploi|Au travail|"
        "Grand-père maternel|Grand-mère maternelle|Grand-père paternel|Grand-mère paternelle|Ma fille et moi|Mon fils et moi|Avec les enfants|Papa et moi|Maman et moi|Ma vie de couple|Mes amis et moi|Mes professeurs|Mon entourage|"
        "Le matin|Le week-end|En cuisine|À table|Le café|Marche et course|Sur le terrain|La photographie|Lire et écrire|Les sons dont je me souviens|Le soir|Mes habitudes|"
        "Les vieux objets|Mes promesses|Mes décisions|Mes limites|Vivre ensemble|Mes priorités|"
        "Mes études|Vieilles photos|Les lettres|Ce dont je me souviens|Ce que je veux transmettre|Quelques mots pour toi|Nos retrouvailles|Les lieux à découvrir|Mes souhaits"),
    "de": (
        "Papierschiffe|Klänge von zu Hause|Schulzeit|Essen in meiner Kindheit|Im Hof|Mein Vater|Meine Mutter|Meine Heimat|Kindheitserinnerungen|"
        "Im Zug|Im Flugzeug|Wo ich gewohnt habe|Am Meer|Auf dem Schiff|Mein Gepäck|Unterwegs|"
        "Mein erster Job|Reparaturen|Mein eigenes Geschäft|Interviews und Aufnahmen|Mein Team|Abschied vom Job|Bei der Arbeit|"
        "Opa mütterlicherseits|Oma mütterlicherseits|Opa väterlicherseits|Oma väterlicherseits|Meine Tochter und ich|Mein Sohn und ich|Mit den Kindern|Papa und ich|Mama und ich|Meine Partnerschaft|Mein Freundeskreis|Meine Lehrkräfte|Menschen um mich herum|"
        "Morgens|Wochenenden|In der Küche|Mahlzeiten|Kaffee|Gehen und Laufen|Auf dem Platz|Fotografieren|Lesen und Schreiben|Vertraute Klänge|Abends|Mein Tagesablauf|"
        "Alte Dinge|Meine Versprechen|Meine Entscheidungen|Meine Grenzen|Miteinander|Meine Prioritäten|"
        "Meine Ausbildung|Alte Fotos|Briefe|Was mir geblieben ist|Was ich weitergeben möchte|Für dich|Unser Wiedersehen|Meine Reiseziele|Meine Wünsche"),
    "it": (
        "Barchette di carta|I suoni di casa|A scuola|Cibi d’infanzia|In cortile|Mio padre|Mia madre|Le mie origini|I primi anni|"
        "In treno|In aereo|Dove ho vissuto|Al mare|In barca|Il bagaglio|Fuori casa|"
        "Il mio primo lavoro|Riparazioni|La mia attività|Interviste e registrazioni|I colleghi|Lasciare un lavoro|Sul lavoro|"
        "Nonno materno|Nonna materna|Nonno paterno|Nonna paterna|Mia figlia e io|Mio figlio e io|Con i bambini|Papà e io|Mamma e io|La mia vita di coppia|Gli amici|I miei insegnanti|Chi mi è vicino|"
        "La mattina|Il fine settimana|In cucina|A tavola|Il caffè|Camminare e correre|In campo|Fotografia|Lettura e scrittura|I suoni che ricordo|La sera|Le mie abitudini|"
        "Le vecchie cose|Le promesse|Le mie decisioni|I miei limiti|La convivenza|Le mie priorità|"
        "I miei studi|Vecchie foto|Lettere|Quello che ricordo|Cosa vorrei lasciare|Per te|Quando ci rivedremo|Luoghi da visitare|I miei desideri"),
    "pt-BR": (
        "Barquinhos de papel|Sons de casa|Na escola|Comidas da infância|No quintal|Meu pai|Minha mãe|Minhas raízes|Meus primeiros anos|"
        "De trem|De avião|Onde morei|À beira-mar|De barco|Minha bagagem|Longe de casa|"
        "Meu primeiro emprego|Consertos|Meu próprio negócio|Entrevistas e gravações|Meus colegas|Deixar um emprego|No trabalho|"
        "Avô materno|Avó materna|Avô paterno|Avó paterna|Minha filha e eu|Meu filho e eu|Com as crianças|Papai e eu|Mamãe e eu|Minha vida a dois|Meus amigos e eu|Meus professores|Gente próxima|"
        "Manhãs|Fins de semana|Na cozinha|À mesa|Café|Caminhada e corrida|Em campo|Fotografia|Leitura e escrita|Sons que lembro|Noites|Minha rotina|"
        "Coisas antigas|Minhas promessas|Minhas decisões|Meus limites|Convívio|Minhas prioridades|"
        "Meus estudos|Fotos antigas|Cartas|O que ainda lembro|O que quero deixar|Para você|Nosso reencontro|Lugares a conhecer|Meus desejos"),

    "ru": (
        "Бумажные кораблики|Звуки дома|Школьные годы|Вкус детства|Во дворе|Отец|Мама|Родной дом|Детские годы|"
        "В поезде|В самолёте|Мои прежние дома|У моря|На воде|Багаж|Вдали от дома|"
        "Первая работа|Ремонт|Своё дело|Интервью и записи|Коллеги|Уход с работы|На работе|"
        "Мамин отец|Мамина мама|Папин отец|Папина мама|Мы с дочкой|Мы с сыном|С детьми|Мы с папой|Мы с мамой|Мы вдвоём|Мы с друзьями|Учителя|Близкие люди|"
        "Утро|Выходные|На кухне|За столом|Кофе|Прогулки и бег|На поле|Фотография|Чтение и письмо|Знакомые звуки|Вечера|Мой день|"
        "Старые вещи|Обещания|Мои решения|Мои границы|Отношения|Мои приоритеты|"
        "Учёба|Старые фотографии|Письма|То, что я помню|Что я хочу оставить|Тебе|Когда мы встретимся|Куда я хочу поехать|Мои желания"),
    "nl": (
        "Papieren bootjes|Geluiden van thuis|Op school|Eten van vroeger|Op het erf|Mijn vader|Mijn moeder|Mijn ouderlijk huis|Mijn jonge jaren|"
        "Met de trein|Met het vliegtuig|Waar ik woonde|Aan zee|Met de boot|Mijn bagage|Van huis|"
        "Mijn eerste baan|Reparaties|Mijn eigen zaak|Interviews en opnamen|Collega’s|Afscheid van een baan|Op het werk|"
        "Opa van moederskant|Oma van moederskant|Opa van vaderskant|Oma van vaderskant|Mijn dochter en ik|Mijn zoon en ik|Met de kinderen|Papa en ik|Mama en ik|Mijn partner en ik|Mijn vrienden en ik|Mijn leraren|De mensen om me heen|"
        "Ochtenden|Weekenden|In de keuken|Aan tafel|Koffie|Wandelen en hardlopen|Op het veld|Fotograferen|Lezen en schrijven|Vertrouwde geluiden|Avonden|Mijn dagritme|"
        "Oude spullen|Beloften|Mijn keuzes|Mijn grenzen|Omgaan met elkaar|Mijn prioriteiten|"
        "Mijn studie|Oude foto’s|Brieven|Wat ik me herinner|Wat ik wil nalaten|Voor jou|Als we elkaar weerzien|Waar ik nog heen wil|Mijn wensen"),
    "pl": (
        "Papierowe łódki|Dźwięki domu|Szkolne lata|Smaki dzieciństwa|Na podwórku|Ojciec|Matka|Rodzinny dom|Dziecięce lata|"
        "W pociągu|Samolotem|Dawne domy|Nad morzem|Na łodzi|Bagaż|Poza domem|"
        "Pierwsza praca|Naprawy|Własna firma|Wywiady i nagrania|Współpracownicy|Odejście z pracy|W pracy|"
        "Dziadek ze strony mamy|Babcia ze strony mamy|Dziadek ze strony taty|Babcia ze strony taty|Moja córka i ja|Mój syn i ja|Z dziećmi|Tata i ja|Mama i ja|Życie we dwoje|Z przyjaciółmi|Nauczyciele|Bliscy|"
        "Poranki|Weekendy|W kuchni|Przy stole|Kawa|Spacery i bieganie|Na boisku|Fotografia|Czytanie i pisanie|Znajome dźwięki|Wieczory|Rytm dnia|"
        "Stare rzeczy|Obietnice|Moje decyzje|Moje granice|Relacje z ludźmi|Moje priorytety|"
        "Nauka|Stare zdjęcia|Listy|Co jeszcze pamiętam|Co chcę zostawić|Do ciebie|Gdy znów się spotkamy|Dokąd chcę pojechać|Moje marzenia"),
    "tr": (
        "Kâğıt gemiler|Evin sesleri|Okul yılları|Çocukluk yemekleri|Bahçede|Babam|Annem|Memleketim|Küçükken|"
        "Trende|Uçakta|Yaşadığım yerler|Deniz kenarında|Teknede|Bagajım|Evden uzakta|"
        "İlk işim|Onarımlar|Kendi işim|Röportajlar ve kayıtlar|İş arkadaşlarım|İşten ayrılmak|İş yerinde|"
        "Annemin babası|Anneannem|Babamın babası|Babaannem|Kızım ve ben|Oğlum ve ben|Çocuklarla|Babam ve ben|Annem ve ben|Hayat arkadaşım ve ben|Arkadaşlarım ve ben|Öğretmenlerim|Yakınlarım|"
        "Sabahları|Hafta sonları|Mutfakta|Sofrada|Kahve|Yürüyüş ve koşu|Sahada|Fotoğraf çekmek|Okumak ve yazmak|Hatırladığım sesler|Akşamlar|Günlük düzenim|"
        "Eski eşyalar|Verdiğim sözler|Aldığım kararlar|Sınırlarım|İnsanlarla ilişkilerim|Önceliklerim|"
        "Eğitimim|Eski fotoğraflar|Mektuplar|Hatırımda kalanlar|Geride bırakmak istediklerim|Sana|Yeniden buluştuğumuzda|Görmek istediğim yerler|Dileklerim"),
    "id": (
        "Perahu kertas|Suara di rumah|Masa sekolah|Makanan masa kecil|Di halaman|Ayah|Ibu|Kampung halaman|Masa kecil|"
        "Di kereta|Naik pesawat|Tempat tinggalku dulu|Di tepi laut|Naik kapal|Barang bawaan|Jauh dari rumah|"
        "Pekerjaan pertamaku|Memperbaiki barang|Usaha sendiri|Wawancara dan rekaman|Rekan kerja|Berhenti bekerja|Di tempat kerja|"
        "Ayah dari ibu|Ibu dari ibu|Ayah dari ayah|Ibu dari ayah|Putriku dan aku|Putraku dan aku|Bersama anak-anak|Ayah dan aku|Ibu dan aku|Pasanganku dan aku|Teman dan aku|Guru-guruku|Orang terdekat|"
        "Pagi hari|Akhir pekan|Di dapur|Waktu makan|Kopi|Berjalan dan berlari|Di lapangan|Memotret|Membaca dan menulis|Suara yang kuingat|Malam hari|Rutinitasku|"
        "Barang lama|Janji-janji|Keputusanku|Batasanku|Bergaul|Prioritasku|"
        "Pendidikanku|Foto lama|Surat|Yang masih kuingat|Yang ingin kutinggalkan|Untukmu|Saat kita bertemu lagi|Tempat yang ingin kukunjungi|Harapanku"),
    "vi": (
        "Thuyền giấy|Âm thanh ở nhà|Những ngày đi học|Món ăn tuổi thơ|Ngoài sân|Cha|Mẹ|Quê nhà|Thuở nhỏ|"
        "Trên tàu hỏa|Đi máy bay|Nơi từng sống|Bên biển|Đi thuyền|Hành lý|Xa nhà|"
        "Việc làm đầu tiên|Sửa đồ|Kinh doanh riêng|Phỏng vấn và ghi âm|Đồng nghiệp|Nghỉ việc|Nơi làm việc|"
        "Ông ngoại|Bà ngoại|Ông nội|Bà nội|Con gái và tôi|Con trai và tôi|Bên các con|Cha và tôi|Mẹ và tôi|Người bạn đời và tôi|Bạn bè và tôi|Thầy cô|Người thân quen|"
        "Buổi sáng|Cuối tuần|Trong bếp|Bữa ăn|Cà phê|Đi bộ và chạy bộ|Trên sân|Chụp ảnh|Đọc và viết|Âm thanh còn nhớ|Buổi tối|Nếp sống hằng ngày|"
        "Đồ vật cũ|Lời hứa|Quyết định của tôi|Giới hạn của tôi|Cách ứng xử|Điều tôi ưu tiên|"
        "Việc học|Ảnh cũ|Thư từ|Điều tôi còn nhớ|Điều muốn để lại|Gửi bạn|Ngày gặp lại|Nơi tôi muốn đến|Mong ước của tôi"),
    "th": (
        "เรือกระดาษ|เสียงที่บ้าน|ชีวิตในโรงเรียน|อาหารวัยเด็ก|ในสวน|พ่อ|แม่|บ้านเกิด|เมื่อครั้งยังเด็ก|"
        "บนรถไฟ|บนเครื่องบิน|บ้านที่เคยอยู่|ริมทะเล|นั่งเรือ|สัมภาระ|ไกลบ้าน|"
        "งานแรก|ซ่อมของ|กิจการของตัวเอง|สัมภาษณ์และบันทึกเสียง|เพื่อนร่วมงาน|ออกจากงาน|ที่ทำงาน|"
        "ตา|ยาย|ปู่|ย่า|ฉันกับลูกสาว|ฉันกับลูกชาย|อยู่กับลูก|ฉันกับพ่อ|ฉันกับแม่|ฉันกับคู่ชีวิต|ฉันกับเพื่อน|ครูของฉัน|คนรอบตัว|"
        "ตอนเช้า|วันหยุดสุดสัปดาห์|ในครัว|มื้ออาหาร|กาแฟ|เดินและวิ่ง|ในสนาม|ถ่ายรูป|อ่านและเขียน|เสียงที่ยังจำได้|ตอนเย็น|กิจวัตรของฉัน|"
        "ของเก่า|คำสัญญา|การตัดสินใจ|ขอบเขตของฉัน|การอยู่ร่วมกัน|สิ่งสำคัญ|"
        "การเรียน|รูปถ่ายเก่า|จดหมาย|สิ่งที่ยังจำได้|สิ่งที่อยากฝากไว้|ถึงคุณ|เมื่อเราพบกันอีกครั้ง|ที่ที่อยากไป|ความปรารถนา"),
    "hi": (
        "काग़ज़ की नावें|घर की आवाज़ें|स्कूल के दिन|बचपन के खाने|आँगन में|मेरे पिता|मेरी माँ|मेरा घर|बचपन के दिन|"
        "रेलगाड़ी में|हवाई सफ़र|मेरे पुराने घर|समुद्र किनारे|नाव में|सामान|घर से दूर|"
        "मेरी पहली नौकरी|मरम्मत|अपना कारोबार|साक्षात्कार और रिकॉर्डिंग|सहकर्मी|नौकरी छोड़ना|काम पर|"
        "नाना|नानी|दादा|दादी|मेरी बेटी और मैं|मेरा बेटा और मैं|बच्चों के साथ|पापा और मैं|माँ और मैं|मेरा जीवनसाथी और मैं|मेरे दोस्त और मैं|मेरे शिक्षक|मेरे अपने|"
        "सुबह|सप्ताहांत|रसोई में|भोजन का समय|कॉफ़ी|चलना और दौड़ना|मैदान में|तस्वीरें लेना|पढ़ना और लिखना|याद रह गई आवाज़ें|शाम|मेरी दिनचर्या|"
        "पुरानी चीज़ें|मेरे वादे|मेरे फ़ैसले|मेरी सीमाएँ|लोगों से मेलजोल|मेरी प्राथमिकताएँ|"
        "पढ़ाई|पुरानी तस्वीरें|चिट्ठियाँ|जो अब भी याद है|मेरी विरासत|तुम्हारे लिए|जब हम फिर मिलेंगे|जहाँ जाने का मन है|मेरी इच्छाएँ"),
    "ar": (
        "قوارب ورقية|أصوات المنزل|أيام المدرسة|طعام الطفولة|في الفناء|أبي|أمي|مسقط رأسي|أيام الطفولة|"
        "في القطار|بالطائرة|أماكن عشت فيها|على شاطئ البحر|بالقارب|أمتعتي|بعيدًا عن المنزل|"
        "وظيفتي الأولى|إصلاح الأشياء|مشروعي الخاص|لقاءات وتسجيلات|زملائي|ترك العمل|في العمل|"
        "جدّي لأمي|جدّتي لأمي|جدّي لأبي|جدّتي لأبي|ابنتي وأنا|ابني وأنا|مع الأطفال|أبي وأنا|أمي وأنا|حياتنا معًا|أصدقائي وأنا|معلّميّ|من حولي|"
        "الصباح|عطلة الأسبوع|في المطبخ|أوقات الطعام|القهوة|المشي والجري|في الملعب|التصوير|القراءة والكتابة|أصوات أذكرها|المساء|روتيني اليومي|"
        "الأغراض القديمة|وعودي|قراراتي|حدودي|التعامل مع الآخرين|أولوياتي|"
        "دراستي|صور قديمة|رسائل|ما زلت أذكر|ما أريد أن أتركه|كلمات لك|عندما نلتقي مجددًا|أماكن أود زيارتها|أمنياتي"),
    "sv": (
        "Pappersbåtar|Ljuden hemma|Skoltiden|Barndomens mat|På gården|Min far|Min mor|Min hembygd|Tidiga år|"
        "På tåget|På flyget|Där jag har bott|Vid havet|På båten|Mitt bagage|Hemifrån|"
        "Mitt första jobb|Att laga saker|Eget företag|Intervjuer och inspelningar|Mina kollegor|Att sluta på ett jobb|På jobbet|"
        "Morfar|Mormor|Farfar|Farmor|Min dotter och jag|Min son och jag|Med barnen|Pappa och jag|Mamma och jag|Min partner och jag|Mina vänner och jag|Mina lärare|Människor omkring mig|"
        "Morgnar|Helger|I köket|Vid matbordet|Kaffe|Promenader och löpning|På planen|Fotografering|Läsa och skriva|Ljud jag minns|Kvällar|Mina vanor|"
        "Gamla saker|Löften|Mina beslut|Mina gränser|Att umgås|Mina prioriteringar|"
        "Mina studier|Gamla foton|Brev|Det jag ännu minns|Det jag vill lämna efter mig|Till dig|När vi ses igen|Platser jag vill besöka|Mina önskningar"),
}
TOPIC_IDS = _TOPIC_ROWS["zh-CN"].split("|")
TOPICS = {lang: dict(zip(TOPIC_IDS, names.split("|"))) for lang, names in _TOPIC_ROWS.items()}


def locale(code):
    return code if isinstance(code, str) and code in LABELS else "en"


def html_open(lang):
    code = locale(lang)
    direction = "rtl" if code == "ar" else "ltr"
    return f'<!doctype html>\n<html lang="{code}" dir="{direction}" translate="no"><head><meta charset="utf-8">'


# Each row holds chapter, topic and memory. Polish and Russian additionally
# distinguish nouns following "few" and "many" on the book's opening ticket.
_COUNT_NOUNS = {
    "en": (("chapter", "chapters"), ("topic", "topics"), ("memory", "memories")),
    "es": (("capítulo", "capítulos"), ("tema", "temas"), ("recuerdo", "recuerdos")),
    "fr": (("chapitre", "chapitres"), ("thème", "thèmes"), ("souvenir", "souvenirs")),
    "de": (("Kapitel",), ("Thema", "Themen"), ("Erinnerung", "Erinnerungen")),
    "it": (("capitolo", "capitoli"), ("tema", "temi"), ("ricordo", "ricordi")),
    "pt-BR": (("capítulo", "capítulos"), ("tema", "temas"), ("lembrança", "lembranças")),
    "ru": (("глава", "главы", "глав"), ("тема", "темы", "тем"), ("воспоминание", "воспоминания", "воспоминаний")),
    "nl": (("hoofdstuk", "hoofdstukken"), ("onderwerp", "onderwerpen"), ("herinnering", "herinneringen")),
    "pl": (("rozdział", "rozdziały", "rozdziałów"), ("temat", "tematy", "tematów"), ("wspomnienie", "wspomnienia", "wspomnień")),
    "tr": (("bölüm",), ("konu",), ("anı",)),
    "id": (("bab",), ("topik",), ("kenangan",)),
    "vi": (("chương",), ("chủ đề",), ("kỷ niệm",)),
    "hi": (("अध्याय",), ("विषय",), ("याद", "यादें")),
    "sv": (("kapitel",), ("ämne", "ämnen"), ("minne", "minnen")),
}


def count(lang, key, n):
    index = ("chapters", "topics", "memories").index(key)
    if lang.startswith("zh"):
        name = getattr(LABELS[lang], key)
        return ("共 " if key == "memories" else "") + f"{n} {name}"
    if lang == "ja":
        return (f"全{n}章", f"{n}テーマ", f"思い出 {n}件")[index]
    if lang == "ko":
        return (f"총 {n}장", f"주제 {n}개", f"추억 {n}개")[index]
    if lang == "th":
        return (f"{n} บท", f"{n} หัวข้อ", f"ความทรงจำ {n} เรื่อง")[index]
    if lang == "ar":
        return f"عدد {getattr(LABELS[lang], key)} {n}"
    forms = _COUNT_NOUNS[lang][index]
    if len(forms) == 3:
        one = n == 1 if lang == "pl" else n % 10 == 1 and n % 100 != 11
        few = 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14
        form = forms[0 if one else 1 if few else 2]
    else:
        form = forms[0 if n == 1 else -1]
    return f"{n} {form}"


# Only these static labels change language. Never translate or rewrite
# the matching text a person is reviewing.
_RISK_ROWS = {
    "en": "Link|File path|Email address|ID number|Phone number|Long number|Address|Name|Private details|Person tag",
    "zh-CN": "链接|文件路径|邮箱|证件号码|电话号码|长号码|住址|姓名|私密字段|人物称呼",
    "zh-TW": "連結|檔案路徑|電子信箱|證件號碼|電話號碼|長號碼|住址|姓名|私人資料|人物稱呼",
    "ja": "リンク|ファイルパス|メールアドレス|身分証番号|電話番号|長い番号|住所|氏名|個人情報|人物タグ",
    "ko": "링크|파일 경로|이메일 주소|신분증 번호|전화번호|긴 숫자|주소|이름|개인 정보|인물 태그",
    "es": "Enlace|Ruta de archivo|Correo electrónico|Documento de identidad|Teléfono|Número largo|Dirección|Nombre|Datos privados|Etiqueta de persona",
    "fr": "Lien|Chemin du fichier|Adresse e-mail|Numéro de pièce d’identité|Téléphone|Numéro long|Adresse|Nom|Données privées|Personne identifiée",
    "de": "Link|Dateipfad|E-Mail-Adresse|Ausweisnummer|Telefonnummer|Lange Zahl|Adresse|Name|Private Angaben|Personenmarkierung",
    "it": "Link|Percorso file|Indirizzo email|Numero di documento|Telefono|Numero lungo|Indirizzo|Nome|Dati privati|Persona taggata",
    "pt-BR": "Link|Caminho do arquivo|E-mail|Número do documento|Telefone|Número longo|Endereço|Nome|Dados privados|Pessoa marcada",
    "ru": "Ссылка|Путь к файлу|Электронная почта|Номер документа|Телефон|Длинное число|Адрес|Имя|Личные данные|Метка человека",
    "nl": "Link|Bestandspad|E-mailadres|Documentnummer|Telefoonnummer|Lang nummer|Adres|Naam|Privégegevens|Persoonstag",
    "pl": "Link|Ścieżka pliku|Adres e-mail|Numer dokumentu|Telefon|Długi numer|Adres|Imię i nazwisko|Dane prywatne|Oznaczona osoba",
    "tr": "Bağlantı|Dosya yolu|E-posta adresi|Kimlik numarası|Telefon numarası|Uzun sayı|Adres|Ad|Özel bilgiler|Kişi etiketi",
    "id": "Tautan|Lokasi berkas|Alamat email|Nomor identitas|Nomor telepon|Angka panjang|Alamat|Nama|Informasi pribadi|Tag orang",
    "vi": "Liên kết|Đường dẫn tệp|Email|Số giấy tờ|Số điện thoại|Dãy số dài|Địa chỉ|Họ tên|Thông tin riêng tư|Người được gắn thẻ",
    "th": "ลิงก์|พาธไฟล์|อีเมล|เลขที่เอกสารประจำตัว|หมายเลขโทรศัพท์|ตัวเลขยาว|ที่อยู่|ชื่อ|ข้อมูลส่วนตัว|แท็กบุคคล",
    "hi": "लिंक|फ़ाइल पथ|ईमेल पता|पहचान पत्र संख्या|फ़ोन नंबर|लंबी संख्या|पता|नाम|निजी जानकारी|व्यक्ति का टैग",
    "ar": "رابط|مسار الملف|البريد الإلكتروني|رقم الهوية|رقم الهاتف|رقم طويل|العنوان|الاسم|بيانات خاصة|وسم شخص",
    "sv": "Länk|Filsökväg|E-postadress|Id-nummer|Telefonnummer|Långt nummer|Adress|Namn|Privata uppgifter|Persontagg",
}
RISKS = {lang: dict(zip(_RISK_ROWS["zh-CN"].split("|"), row.split("|"))) for lang, row in _RISK_ROWS.items()}


class EditionErrors(NamedTuple):
    media: str
    incomplete: str
    size: str
    jpeg: str
    style: str
    redact: str
    missing: str
    title: str
    blank: str


_ERRORS = {
    "en": ("Choose a JPEG photo or an M4A, MP3 or WAV recording.|This attachment is incomplete. Choose it again.|"
           "Choose a nonempty attachment up to 32 MiB.|Choose a valid JPEG photo.|Choose one of the available layouts.|"
           "Choose whether to mask personal details.|Choose at least one memory for this book.|"
           "Use up to 60 characters for the book title.|An entry is blank. Edit it or remove it from your selection."),
    "zh-CN": ("请使用 JPEG 照片或 M4A、MP3、WAV 录音。|附件内容不完整，请重新选择。|附件不能为空，且不能超过 32 MiB。|"
              "该照片不是有效的 JPEG 文件。|请选择可用的排版方式。|请确认文字遮挡设置。|请至少选择一段可以入书的回忆。|"
              "书名最多 60 个字符。|有空白的阅读稿，请先修改或取消选择。"),
    "zh-TW": ("請使用 JPEG 相片或 M4A、MP3、WAV 錄音。|附件內容不完整，請重新選擇。|附件不能為空，也不能超過 32 MiB。|"
              "這張相片並非有效的 JPEG 檔案。|請選擇可用的排版方式。|請確認文字遮蔽設定。|請至少選擇一段可以收錄的回憶。|"
              "書名最多 60 個字元。|有空白的文稿，請先編輯或取消選取。"),
    "ja": ("JPEG 写真か M4A、MP3、WAV 録音を選んでください。|添付ファイルが不完全です。選び直してください。|空でない 32 MiB 以下のファイルを選んでください。|"
           "有効な JPEG 写真を選んでください。|使用できるレイアウトを選んでください。|個人情報を隠すか選んでください。|思い出を 1 件以上選んでください。|"
           "書名は 60 文字以内にしてください。|空の項目を編集するか、選択を解除してください。"),
    "ko": ("JPEG 사진이나 M4A, MP3, WAV 녹음을 선택하세요.|첨부 파일이 불완전합니다. 다시 선택하세요.|비어 있지 않은 32 MiB 이하의 파일을 선택하세요.|"
           "올바른 JPEG 사진을 선택하세요.|사용 가능한 레이아웃을 선택하세요.|개인 정보를 가릴지 선택하세요.|추억을 하나 이상 선택하세요.|"
           "책 제목은 60자까지입니다.|빈 글을 수정하거나 선택을 해제하세요."),
    "es": ("Elige una foto JPEG o un audio M4A, MP3 o WAV.|El adjunto está incompleto. Vuelve a elegirlo.|Elige un archivo no vacío de hasta 32 MiB.|"
           "Elige una foto JPEG válida.|Elige un diseño disponible.|Elige si quieres ocultar los datos personales.|Elige al menos un recuerdo.|"
           "El título admite hasta 60 caracteres.|Hay una entrada vacía. Edítala o desmárcala."),
    "fr": ("Choisissez une photo JPEG ou un fichier audio M4A, MP3 ou WAV.|Pièce jointe incomplète. Sélectionnez-la à nouveau.|Choisissez un fichier non vide de 32 Mio maximum.|"
           "Choisissez une photo JPEG valide.|Choisissez une mise en page disponible.|Indiquez si vous souhaitez masquer les données personnelles.|Choisissez au moins un souvenir.|"
           "Le titre est limité à 60 caractères.|Une entrée est vide. Modifiez-la ou désélectionnez-la."),
    "de": ("Wähle ein JPEG-Foto oder eine Aufnahme im Format M4A, MP3 oder WAV.|Der Anhang ist unvollständig. Wähle ihn erneut aus.|Wähle eine nicht leere Datei mit höchstens 32 MiB.|"
           "Wähle ein gültiges JPEG-Foto.|Wähle ein verfügbares Layout.|Gib an, ob persönliche Daten verdeckt werden sollen.|Wähle mindestens eine Erinnerung.|"
           "Der Titel darf bis zu 60 Zeichen haben.|Ein Eintrag ist leer. Bearbeite ihn oder hebe die Auswahl auf."),
    "it": ("Scegli una foto JPEG o un audio M4A, MP3 o WAV.|Allegato incompleto. Selezionalo di nuovo.|Scegli un file non vuoto fino a 32 MiB.|"
           "Scegli una foto JPEG valida.|Scegli un formato disponibile.|Scegli se nascondere i dati personali.|Seleziona almeno un ricordo.|"
           "Il titolo può avere al massimo 60 caratteri.|Una voce è vuota. Modificala o deselezionala."),
    "pt-BR": ("Escolha uma foto JPEG ou um áudio M4A, MP3 ou WAV.|Anexo incompleto. Selecione-o de novo.|Escolha um arquivo não vazio de até 32 MiB.|"
              "Escolha uma foto JPEG válida.|Escolha um layout disponível.|Escolha se deseja ocultar dados pessoais.|Escolha ao menos uma lembrança.|"
              "O título pode ter até 60 caracteres.|Há uma entrada vazia. Edite ou desmarque a entrada."),
    "ru": ("Выберите фото JPEG или запись M4A, MP3 или WAV.|Вложение неполное. Выберите его снова.|Выберите непустой файл до 32 МиБ.|"
           "Выберите исправное фото JPEG.|Выберите доступный макет.|Укажите, нужно ли скрывать личные данные.|Выберите хотя бы одно воспоминание.|"
           "Название не должно превышать 60 символов.|Запись пуста. Измените её или снимите отметку."),
    "nl": ("Kies een JPEG-foto of een M4A-, MP3- of WAV-opname.|De bijlage is onvolledig. Kies deze opnieuw.|Kies een niet-leeg bestand van maximaal 32 MiB.|"
           "Kies een geldige JPEG-foto.|Kies een beschikbare indeling.|Geef aan of je persoonsgegevens wilt verbergen.|Kies minstens één herinnering.|"
           "Gebruik maximaal 60 tekens voor de titel.|Een tekst is leeg. Bewerk deze of maak de selectie ongedaan."),
    "pl": ("Wybierz zdjęcie JPEG lub nagranie M4A, MP3 albo WAV.|Załącznik jest niepełny. Wybierz go ponownie.|Wybierz niepusty plik o rozmiarze do 32 MiB.|"
           "Wybierz poprawne zdjęcie JPEG.|Wybierz dostępny układ.|Wybierz, czy ukryć dane osobowe.|Wybierz co najmniej jedno wspomnienie.|"
           "Tytuł może mieć do 60 znaków.|Wpis jest pusty. Edytuj go lub odznacz."),
    "tr": ("JPEG fotoğraf veya M4A, MP3 ya da WAV kaydı seçin.|Ek eksik. Yeniden seçin.|Boş olmayan ve 32 MiB’ı aşmayan bir dosya seçin.|"
           "Geçerli bir JPEG fotoğraf seçin.|Mevcut düzenlerden birini seçin.|Kişisel bilgilerin gizlenip gizlenmeyeceğini seçin.|En az bir anı seçin.|"
           "Kitap başlığı en fazla 60 karakter olabilir.|Boş bir kayıt var. Düzenleyin veya seçimini kaldırın."),
    "id": ("Pilih foto JPEG atau rekaman M4A, MP3, atau WAV.|Lampiran tidak lengkap. Pilih lagi.|Pilih berkas yang tidak kosong hingga 32 MiB.|"
           "Pilih foto JPEG yang valid.|Pilih tata letak yang tersedia.|Pilih apakah data pribadi akan disamarkan.|Pilih setidaknya satu kenangan.|"
           "Judul maksimal 60 karakter.|Ada entri kosong. Edit atau batalkan pilihannya."),
    "vi": ("Chọn ảnh JPEG hoặc bản ghi M4A, MP3 hay WAV.|Tệp đính kèm chưa đầy đủ. Hãy chọn lại.|Chọn tệp không trống và không quá 32 MiB.|"
           "Chọn ảnh JPEG hợp lệ.|Chọn một bố cục có sẵn.|Chọn có ẩn thông tin cá nhân hay không.|Chọn ít nhất một kỷ niệm.|"
           "Tiêu đề sách tối đa 60 ký tự.|Có mục trống. Hãy sửa hoặc bỏ chọn mục đó."),
    "th": ("เลือกรูป JPEG หรือเสียง M4A, MP3 หรือ WAV|ไฟล์แนบไม่สมบูรณ์ โปรดเลือกใหม่|เลือกไฟล์ที่ไม่ว่างและขนาดไม่เกิน 32 MiB|"
           "เลือกรูป JPEG ที่ถูกต้อง|เลือกเค้าโครงที่มีให้|เลือกว่าจะปกปิดข้อมูลส่วนตัวหรือไม่|เลือกความทรงจำอย่างน้อยหนึ่งเรื่อง|"
           "ชื่อหนังสือยาวได้ไม่เกิน 60 ตัวอักษร|มีรายการว่าง โปรดแก้ไขหรือยกเลิกการเลือก"),
    "hi": ("JPEG फ़ोटो या M4A, MP3 या WAV रिकॉर्डिंग चुनें।|फ़ाइल अधूरी है। फिर से चुनें।|ऐसी फ़ाइल चुनें जो खाली न हो और 32 MiB से बड़ी न हो।|"
           "सही JPEG फ़ोटो चुनें।|उपलब्ध लेआउट में से कोई एक चुनें।|चुनें कि निजी जानकारी छिपानी है या नहीं।|कम से कम एक याद चुनें।|"
           "शीर्षक 60 अक्षरों तक रखें।|एक प्रविष्टि खाली है। उसे बदलें या चयन हटाएँ।"),
    "ar": ("اختر صورة JPEG أو تسجيلًا بصيغة M4A أو MP3 أو WAV.|المرفق غير مكتمل. اختره من جديد.|اختر ملفًا غير فارغ حجمه 32 MiB على الأكثر.|"
           "اختر صورة JPEG صالحة.|اختر تنسيقًا متاحًا.|اختر ما إذا كنت تريد إخفاء التفاصيل الشخصية.|اختر ذكرى واحدة على الأقل.|"
           "استخدم 60 حرفًا على الأكثر للعنوان.|هناك إدخال فارغ. عدّله أو ألغِ تحديده."),
    "sv": ("Välj ett JPEG-foto eller en inspelning i M4A, MP3 eller WAV.|Bilagan är ofullständig. Välj den igen.|Välj en fil som inte är tom och är högst 32 MiB.|"
           "Välj ett giltigt JPEG-foto.|Välj en tillgänglig layout.|Välj om personuppgifter ska döljas.|Välj minst ett minne.|"
           "Bokens titel får ha högst 60 tecken.|En anteckning är tom. Redigera den eller avmarkera den."),
}
EDITION_ERRORS = {lang: EditionErrors(*line.split("|")) for lang, line in _ERRORS.items()}
