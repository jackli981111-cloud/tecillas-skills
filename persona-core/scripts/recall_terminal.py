"""Query private memories in an interactive terminal, without shell history."""

from contextlib import closing
import io
import os
import sqlite3
import stat
import sys
import unicodedata

import core
import language
from daily_hook import deny_network


PAGE = 2048
CLEAR = "\033[2J\033[H"
ENTER = "\033[?1049h"
LEAVE = "\033[?1049l"
MESSAGES = {
    "en": {
        "help": "Find a memory   /clear Clear   q Close",
        "original": "Original",
        "controls": "p Previous   n Next   b Results",
        "manual": "Saved by you",
        "automatic": "Auto-saved",
        "confirmed": "Confirmed by you",
        "choose": "Enter a number to read the original or search again.",
        "number": "No such number.   b Results",
        "unavailable": "Cannot read the local archive.",
        "invalid": "Use up to 256 characters.",
        "missing": "This entry is unavailable. Search again.",
        "unindexed": "Install.command · Run the installer again to rebuild the index. Your memories will be kept.",
        "empty": "No matches. Try a shorter keyword or an ID like #12.",
        "launch": "Open Recall.command in a terminal.",
    },
    "zh-CN": {
        "help": "记忆回顾   /clear 清屏   q 关闭",
        "original": "原话",
        "controls": "p 上一段   n 下一段   b 返回列表",
        "manual": "主动留存",
        "automatic": "自动筛选",
        "confirmed": "本人确认",
        "choose": "输入序号查看原话，或直接提新问题。",
        "number": "没有这个序号。   b 返回列表",
        "unavailable": "无法读取本机档案。",
        "invalid": "请缩短到 256 个字以内。",
        "missing": "这条记忆已不可用，请重新查找。",
        "unindexed": "Install.command · 请重新运行安装器建立索引。已有记忆会保留。",
        "empty": "没找到相关记忆。试试更短的关键词或编号，如 #12。",
        "launch": "请在终端打开 Recall.command。",
    },
    "zh-TW": {
        "help": "回顧記憶   /clear 清除   q 關閉",
        "original": "原話",
        "controls": "p 上一段   n 下一段   b 返回列表",
        "manual": "手動儲存",
        "automatic": "自動篩選",
        "confirmed": "本人確認",
        "choose": "輸入編號查看原話，或重新搜尋。",
        "number": "沒有這個編號。   b 返回列表",
        "unavailable": "無法讀取本機檔案。",
        "invalid": "請縮短到 256 個字以內。",
        "missing": "此記憶已無法使用，請重新搜尋。",
        "unindexed": "Install.command · 請重新執行安裝程式以重建索引，記憶會保留。",
        "empty": "找不到記憶。請試試較短的關鍵字或編號，如 #12。",
        "launch": "請在終端機開啟 Recall.command。",
    },
    "ja": {
        "help": "思い出を探す   /clear クリア   q 閉じる",
        "original": "原文",
        "controls": "p 前へ   n 次へ   b 一覧に戻る",
        "manual": "手動保存",
        "automatic": "自動保存",
        "confirmed": "確認済み",
        "choose": "番号を入力して原文を読むか、再検索してください。",
        "number": "該当する番号がありません。   b 一覧に戻る",
        "unavailable": "端末の記録を読み込めません。",
        "invalid": "256 文字以内で入力してください。",
        "missing": "この記録は利用できません。もう一度検索してください。",
        "unindexed": "Install.command · インストーラーを再実行して索引を再構築してください。記録は残ります。",
        "empty": "見つかりません。短い言葉か #12 のような番号で検索してください。",
        "launch": "ターミナルで Recall.command を開いてください。",
    },
    "ko": {
        "help": "기억 찾기   /clear 지우기   q 닫기",
        "original": "원문",
        "controls": "p 이전   n 다음   b 목록",
        "manual": "직접 저장",
        "automatic": "자동 저장",
        "confirmed": "직접 확인",
        "choose": "번호를 입력해 원문을 읽거나 다시 검색하세요.",
        "number": "해당 번호가 없습니다.   b 목록",
        "unavailable": "기기의 기록을 읽을 수 없습니다.",
        "invalid": "256자 이내로 입력하세요.",
        "missing": "사용할 수 없는 기록이에요. 다시 검색하세요.",
        "unindexed": "Install.command · 설치 프로그램을 다시 실행해 색인을 만드세요. 기록은 유지돼요.",
        "empty": "결과가 없어요. 더 짧은 검색어나 #12 같은 번호를 입력하세요.",
        "launch": "터미널에서 Recall.command를 여세요.",
    },
    "es": {
        "help": "Buscar recuerdos   /clear Borrar   q Cerrar",
        "original": "Original",
        "controls": "p Anterior   n Siguiente   b Resultados",
        "manual": "Guardado manual",
        "automatic": "Guardado automático",
        "confirmed": "Confirmado por ti",
        "choose": "Escribe un número para leer el original o busca de nuevo.",
        "number": "Número no válido.   b Resultados",
        "unavailable": "No se puede leer el archivo local.",
        "invalid": "Usa hasta 256 caracteres.",
        "missing": "Este recuerdo ya no está disponible. Vuelve a buscarlo.",
        "unindexed": "Install.command · Ejecuta el instalador para reconstruir el índice. Los recuerdos se conservarán.",
        "empty": "Sin resultados. Prueba una palabra más corta o un número como #12.",
        "launch": "Abre Recall.command en una terminal.",
    },
    "fr": {
        "help": "Mes souvenirs   /clear Effacer   q Fermer",
        "original": "Original",
        "controls": "p Précédent   n Suivant   b Résultats",
        "manual": "Enregistré par vous",
        "automatic": "Enregistré automatiquement",
        "confirmed": "Confirmé par vous",
        "choose": "Saisissez un numéro pour lire le texte original ou relancez la recherche.",
        "number": "Numéro inconnu.   b Résultats",
        "unavailable": "Impossible de lire les archives locales.",
        "invalid": "Limite de 256 caractères.",
        "missing": "Souvenir indisponible. Relancez la recherche.",
        "unindexed": "Install.command · Relancez l’installation pour reconstruire l’index. Vos souvenirs seront conservés.",
        "empty": "Aucun résultat. Essayez un mot plus court ou un numéro comme #12.",
        "launch": "Ouvrez Recall.command dans un terminal.",
    },
    "de": {
        "help": "Erinnerungen   /clear Leeren   q Schließen",
        "original": "Original",
        "controls": "p Zurück   n Weiter   b Treffer",
        "manual": "Selbst gespeichert",
        "automatic": "Automatisch gespeichert",
        "confirmed": "Von dir bestätigt",
        "choose": "Nummer für den Originaltext eingeben oder erneut suchen.",
        "number": "Unbekannte Nummer.   b Treffer",
        "unavailable": "Das lokale Archiv ist nicht lesbar.",
        "invalid": "Höchstens 256 Zeichen.",
        "missing": "Eintrag nicht verfügbar. Suche erneut.",
        "unindexed": "Install.command · Starte die Installation erneut, um den Index aufzubauen. Deine Erinnerungen bleiben erhalten.",
        "empty": "Keine Treffer. Versuche ein kürzeres Wort oder eine Nummer wie #12.",
        "launch": "Recall.command im Terminal öffnen.",
    },
    "it": {
        "help": "Cerca ricordi   /clear Pulisci   q Chiudi",
        "original": "Originale",
        "controls": "p Indietro   n Avanti   b Risultati",
        "manual": "Salvato da te",
        "automatic": "Salvato in automatico",
        "confirmed": "Confermato da te",
        "choose": "Digita un numero per leggere il testo originale o cerca di nuovo.",
        "number": "Numero non valido.   b Risultati",
        "unavailable": "Impossibile leggere l’archivio locale.",
        "invalid": "Usa al massimo 256 caratteri.",
        "missing": "Ricordo non disponibile. Ripeti la ricerca.",
        "unindexed": "Install.command · Esegui di nuovo l’installazione per ricreare l’indice. I ricordi resteranno intatti.",
        "empty": "Nessun risultato. Prova una parola più breve o un numero come #12.",
        "launch": "Apri Recall.command nel terminale.",
    },
    "pt-BR": {
        "help": "Buscar memórias   /clear Limpar   q Fechar",
        "original": "Original",
        "controls": "p Anterior   n Próxima   b Resultados",
        "manual": "Salva por você",
        "automatic": "Salva automaticamente",
        "confirmed": "Confirmada por você",
        "choose": "Digite o número para ler o original ou pesquise novamente.",
        "number": "Número inválido.   b Resultados",
        "unavailable": "Não foi possível ler o arquivo local.",
        "invalid": "Use até 256 caracteres.",
        "missing": "Memória indisponível. Faça uma nova busca.",
        "unindexed": "Install.command · Execute o instalador para recriar o índice. Suas memórias serão mantidas.",
        "empty": "Nada encontrado. Tente uma palavra menor ou um número como #12.",
        "launch": "Abra Recall.command em um terminal.",
    },
    "ru": {
        "help": "Мои воспоминания   /clear Очистить   q Закрыть",
        "original": "Оригинал",
        "controls": "p Назад   n Далее   b Результаты",
        "manual": "Сохранено вручную",
        "automatic": "Автоматически",
        "confirmed": "Подтверждено вами",
        "choose": "Введите номер, чтобы прочитать оригинал, или повторите поиск.",
        "number": "Нет такого номера.   b Результаты",
        "unavailable": "Не удаётся прочесть локальный архив.",
        "invalid": "Не более 256 символов.",
        "missing": "Запись недоступна. Повторите поиск.",
        "unindexed": "Install.command · Запустите установщик для обновления индекса. Записи сохранятся.",
        "empty": "Ничего не найдено. Введите слово покороче или номер, например #12.",
        "launch": "Откройте Recall.command в терминале.",
    },
    "nl": {
        "help": "Herinneringen   /clear Wissen   q Sluiten",
        "original": "Origineel",
        "controls": "p Vorige   n Volgende   b Resultaten",
        "manual": "Zelf bewaard",
        "automatic": "Automatisch bewaard",
        "confirmed": "Door jou bevestigd",
        "choose": "Typ een nummer voor de oorspronkelijke tekst of zoek opnieuw.",
        "number": "Onbekend nummer.   b Resultaten",
        "unavailable": "Het lokale archief is niet leesbaar.",
        "invalid": "Maximaal 256 tekens.",
        "missing": "Niet meer beschikbaar. Zoek opnieuw.",
        "unindexed": "Install.command · Start de installatie opnieuw om de index te herstellen. Je herinneringen blijven bewaard.",
        "empty": "Niets gevonden. Probeer een korter woord of een nummer zoals #12.",
        "launch": "Open Recall.command in een terminal.",
    },
    "pl": {
        "help": "Wspomnienia   /clear Wyczyść   q Zamknij",
        "original": "Oryginał",
        "controls": "p Wstecz   n Dalej   b Wyniki",
        "manual": "Zapis ręczny",
        "automatic": "Zapis automatyczny",
        "confirmed": "Potwierdzone",
        "choose": "Wpisz numer, by przeczytać oryginał, lub wyszukaj ponownie.",
        "number": "Nie ma takiego numeru.   b Wyniki",
        "unavailable": "Nie można odczytać lokalnego archiwum.",
        "invalid": "Maksymalnie 256 znaków.",
        "missing": "Wpis niedostępny. Wyszukaj ponownie.",
        "unindexed": "Install.command · Uruchom instalator, aby odbudować indeks. Wspomnienia zostaną zachowane.",
        "empty": "Brak wyników. Spróbuj krótszego słowa lub numeru, np. #12.",
        "launch": "Otwórz Recall.command w terminalu.",
    },
    "tr": {
        "help": "Anılarım   /clear Temizle   q Kapat",
        "original": "Aslı",
        "controls": "p Önceki   n Sonraki   b Sonuçlar",
        "manual": "Elle kaydedildi",
        "automatic": "Otomatik kaydedildi",
        "confirmed": "Sen onayladın",
        "choose": "Aslını okumak için numara girin veya yeniden arayın.",
        "number": "Geçersiz numara.   b Sonuçlar",
        "unavailable": "Yerel arşiv okunamıyor.",
        "invalid": "En çok 256 karakter kullan.",
        "missing": "Bu kayıt artık yok. Yeniden ara.",
        "unindexed": "Install.command · Dizini yenilemek için yükleyiciyi tekrar çalıştır. Anıların korunur.",
        "empty": "Sonuç yok. Daha kısa bir sözcük veya #12 gibi bir numara dene.",
        "launch": "Terminalde Recall.command dosyasını açın.",
    },
    "id": {
        "help": "Cari kenangan   /clear Bersihkan   q Tutup",
        "original": "Teks asli",
        "controls": "p Sebelumnya   n Berikutnya   b Hasil",
        "manual": "Disimpan sendiri",
        "automatic": "Disimpan otomatis",
        "confirmed": "Dikonfirmasi sendiri",
        "choose": "Masukkan nomor untuk membaca teks asli atau cari lagi.",
        "number": "Nomor tidak ditemukan.   b Hasil",
        "unavailable": "Arsip lokal tidak dapat dibaca.",
        "invalid": "Maksimal 256 karakter.",
        "missing": "Catatan tidak tersedia. Cari lagi.",
        "unindexed": "Install.command · Jalankan pemasang untuk membuat ulang indeks. Kenangan tetap tersimpan.",
        "empty": "Tidak ada hasil. Coba kata lebih pendek atau nomor seperti #12.",
        "launch": "Buka Recall.command di terminal.",
    },
    "vi": {
        "help": "Tìm kỷ niệm   /clear Xóa màn hình   q Đóng",
        "original": "Bản gốc",
        "controls": "p Đoạn trước   n Đoạn sau   b Kết quả",
        "manual": "Lưu thủ công",
        "automatic": "Tự động lưu",
        "confirmed": "Bạn đã xác nhận",
        "choose": "Nhập số để đọc bản gốc hoặc tìm lại.",
        "number": "Không có số này.   b Kết quả",
        "unavailable": "Không đọc được kho lưu trữ trên máy.",
        "invalid": "Tối đa 256 ký tự.",
        "missing": "Kỷ niệm không còn khả dụng. Hãy tìm lại.",
        "unindexed": "Install.command · Chạy lại trình cài đặt để tạo lại chỉ mục. Kỷ niệm vẫn được giữ.",
        "empty": "Không có kết quả. Thử từ ngắn hơn hoặc mã như #12.",
        "launch": "Mở Recall.command trong cửa sổ dòng lệnh.",
    },
    "th": {
        "help": "ค้นหาความทรงจำ   /clear ล้างหน้าจอ   q ปิด",
        "original": "ต้นฉบับ",
        "controls": "p ก่อนหน้า   n ถัดไป   b ผลลัพธ์",
        "manual": "บันทึกเอง",
        "automatic": "บันทึกอัตโนมัติ",
        "confirmed": "ยืนยันแล้ว",
        "choose": "ใส่หมายเลขเพื่ออ่านต้นฉบับหรือค้นหาใหม่",
        "number": "ไม่มีหมายเลขนี้   b ผลลัพธ์",
        "unavailable": "อ่านข้อมูลในเครื่องไม่ได้",
        "invalid": "ไม่เกิน 256 อักขระ",
        "missing": "ไม่พบรายการนี้ โปรดค้นหาอีกครั้ง",
        "unindexed": "Install.command · เรียกใช้ตัวติดตั้งเพื่อสร้างดัชนีใหม่ ความทรงจำจะยังอยู่",
        "empty": "ไม่พบผลลัพธ์ ลองใช้คำสั้นลงหรือหมายเลข เช่น #12",
        "launch": "เปิด Recall.command ในเทอร์มินัล",
    },
    "hi": {
        "help": "यादें खोजें   /clear साफ़ करें   q बंद करें",
        "original": "मूल पाठ",
        "controls": "p पिछला   n अगला   b परिणाम",
        "manual": "खुद सहेजा",
        "automatic": "अपने आप सहेजा",
        "confirmed": "आपने पुष्टि की",
        "choose": "मूल पाठ पढ़ने के लिए क्रमांक लिखें या फिर खोजें।",
        "number": "यह क्रमांक नहीं मिला।   b परिणाम",
        "unavailable": "स्थानीय संग्रह पढ़ा नहीं जा सका।",
        "invalid": "अधिकतम 256 अक्षर लिखें।",
        "missing": "यह याद उपलब्ध नहीं है। फिर खोजें।",
        "unindexed": "Install.command · इंडेक्स दोबारा बनाने के लिए इंस्टॉलर फिर चलाएँ। यादें सुरक्षित रहेंगी।",
        "empty": "कोई नतीजा नहीं। छोटा शब्द या #12 जैसा नंबर डालें।",
        "launch": "टर्मिनल में Recall.command खोलें।",
    },
    "ar": {
        "help": "ابحث في ذكرياتك   /clear مسح   q إغلاق",
        "original": "النص الأصلي",
        "controls": "p السابق   n التالي   b النتائج",
        "manual": "حفظ يدوي",
        "automatic": "حفظ تلقائي",
        "confirmed": "أكّدته بنفسك",
        "choose": "أدخل رقمًا لقراءة النص الأصلي أو ابحث مجددًا.",
        "number": "الرقم غير موجود.   b النتائج",
        "unavailable": "تعذرت قراءة الأرشيف المحلي.",
        "invalid": "الحد الأقصى 256 حرفًا.",
        "missing": "لم يعد السجل متاحًا. ابحث مجددًا.",
        "unindexed": "Install.command · شغّل برنامج التثبيت لإعادة إنشاء الفهرس. ستبقى ذكرياتك محفوظة.",
        "empty": "لا نتائج. جرّب كلمة أقصر أو رقمًا مثل ⁦#12⁩.",
        "launch": "افتح Recall.command في نافذة الطرفية.",
    },
    "sv": {
        "help": "Hitta minnen   /clear Rensa   q Stäng",
        "original": "Original",
        "controls": "p Föregående   n Nästa   b Resultat",
        "manual": "Sparat av dig",
        "automatic": "Sparat automatiskt",
        "confirmed": "Bekräftat av dig",
        "choose": "Ange ett nummer för att läsa originalet eller sök igen.",
        "number": "Numret finns inte.   b Resultat",
        "unavailable": "Det lokala arkivet kan inte läsas.",
        "invalid": "Använd högst 256 tecken.",
        "missing": "Minnet är inte tillgängligt. Sök igen.",
        "unindexed": "Install.command · Kör installationsprogrammet igen för att bygga om indexet. Dina minnen finns kvar.",
        "empty": "Inga träffar. Prova ett kortare ord eller ett nummer som #12.",
        "launch": "Öppna Recall.command i en terminal.",
    },
}


