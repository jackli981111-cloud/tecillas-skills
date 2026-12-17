"""Maintain a private, offline-readable Markdown view of committed profile entries."""

from hashlib import sha256
import html
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import NamedTuple

from language import get_language


FILENAME = "PERSONA.md"
START = "<!-- tecillas:generated sha256="
END = "<!-- /tecillas:generated -->"
KINDS = ("note", "experience", "value", "decision", "preference", "communication", "boundary")


class CardLabels(NamedTuple):
    title: str
    notes: str
    instructions: str
    confirmed: str
    context: str
    empty: str
    pending: str
    explanation: str
    none: str
    kinds: tuple

    @property
    def heading(self):
        return f"# Tecillas mylifebook · {self.title}\n\n"

    @property
    def footer(self):
        return f"\n\n## {self.notes}\n\n{self.instructions}\n"


LABELS = {
    "en": CardLabels(
        "Private draft", "My notes", "Write your notes here. They stay in this draft. mylifebook updates the section above.",
        "What I’ve said or confirmed", " (Context: {})",
        "As you talk about your experiences, preferences and choices, they’ll appear here.",
        "For my review", "These observations come from specific situations. I haven’t confirmed that they apply more broadly.",
        "There’s nothing to review right now.",
        ("In my own words", "Experiences I want to remember", "What matters to me", "My choices and why I made them",
         "My preferences", "How I communicate and work with others", "My boundaries")),
    "zh-CN": CardLabels(
        "私人底稿", "我的手记", "在这里写下自己的批注。手记只留在底稿里。上方的整理区由 mylifebook 更新。",
        "我明确表达或确认过的内容", "　（适用场景：{}）",
        "当日常交流里出现明确的经历、偏好或取舍时，它们会逐渐出现在这里。",
        "待我核对的线索", "这些是从具体情境中观察到的线索，尚未成为我的长期约定。", "目前没有待核对的线索。",
        ("我主动留下的原话", "我想留下的经历", "我看重的事", "我的选择与理由", "我的偏好", "我习惯的表达与协作方式", "我的边界")),
    "zh-TW": CardLabels(
        "私人草稿", "我的筆記", "在這裡寫下自己的註記。筆記只會留在草稿裡。上方的整理區由 mylifebook 更新。",
        "我明確表達或確認過的內容", "　（適用情境：{}）",
        "在日常對話中提到的經歷、偏好或選擇，會慢慢出現在這裡。",
        "等我確認的線索", "這些線索來自特定情境，我還沒確認是否適用於其他場合。", "目前沒有需要確認的線索。",
        ("我主動留下的原話", "我想記住的經歷", "我重視的事", "我的選擇與理由", "我的偏好", "我習慣的表達與合作方式", "我的界線")),
    "ja": CardLabels(
        "非公開の下書き", "私のメモ", "ここに書いたメモはこの下書きだけに残ります。上の欄は mylifebook が更新します。",
        "自分で話したこと、確認したこと", "（場面：{}）",
        "日々の会話で話した経験や好み、選択がここに少しずつ並びます。",
        "あとで確認したいこと", "特定の場面で見られた傾向です。いつも当てはまるかはまだ確認していません。",
        "今のところ確認することはありません。",
        ("自分の言葉で残したこと", "覚えておきたい経験", "大切にしていること", "私の選択とその理由",
         "私の好み", "人との話し方や協力のしかた", "私が引いている一線")),
    "ko": CardLabels(
        "비공개 초안", "내 메모", "여기에 쓴 메모는 이 초안에만 남습니다. 위 내용은 mylifebook이 업데이트합니다.",
        "내가 직접 말하거나 확인한 내용", " (상황: {})",
        "평소 대화에서 나눈 경험과 취향, 선택이 여기에 차곡차곡 쌓입니다.",
        "확인할 내용", "특정 상황에서 관찰한 내용입니다. 다른 상황에도 해당하는지는 아직 확인하지 않았습니다.",
        "지금은 확인할 내용이 없습니다.",
        ("내가 직접 남긴 말", "기억하고 싶은 경험", "내게 중요한 것", "내 선택과 그 이유",
         "내 취향", "내가 소통하고 협력하는 방식", "내가 지키는 선")),
    "es": CardLabels(
        "Borrador privado", "Mis notas", "Lo que escribas aquí se quedará en este borrador. mylifebook actualiza la sección de arriba.",
        "Lo que he dicho o confirmado", " (Contexto: {})",
        "Aquí aparecerán las experiencias, preferencias y decisiones que compartas en tus conversaciones.",
        "Pendiente de revisión", "Estas observaciones se refieren a situaciones concretas. Aún no he confirmado si se aplican en otros casos.",
        "No hay nada que revisar por ahora.",
        ("En mis propias palabras", "Experiencias que quiero recordar", "Lo que me importa", "Mis decisiones y sus motivos",
         "Mis preferencias", "Cómo me comunico y colaboro", "Mis límites")),
    "fr": CardLabels(
        "Brouillon privé", "Mes notes", "Ce que vous écrivez ici reste dans ce brouillon. mylifebook met à jour la section ci-dessus.",
        "Ce que j’ai dit ou confirmé", " (Contexte : {})",
        "Vos expériences, vos préférences et vos choix apparaîtront ici au fil de vos conversations.",
        "À vérifier", "Ces observations concernent des situations précises. Je n’ai pas encore confirmé qu’elles s’appliquent à d’autres situations.",
        "Rien à vérifier pour le moment.",
        ("Avec mes propres mots", "Les expériences que je veux garder en mémoire", "Ce qui compte pour moi", "Mes choix et leurs raisons",
         "Mes préférences", "Ma façon de communiquer et de collaborer", "Mes limites")),
    "de": CardLabels(
        "Privater Entwurf", "Meine Notizen", "Was du hier schreibst, bleibt in diesem Entwurf. mylifebook aktualisiert den Abschnitt darüber.",
        "Was ich gesagt oder bestätigt habe", " (Kontext: {})",
        "Erlebnisse, Vorlieben und Entscheidungen aus deinen Gesprächen erscheinen nach und nach hier.",
        "Noch zu prüfen", "Diese Beobachtungen beziehen sich auf einzelne Situationen. Ob sie auch sonst zutreffen, habe ich noch nicht bestätigt.",
        "Zurzeit gibt es nichts zu prüfen.",
        ("In meinen eigenen Worten", "Erlebnisse, an die ich mich erinnern möchte", "Was mir wichtig ist", "Meine Entscheidungen und die Gründe dafür",
         "Meine Vorlieben", "Wie ich mit anderen kommuniziere und zusammenarbeite", "Meine Grenzen")),
    "it": CardLabels(
        "Bozza privata", "I miei appunti", "Quello che scrivi qui resta in questa bozza. mylifebook aggiorna la sezione qui sopra.",
        "Quello che ho detto o confermato", " (Contesto: {})",
        "Qui appariranno le esperienze, le preferenze e le scelte di cui parli nelle tue conversazioni.",
        "Da verificare", "Queste osservazioni riguardano situazioni specifiche. Non ho ancora confermato se valgono anche in altri casi.",
        "Per ora non c’è nulla da verificare.",
        ("Con parole mie", "Esperienze che voglio ricordare", "Ciò che conta per me", "Le mie scelte e i miei motivi",
         "Le mie preferenze", "Come comunico e collaboro", "I miei limiti")),
    "pt-BR": CardLabels(
        "Rascunho privado", "Minhas anotações", "O que você escrever aqui fica só neste rascunho. O mylifebook atualiza a seção acima.",
        "O que eu disse ou confirmei", " (Contexto: {})",
        "As experiências, preferências e escolhas que você mencionar nas conversas vão aparecer aqui aos poucos.",
        "Para revisar", "Estas observações se referem a situações específicas. Ainda não confirmei se valem em outros casos.",
        "Não há nada para revisar no momento.",
        ("Com minhas palavras", "Experiências que quero lembrar", "O que importa para mim", "Minhas escolhas e meus motivos",
         "Minhas preferências", "Como me comunico e colaboro", "Meus limites")),
    "ru": CardLabels(
        "Личный черновик", "Мои заметки", "Ваши заметки останутся только в этом черновике. Раздел выше обновляет mylifebook.",
        "Мои слова и подтверждённые сведения", " (Контекст: {})",
        "Здесь постепенно появятся события, предпочтения и решения, о которых вы рассказываете в беседах.",
        "На проверку", "Эти наблюдения относятся к конкретным ситуациям. Мне ещё предстоит решить, верны ли они и в других случаях.",
        "Пока нечего проверять.",
        ("Мои слова без изменений", "Что я хочу запомнить", "Что для меня важно", "Мои решения и их причины",
         "Мои предпочтения", "Как я общаюсь и работаю с другими", "Мои границы")),
    "nl": CardLabels(
        "Privéconcept", "Mijn notities", "Wat je hier schrijft, blijft in dit concept. mylifebook werkt het deel hierboven bij.",
        "Wat ik heb gezegd of bevestigd", " (Context: {})",
        "Hier verschijnen de ervaringen, voorkeuren en keuzes die je in gesprekken deelt.",
        "Nog te controleren", "Deze observaties gaan over specifieke situaties. Ik heb nog niet bevestigd of ze ook in andere gevallen gelden.",
        "Er is nu niets om te controleren.",
        ("In mijn eigen woorden", "Ervaringen die ik wil onthouden", "Wat ik belangrijk vind", "Mijn keuzes en de redenen ervoor",
         "Mijn voorkeuren", "Hoe ik communiceer en samenwerk", "Mijn grenzen")),
    "pl": CardLabels(
        "Prywatny szkic", "Moje notatki", "To, co tu zapiszesz, zostanie tylko w tym szkicu. mylifebook aktualizuje sekcję powyżej.",
        "Moje wypowiedzi i potwierdzone informacje", " (Kontekst: {})",
        "Tutaj pojawią się doświadczenia, preferencje i wybory, o których wspomnisz w rozmowach.",
        "Do sprawdzenia", "Te obserwacje dotyczą konkretnych sytuacji. Muszę jeszcze potwierdzić, czy dotyczą także innych przypadków.",
        "Na razie nie ma nic do sprawdzenia.",
        ("Moimi słowami", "Doświadczenia, które chcę zapamiętać", "Co jest dla mnie ważne", "Moje wybory i ich powody",
         "Moje preferencje", "Jak się komunikuję i współpracuję z innymi", "Moje granice")),
    "tr": CardLabels(
        "Özel taslak", "Notlarım", "Buraya yazdıkların yalnızca bu taslakta kalır. Yukarıdaki bölümü mylifebook günceller.",
        "Söylediklerim veya doğruladıklarım", " (Bağlam: {})",
        "Sohbetlerinde bahsettiğin deneyimler, tercihler ve kararlar zamanla burada görünür.",
        "Gözden geçireceklerim", "Bu gözlemler belirli durumlara ait. Başka durumlar için de geçerli olup olmadıklarını henüz doğrulamadım.",
        "Şimdilik gözden geçirilecek bir şey yok.",
        ("Kendi sözlerimle", "Hatırlamak istediğim deneyimler", "Önem verdiğim şeyler", "Seçimlerim ve nedenleri",
         "Tercihlerim", "İletişim ve iş birliği tarzım", "Sınırlarım")),
    "id": CardLabels(
        "Draf pribadi", "Catatan saya", "Tulisan Anda di sini hanya tersimpan dalam draf ini. mylifebook memperbarui bagian di atas.",
        "Hal yang saya katakan atau konfirmasi", " (Konteks: {})",
        "Pengalaman, preferensi, dan pilihan yang Anda ceritakan dalam percakapan akan muncul di sini.",
        "Perlu saya tinjau", "Pengamatan ini berasal dari situasi tertentu. Saya belum memastikan apakah hal yang sama berlaku dalam situasi lain.",
        "Saat ini tidak ada yang perlu ditinjau.",
        ("Dengan kata-kata saya sendiri", "Pengalaman yang ingin saya ingat", "Hal yang penting bagi saya", "Pilihan saya dan alasannya",
         "Preferensi saya", "Cara saya berkomunikasi dan bekerja sama", "Batasan saya")),
    "vi": CardLabels(
        "Bản nháp riêng tư", "Ghi chú của tôi", "Những gì bạn viết ở đây chỉ được lưu trong bản nháp này. mylifebook cập nhật phần bên trên.",
        "Những điều tôi đã nói hoặc xác nhận", " (Bối cảnh: {})",
        "Những trải nghiệm, sở thích và lựa chọn bạn chia sẻ khi trò chuyện sẽ dần xuất hiện ở đây.",
        "Những điều tôi cần xem lại", "Đây là những quan sát trong từng tình huống cụ thể. Tôi chưa xác nhận chúng có đúng trong những trường hợp khác hay không.",
        "Hiện không có gì cần xem lại.",
        ("Lời tôi đã viết", "Trải nghiệm tôi muốn nhớ", "Điều quan trọng với tôi", "Lựa chọn của tôi và lý do",
         "Sở thích của tôi", "Cách tôi giao tiếp và hợp tác", "Giới hạn của tôi")),
    "th": CardLabels(
        "ฉบับร่างส่วนตัว", "บันทึกของฉัน", "ข้อความที่เขียนที่นี่จะอยู่ในฉบับร่างนี้เท่านั้น mylifebook จะอัปเดตส่วนด้านบน",
        "สิ่งที่ฉันพูดหรือยืนยันแล้ว", " (บริบท: {})",
        "ประสบการณ์ ความชอบ และทางเลือกที่คุณเล่าในบทสนทนาจะค่อย ๆ ปรากฏที่นี่",
        "สิ่งที่ฉันต้องตรวจสอบ", "ข้อสังเกตเหล่านี้มาจากบางสถานการณ์ ฉันยังไม่ได้ยืนยันว่าใช้ได้กับสถานการณ์อื่นด้วยหรือไม่",
        "ตอนนี้ยังไม่มีอะไรต้องตรวจสอบ",
        ("ถ้อยคำของฉันเอง", "ประสบการณ์ที่ฉันอยากจดจำ", "สิ่งที่สำคัญสำหรับฉัน", "สิ่งที่ฉันเลือกและเหตุผล",
         "ความชอบของฉัน", "วิธีที่ฉันสื่อสารและทำงานร่วมกับผู้อื่น", "ขอบเขตของฉัน")),
    "hi": CardLabels(
        "निजी मसौदा", "मेरे नोट्स", "यहाँ आप जो लिखेंगे वह सिर्फ़ इस मसौदे में रहेगा। ऊपर का हिस्सा mylifebook अपडेट करता है।",
        "जो मैंने कहा या जिसकी पुष्टि की", " (संदर्भ: {})",
        "बातचीत में आप जिन अनुभवों, पसंद और फ़ैसलों का ज़िक्र करेंगे, वे धीरे-धीरे यहाँ दिखेंगे।",
        "जिन बातों की मुझे जाँच करनी है", "ये बातें कुछ ख़ास हालात में देखी गई हैं। मैंने अभी पुष्टि नहीं की है कि ये दूसरे हालात में भी लागू होती हैं।",
        "अभी जाँचने के लिए कुछ नहीं है।",
        ("मेरे अपने शब्दों में", "अनुभव जो मुझे याद रखने हैं", "मेरे लिए क्या मायने रखता है", "मेरे फ़ैसले और उनकी वजहें",
         "मेरी पसंद", "दूसरों से बातचीत और साथ काम करने का मेरा तरीक़ा", "मेरी सीमाएँ")),
    "ar": CardLabels(
        "مسودة خاصة", "ملاحظاتي", "ما تكتبه هنا يبقى في هذه المسودة وحدها. يتولى mylifebook تحديث القسم أعلاه.",
        "ما قلته أو أكّدته", " (السياق: {})",
        "ستظهر هنا تدريجيًا تجاربك وتفضيلاتك وخياراتك التي تتحدث عنها في محادثاتك.",
        "للمراجعة", "هذه ملاحظات من مواقف محددة. لم أؤكد بعد ما إذا كانت تنطبق على مواقف أخرى.",
        "لا يوجد ما يحتاج إلى مراجعة الآن.",
        ("بكلماتي", "تجارب أريد تذكّرها", "ما يهمّني", "خياراتي وأسبابها",
         "تفضيلاتي", "كيف أتواصل وأتعاون مع الآخرين", "حدودي")),
    "sv": CardLabels(
        "Privat utkast", "Mina anteckningar", "Det du skriver här stannar i det här utkastet. mylifebook uppdaterar avsnittet ovan.",
        "Det jag har sagt eller bekräftat", " (Sammanhang: {})",
        "Erfarenheter, önskemål och val som du berättar om i samtal dyker upp här efter hand.",
        "Att granska", "De här iakttagelserna gäller enskilda situationer. Jag har ännu inte bekräftat om de även gäller i andra sammanhang.",
        "Det finns inget att granska just nu.",
        ("Med mina egna ord", "Upplevelser jag vill minnas", "Det som är viktigt för mig", "Mina val och varför jag gjorde dem",
         "Mina preferenser", "Hur jag kommunicerar och samarbetar", "Mina gränser")),
}
# Recognize interrupted drafts written in any language, including older Chinese editions.
GENERATED_PREFIXES = tuple(f"## {labels.confirmed}\n".encode() for labels in LABELS.values())