def display_language():
    """Read only the optional language setting. Never create a store or repair permissions."""
    try:
        path = core.database_path(None)
        for item in (path.parent, path, *(path.with_name(path.name + suffix) for suffix in ("-wal", "-shm", "-journal"))):
            try:
                info = item.lstat()
            except FileNotFoundError:
                if item in (path, path.parent):
                    return language.DEFAULT
                continue
            if item == path.parent:
                if not stat.S_ISDIR(info.st_mode):
                    return language.DEFAULT
            elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                return language.DEFAULT
            if os.name == "posix" and (info.st_uid != os.geteuid() or info.st_mode & 0o077):
                return language.DEFAULT
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=.25)) as db:
            db.execute("PRAGMA query_only=ON")
            core.check_schema(db, allow_init=False)
            return language.get_language(db)
    except (ValueError, OSError, sqlite3.Error):
        return language.DEFAULT


def safe(text, multiline=False):
    """Neutralize C0/C1, terminal escapes and direction overrides before display."""
    def display(char):
        if char == "\n" and multiline:
            return char
        if char.isspace():
            return " "
        if char == "\u200d" or char.isprintable():
            return char
        return "�"

    return "".join(map(display, text))


def cells(char):
    if unicodedata.combining(char) or char in "\u200d\ufe0f":
        return 0
    return 2 if unicodedata.east_asian_width(char) in ("F", "W") else 1


def preview(text, width):
    text = safe(text)
    for index, char in enumerate(text):
        width -= cells(char)
        if width < 1:
            return text[:index] + "…"
    return text


def screens(text, width, height):
    """Fit a source page into the alternate screen, which need not scroll."""
    text = safe(text, multiline=True)
    parts = []
    start = row = column = 0
    for index, char in enumerate(text):
        size = cells(char)
        if column + size > width:
            row += 1
            column = 0
        if row >= height:
            parts.append((start, text[start:index]))
            row = column = 0
            start = index
        if char == "\n":
            row += 1
            column = 0
        else:
            column += size
    parts.append((start, text[start:]))
    return parts


def lookup(args, query=None):
    try:
        if query is None:
            return core.run(args)
        return core.run(args, io.BytesIO(query.encode("utf-8")))
    except (Exception, SystemExit):
        # Never display exceptions, query text, paths or backend diagnostics.
        return {"error": "unavailable"}


def session(reader, writer, size, code="en"):
    """Only explicit searches can establish the list of selectable records."""
    words = MESSAGES[code]
    hits = []
    source = None
    parts = []
    index = 0
    notice = ""
    while True:
        width, height = size()
        width, height = width or 80, height or 24
        writer.write(CLEAR + words["help"] + "\n\n")
        if notice:
            writer.write(notice + "\n")
            notice = ""
        elif source:
            start, text = parts[index]
            first = int(source["offset"]) + start + 1
            last = first + len(text) - 1
            writer.write(f"{words['original']}  {first}–{last} / {int(source['total'])}\n")
            writer.write(text + "\n\n" + words["controls"] + "\n")
        elif hits:
            for num, hit in enumerate(hits, 1):
                label = words[hit["source"]] if hit.get("source") in ("manual", "automatic", "confirmed") else ""
                snippet = preview(hit["snippet"], max(8, width - 6 - sum(map(cells, label))))
                writer.write(f"{num}. {label}  {snippet}\n")
            writer.write("\n" + words["choose"] + "\n")
        writer.write("\n› ")
        writer.flush()
        raw = reader.readline()
        if not raw:
            return
        query = raw.strip()
        key = query.lower()
        if key in ("q", "/quit", "/exit", "退出"):
            return
        if key in ("/clear", "清屏"):
            hits, source, parts = [], None, []
            continue
        if key in ("b", "返回"):
            source, parts = None, []
            continue
        if not query:
            continue

        if key in ("p", "上一页", "上一屏", "n", "下一页", "下一屏"):
            if not source:
                continue
            forward = key in ("n", "下一页", "下一屏")
            if forward and index + 1 < len(parts):
                index += 1
                continue
            if not forward and index > 0:
                index -= 1
                continue
            if forward:
                offset = source.get("next_offset")
                if offset is None:
                    continue
            else:
                if not source["offset"]:
                    continue
                offset = max(0, source["offset"] - PAGE)
            record = source["id"]
        elif hits and query.isdecimal() and len(query) <= 2:
            number = int(query)
            if not 1 <= number <= len(hits):
                notice = words["number"]
                continue
            hit = hits[number - 1]
            record, offset, forward = hit["id"], hit["offset"], True
        else:
            hits, source, parts = [], None, []
            if query.startswith("/find "):
                query = query[6:].strip()
            if not query or len(query) > 256:
                notice = words["invalid"]
                continue
            result = lookup(["recall"], query)
            if result.get("error"):
                notice = words.get(result["error"], words["unavailable"])
            else:
                hits = result.get("results", [])
                if not hits:
                    notice = words["empty"]
            continue

        source = lookup(["source", str(int(record)), "--offset", str(int(offset))])
        if source.get("error"):
            notice = words.get(source["error"], words["unavailable"])
            hits, source, parts = [], None, []
            continue
        parts = screens(source["text"], max(4, width - 2), max(1, height - 9))
        index = 0 if forward else len(parts) - 1


def main():
    code = display_language()
    if len(sys.argv) != 1 or not (sys.stdin.isatty() and sys.stdout.isatty()) or os.environ.get("TERM") == "dumb":
        print(MESSAGES[code]["launch"], file=sys.stderr)
        return 2
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.write(ENTER)
    try:
        session(sys.stdin, sys.stdout, os.get_terminal_size, code)
    except (KeyboardInterrupt, EOFError):
        pass
    except Exception:
        print(MESSAGES[code]["unavailable"], file=sys.stderr)
        return 1
    finally:
        # Leave the user's original terminal and scrollback untouched.
        sys.stdout.write(CLEAR + LEAVE)
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.addaudithook(deny_network)
    sys.exit(main())