def plain_text(text):
    """Keep user statements on one line and prevent active Markdown links or images."""
    text = html.escape(" ".join(text.split()), quote=False)
    return re.sub(r"([\\`*_{\[\]}])", r"\\\1", text)


def manual_note(text):
    """Indent literal text as a Markdown code block, including links and HTML."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    # The snapshot reader looks for these markers even inside literal blocks.
    safe = [line.replace("<!-- tecillas:generated", "&lt;!-- tecillas:generated")
                .replace(END, "&lt;!-- /tecillas:generated -->") for line in lines]
    return "\n".join("    " + line for line in safe)


def render(db, labels):
    rows = db.execute("SELECT kind,scope,statement,status FROM records "
                      "WHERE status IN ('active','pending') ORDER BY id").fetchall()
    lines = [f"## {labels.confirmed}", ""]
    active = [row for row in rows if row["status"] == "active"]
    pending = [row for row in rows if row["status"] == "pending"]

    def item(row):
        if row["kind"] == "note":
            return manual_note(row["statement"])
        scene = "" if row["scope"] in ("general", "self.reported") else labels.context.format(plain_text(row["scope"]))
        return f"- {plain_text(row['statement'])}{scene}"

    for kind, label in zip(KINDS, labels.kinds):
        group = [item(row) for row in active if row["kind"] == kind]
        if group:
            contents = ["\n\n---\n\n".join(group)] if kind == "note" else group
            lines.extend([f"### {label}", "", *contents, ""])
    if not active:
        lines.extend([labels.empty, ""])
    lines.extend([f"## {labels.pending}", "", labels.explanation, ""])
    if pending:
        lines.extend(item(row) for row in pending)
    else:
        lines.append(labels.none)
    return "\n".join(lines) + "\n", len(active), len(pending)


def file_stamp(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Expected a regular offline card, found another file type: {path}")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def clear_abandoned_cards(directory, path):
    # The caller holds SQLite's publication lock. A previous process may have
    # died after writing a complete temporary view or after linking the first
    # card into place. Never remove unrelated files matching the same prefix.
    for tmp in directory.glob(".persona-card-*"):
        if not re.fullmatch(r"\.persona-card-[a-z0-9_]{8}", tmp.name):
            continue
        info = tmp.lstat()
        if not stat.S_ISREG(info.st_mode) or (os.name == "posix" and info.st_uid != os.geteuid()):
            continue
        if not path.is_symlink() and path.exists() and os.path.samestat(info, path.lstat()):
            tmp.unlink()
            continue
        if info.st_nlink != 1:
            continue
        data = tmp.read_bytes()
        marker = re.search(re.escape(START.encode()) + rb"([0-9a-f]{64}) -->\n", data)
        if marker:
            block, end, _notes = data[marker.end():].partition(END.encode())
            complete = end and sha256(block).hexdigest().encode() == marker[1]
            interrupted = not end and block.startswith(GENERATED_PREFIXES)
            if complete or interrupted:
                tmp.unlink()


def write_card(db, directory):
    """Called under a database write lock so concurrent publishers cannot regress the snapshot."""
    from core import protect_file
    path = Path(directory) / FILENAME
    clear_abandoned_cards(path.parent, path)
    protect_file(path)
    stamp = file_stamp(path)
    labels = LABELS.get(get_language(db), LABELS["en"])
    before, after = labels.heading, labels.footer
    old = None
    if stamp is not None:
        old = path.read_bytes().decode("utf-8")
        if old.count(START) != 1 or old.count(END) != 1:
            raise ValueError(f"Offline card already exists without intact Tecillas markers. "
                             f"Keep your file by moving it aside, then run card: {path}")
        before, block = old.split(START, 1)
        if before == "# 我的人格卡\n\n" or any(before == lang.heading for lang in LABELS.values()):
            before = labels.heading
        match = re.match(r"([0-9a-f]{64}) -->\n", block)
        if not match or END not in block:
            raise ValueError(f"Offline card markers were edited. Move the file aside, then run card: {path}")
        generated, after = block[match.end():].split(END, 1)
        if sha256(generated.encode()).hexdigest() != match[1]:
            raise ValueError(f"Generated text was edited. Move the file aside, run card and copy "
                             f"your edits to the personal notes section: {path}")
        # Only localize the exact stock footer. Any owner notes make the whole
        # section personal, including its heading, whitespace and line endings.
        if any(after == lang.footer for lang in LABELS.values()):
            after = labels.footer
    generated, active, pending = render(db, labels)
    checksum = sha256(generated.encode()).hexdigest()
    content = f"{before}{START}{checksum} -->\n{generated}{END}{after}"
    if content != old:
        with tempfile.NamedTemporaryFile(prefix=".persona-card-", dir=directory, delete=False) as file:
            tmp = Path(file.name)
            try:
                file.write(content.encode("utf-8"))
                file.flush()
                os.fsync(file.fileno())
            except BaseException:
                file.close()
                tmp.unlink(missing_ok=True)
                raise
        try:
            if stamp is None:
                os.link(tmp, path)  # Never replace a file the owner just created.
            else:
                if file_stamp(path) != stamp:
                    raise ValueError("The offline card changed during this update. Retry to preserve those edits.")
                os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)
    return {"path": str(path), "active": active, "pending": pending}
