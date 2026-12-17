// macOS shell for the owner's private, local studio. No HTTP service or remote page.
#import <Cocoa/Cocoa.h>
#import <WebKit/WebKit.h>
#import <ImageIO/ImageIO.h>
#import <PDFKit/PDFKit.h>
#import <UniformTypeIdentifiers/UniformTypeIdentifiers.h>
#import <sys/mount.h>
#import <sys/stat.h>
#import <fcntl.h>
#import <unistd.h>
#import <errno.h>
#import "resume_pdf.h"

// The archive owns the preference. Only static shell labels are localized here.
// No archive access, WebKit storage, user text or translated file paths.
typedef NS_ENUM(NSUInteger, StudioLabel) {
    StudioQuit, StudioEdit, StudioUndo, StudioRedo, StudioCut,
    StudioCopy, StudioPaste, StudioSelectAll, StudioWindow, StudioClose,
    StudioMinimize, StudioConfirm, StudioCancel, StudioOK, StudioBookFile,
    StudioCardFile, StudioResumeFile, StudioOpen, StudioSave,
    StudioPickMedia, StudioPickText, StudioSaveBook, StudioSaveProfile,
    StudioPhotoOpen, StudioPhotoSize, StudioPhotoRead, StudioPhotoProcess, StudioLocalFile,
    StudioPdfLocked, StudioPdfLength, StudioPdfScan, StudioRefresh, StudioInstall,
    StudioReadCommand, StudioFileSize, StudioPermissions, StudioHtmlName, StudioClipboard,
    StudioUnknownFormat, StudioSaveFailed, StudioCheckPreview, StudioCheckFile, StudioFileType,
    StudioLabelCount
};

static NSDictionary<NSString *, NSArray<NSString *> *> *nativeCatalog(void) {
    static NSDictionary *catalog;
    static dispatch_once_t once;
    dispatch_once(&once, ^{
        catalog = @{
            @"en": @[
                @"Quit mylifebook", @"Edit", @"Undo", @"Redo", @"Cut", @"Copy", @"Paste", @"Select All", @"Window",
                @"Close", @"Minimize", @"Confirm", @"Cancel", @"OK", @"My Story", @"Friend Card", @"My Résumé",
                @"Open", @"Save",
                @"Choose a photo or audio recording up to 32 MiB.",
                @"Choose a chat export, plain text file, Word document or searchable PDF up to 32 MiB.",
                @"Use a new filename in a local folder that does not sync.",
                @"Use a new filename in a local folder such as Downloads. Avoid Desktop, Documents and cloud drives.",
                @"Couldn’t open this photo.", @"Choose a JPG, PNG or HEIC photo under 120 megapixels.",
                @"Couldn’t read this photo.", @"Couldn’t process this photo. Try another one.",
                @"Choose a nonempty local file up to 32 MiB.",
                @"Choose a searchable, unencrypted PDF that allows copying and has at most 300 pages.",
                @"Too much text. Split the PDF into smaller files.",
                @"No text found. Run text recognition on your device first.", @"Refresh and try again.",
                @"Reinstall mylifebook to launch the local app.",
                @"Double-click Read.command on your Mac to open the book.",
                @"This file is too large. Select fewer items.",
                @"Check the installation and access to your local archive.",
                @"Choose a new .html filename in a local folder.", @"Couldn’t copy. Try again.",
                @"Unknown export format.", @"Couldn’t save. Use a new .%@ filename in Downloads.",
                @"Check the preview and try exporting again.", @"Check the file format or your local archive.",
                @"Choose a supported file type.",
            ],
            @"zh-CN": @[
                @"退出书房", @"编辑", @"撤销", @"重做", @"剪切", @"复制", @"粘贴", @"全选", @"窗口", @"关闭", @"最小化", @"确认", @"取消", @"好",
                @"我的故事", @"交友卡片", @"我的简历", @"打开", @"保存",
                @"选择一张照片或一段原声，文件不超过 32 MiB。", @"选择一份聊天导出、文字、Word 文档或文字版 PDF，文件不超过 32 MiB。",
                @"另存到个人电脑的非同步目录，请用新的文件名。", @"请选择不参与同步的本机文件夹，例如「下载」。请用新文件名，避开桌面、文稿和云盘。",
                @"无法打开这张照片。", @"请选用小于 1.2 亿像素的 JPG、PNG 或 HEIC 照片。", @"无法读取照片。", @"照片处理失败，请换一张重试。",
                @"请选择本机非空文件，每个不超过 32 MiB。", @"请选择允许复制、未加密且不超过 300 页的文字版 PDF。", @"PDF 文字过多，请分成较小的文件。",
                @"没有提取到文字。扫描件需要先在本机识别成文字。", @"无法读取这次操作，请刷新重试。", @"无法启动本机程序，请重新安装。", @"请在 Mac 上双击 Read.command 阅读。",
                @"这份文件太大，请减少选择的内容后重试。", @"书房没有收到完整的结果，请检查安装与本机档案权限。", @"无法写入，请选本机目录并使用未占用的 .html 文件名。",
                @"复制失败，请重试。", @"无法识别导出格式。", @"无法保存。请在本机「下载」文件夹使用新的 .%@ 文件名。", @"未生成可保存的文件，请检查预览后重试。",
                @"读取失败，请检查文件格式或本机档案。", @"请选择支持的文件格式。",
            ],
            @"zh-TW": @[
                @"結束書房", @"編輯", @"還原", @"重做", @"剪下", @"複製", @"貼上", @"全選", @"視窗", @"關閉", @"縮到最小", @"確認", @"取消", @"好",
                @"我的故事", @"交友卡片", @"我的履歷", @"打開", @"儲存",
                @"選擇一張照片或一段錄音，檔案不可超過 32 MiB。", @"選擇匯出的對話、純文字、Word 文件或文字版 PDF，檔案不可超過 32 MiB。", @"請用新檔名儲存至本機不同步的資料夾。",
                @"請在本機「下載項目」等不同步的資料夾使用新檔名。避開桌面、文件與雲端硬碟。",
                @"打不開這張照片。", @"請選擇小於 1.2 億像素的 JPG、PNG 或 HEIC 照片。", @"無法讀取照片。", @"照片處理失敗，請換一張。",
                @"請選擇非空白的本機檔案，大小不可超過 32 MiB。", @"請選擇允許複製、未加密且不超過 300 頁的文字版 PDF。", @"文字過多，請分割 PDF。",
                @"找不到文字。請先在本機辨識文字。", @"請重新整理後再試。", @"請重新安裝 mylifebook。", @"請在 Mac 上按兩下 Read.command 閱讀。",
                @"檔案太大，請減少選取的內容。", @"請確認安裝狀態和本機資料存取權限。", @"請選擇本機資料夾並使用新的 .html 檔名。", @"無法複製，請再試一次。", @"不明的輸出格式。",
                @"無法儲存。請在「下載項目」使用新的 .%@ 檔名。", @"請確認預覽後再試。", @"請檢查檔案格式或本機資料。", @"請選擇支援的檔案格式。",
            ],
            @"ja": @[
                @"mylifebookを終了", @"編集", @"取り消す", @"やり直す", @"カット", @"コピー", @"ペースト", @"すべてを選択", @"ウインドウ", @"閉じる",
                @"しまう", @"確認", @"キャンセル", @"OK", @"私の物語", @"自己紹介カード", @"履歴書", @"開く", @"保存",
                @"32 MiB 以下の写真または録音を選んでください。", @"32 MiB 以下のチャット履歴、テキスト、Word 書類、または検索可能な PDF を選んでください。",
                @"同期しないローカルフォルダに新しい名前で保存してください。", @"「ダウンロード」など同期しないローカルフォルダに新しい名前で保存してください。デスクトップ、書類、クラウドは使えません。",
                @"写真を開けません。", @"1億2千万画素未満の JPG、PNG、HEIC を選んでください。", @"写真を読み込めません。", @"別の写真を試してください。",
                @"空でない 32 MiB 以下のローカルファイルを選んでください。", @"300ページ以内で暗号化されておらず、テキストをコピーできる PDF を選んでください。",
                @"文字が多すぎます。PDF を分割してください。", @"文字が見つかりません。端末上で文字認識を行ってください。", @"再読み込みしてからやり直してください。",
                @"mylifebook を再インストールしてください。", @"Mac で Read.command をダブルクリックしてください。", @"ファイルが大きすぎます。選択数を減らしてください。",
                @"インストールとローカルデータの権限を確認してください。", @"ローカルフォルダで新しい .html ファイル名を使用してください。", @"コピーできません。やり直してください。",
                @"不明な書き出し形式です。", @"保存できません。「ダウンロード」で新しい .%@ ファイル名を使用してください。", @"プレビューを確認して再度書き出してください。",
                @"ファイル形式またはローカルデータを確認してください。", @"対応する形式を選んでください。",
            ],
            @"ko": @[
                @"mylifebook 종료", @"편집", @"실행 취소", @"다시 실행", @"오려두기", @"복사하기", @"붙여넣기", @"모두 선택", @"윈도우", @"닫기",
                @"최소화", @"확인", @"취소", @"확인", @"내 이야기", @"친구 소개 카드", @"내 이력서", @"열기", @"저장",
                @"32 MiB 이하의 사진이나 녹음을 선택하세요.", @"32 MiB 이하의 대화 내보내기 파일, 텍스트, Word 문서 또는 검색 가능한 PDF를 선택하세요.",
                @"동기화하지 않는 로컬 폴더에 새 이름으로 저장하세요.",
                @"다운로드 등 동기화하지 않는 로컬 폴더에 새 이름으로 저장하세요. 데스크탑, 문서 및 클라우드 드라이브는 제외하세요.",
                @"사진을 열 수 없습니다.", @"1억 2천만 화소 미만의 JPG, PNG, HEIC를 선택하세요.", @"사진을 읽을 수 없습니다.", @"다른 사진을 선택하세요.",
                @"비어 있지 않은 32 MiB 이하의 로컬 파일을 선택하세요.", @"암호화되지 않고 텍스트 복사가 가능한 300쪽 이하의 PDF를 선택하세요.",
                @"텍스트가 너무 많습니다. PDF를 나누세요.", @"텍스트가 없습니다. 기기에서 먼저 문자를 인식하세요.", @"새로고침 후 다시 시도하세요.",
                @"mylifebook을 다시 설치하세요.", @"Mac에서 Read.command를 이중 클릭하세요.", @"파일이 너무 큽니다. 항목 수를 줄이세요.",
                @"설치 상태와 로컬 보관함 권한을 확인하세요.", @"로컬 폴더에 새 .html 파일 이름을 사용하세요.", @"복사할 수 없습니다. 다시 시도하세요.",
                @"알 수 없는 내보내기 형식입니다.", @"저장할 수 없습니다. 다운로드에서 새 .%@ 파일 이름을 사용하세요.", @"미리보기를 확인한 뒤 다시 내보내세요.",
                @"파일 형식이나 로컬 보관함을 확인하세요.", @"지원되는 파일 형식을 선택하세요.",
            ],
            @"es": @[
                @"Salir de mylifebook", @"Edición", @"Deshacer", @"Rehacer", @"Cortar", @"Copiar", @"Pegar",
                @"Seleccionar todo", @"Ventana", @"Cerrar", @"Minimizar", @"Confirmar", @"Cancelar", @"Aceptar",
                @"Mi historia", @"Tarjeta de presentación", @"Mi currículum", @"Abrir", @"Guardar",
                @"Elige una foto o grabación de hasta 32 MiB.",
                @"Elige un chat exportado, un archivo de texto, un documento de Word o un PDF con texto de hasta 32 MiB.",
                @"Usa un nombre nuevo en una carpeta local sin sincronización.",
                @"Usa un nombre nuevo en una carpeta local sin sincronización, como Descargas. Evita Escritorio, Documentos y la nube.",
                @"No se pudo abrir la foto.", @"Elige una foto JPG, PNG o HEIC de menos de 120 megapíxeles.",
                @"No se pudo leer la foto.", @"Prueba con otra foto.",
                @"Elige un archivo local no vacío de hasta 32 MiB.",
                @"Elige un PDF sin cifrar de hasta 300 páginas que permita copiar texto.",
                @"Divide el PDF en archivos más pequeños.",
                @"No se encontró texto. Usa el reconocimiento de texto en tu dispositivo.",
                @"Actualiza y vuelve a intentarlo.", @"Vuelve a instalar mylifebook.",
                @"Haz doble clic en Read.command en tu Mac.",
                @"El archivo es demasiado grande. Selecciona menos elementos.",
                @"Revisa la instalación y los permisos de tu archivo local.",
                @"Usa un nombre .html nuevo en una carpeta local.", @"No se pudo copiar. Inténtalo de nuevo.",
                @"Formato de exportación desconocido.",
                @"No se pudo guardar. Usa un nombre .%@ nuevo en Descargas.",
                @"Revisa la vista previa y vuelve a exportar.", @"Revisa el formato o tu archivo local.",
                @"Elige un formato compatible.",
            ],
            @"fr": @[
                @"Quitter mylifebook", @"Édition", @"Annuler", @"Rétablir", @"Couper", @"Copier", @"Coller",
                @"Tout sélectionner", @"Fenêtre", @"Fermer", @"Réduire", @"Confirmer", @"Annuler", @"OK",
                @"Mon histoire", @"Carte de présentation", @"Mon CV", @"Ouvrir", @"Enregistrer",
                @"Choisissez une photo ou un enregistrement de 32 Mio maximum.",
                @"Choisissez une conversation exportée, un fichier texte, un document Word ou un PDF avec du texte de 32 Mio maximum.",
                @"Choisissez un nouveau nom dans un dossier local non synchronisé.",
                @"Utilisez un nouveau nom dans un dossier local non synchronisé comme Téléchargements. Évitez Bureau, Documents et le stockage en ligne.",
                @"Impossible d’ouvrir cette photo.",
                @"Choisissez une photo JPG, PNG ou HEIC de moins de 120 mégapixels.",
                @"Impossible de lire cette photo.", @"Essayez une autre photo.",
                @"Choisissez un fichier local non vide de 32 Mio maximum.",
                @"Choisissez un PDF non chiffré de 300 pages maximum autorisant la copie du texte.",
                @"Découpez le PDF en fichiers plus petits.",
                @"Aucun texte détecté. Lancez la reconnaissance de texte sur votre appareil.",
                @"Actualisez et réessayez.", @"Réinstallez mylifebook.",
                @"Sur Mac, double-cliquez sur Read.command.",
                @"Fichier trop volumineux. Sélectionnez moins d’éléments.",
                @"Vérifiez l’installation et les autorisations de l’archive locale.",
                @"Utilisez un nouveau nom .html dans un dossier local.", @"Échec de la copie. Réessayez.",
                @"Format d’exportation inconnu.",
                @"Échec de l’enregistrement. Utilisez un nouveau nom .%@ dans Téléchargements.",
                @"Vérifiez l’aperçu et relancez l’exportation.", @"Vérifiez le format ou votre archive locale.",
                @"Choisissez un format compatible.",
            ],
            @"de": @[
                @"mylifebook beenden", @"Bearbeiten", @"Widerrufen", @"Wiederholen", @"Ausschneiden", @"Kopieren",
                @"Einsetzen", @"Alles auswählen", @"Fenster", @"Schließen", @"Im Dock ablegen", @"Bestätigen",
                @"Abbrechen", @"OK", @"Meine Geschichte", @"Kontaktkarte", @"Mein Lebenslauf", @"Öffnen",
                @"Sichern",
                @"Wähle ein Foto oder eine Tonaufnahme mit höchstens 32 MiB.",
                @"Wähle einen Chat-Export, eine Textdatei, ein Word-Dokument oder eine durchsuchbare PDF-Datei mit höchstens 32 MiB.",
                @"Verwende einen neuen Namen in einem nicht synchronisierten lokalen Ordner.",
                @"Wähle einen neuen Namen in einem lokalen Ordner ohne Synchronisierung, etwa Downloads. Vermeide Schreibtisch, Dokumente und Cloud-Speicher.",
                @"Foto kann nicht geöffnet werden.",
                @"Wähle ein JPG-, PNG- oder HEIC-Foto mit weniger als 120 Megapixeln.",
                @"Foto kann nicht gelesen werden.", @"Versuche ein anderes Foto.",
                @"Wähle eine nicht leere lokale Datei mit höchstens 32 MiB.",
                @"Wähle eine unverschlüsselte PDF mit höchstens 300 Seiten und kopierbarem Text.",
                @"Teile die PDF in kleinere Dateien auf.",
                @"Kein Text gefunden. Führe die Texterkennung auf dem Gerät aus.",
                @"Aktualisiere und versuche es erneut.", @"Installiere mylifebook erneut.",
                @"Doppelklicke auf deinem Mac auf Read.command.", @"Datei zu groß. Wähle weniger Einträge.",
                @"Prüfe Installation und Zugriffsrechte des lokalen Archivs.",
                @"Verwende einen neuen .html-Namen in einem lokalen Ordner.",
                @"Kopieren fehlgeschlagen. Versuche es erneut.", @"Unbekanntes Exportformat.",
                @"Sichern fehlgeschlagen. Wähle einen neuen .%@-Namen unter Downloads.",
                @"Prüfe die Vorschau und exportiere erneut.", @"Prüfe Dateiformat oder lokales Archiv.",
                @"Wähle ein unterstütztes Format.",
            ],
            @"it": @[
                @"Esci da mylifebook", @"Modifica", @"Annulla", @"Ripristina", @"Taglia", @"Copia", @"Incolla",
                @"Seleziona tutto", @"Finestra", @"Chiudi", @"Riduci a icona", @"Conferma", @"Annulla", @"OK",
                @"La mia storia", @"Biglietto di presentazione", @"Il mio CV", @"Apri", @"Salva",
                @"Scegli una foto o una registrazione audio fino a 32 MiB.",
                @"Scegli una chat esportata, un file di testo, un documento Word o un PDF con testo fino a 32 MiB.",
                @"Usa un nome nuovo in una cartella locale non sincronizzata.",
                @"Usa un nome nuovo in una cartella locale non sincronizzata come Download. Evita Scrivania, Documenti e unità cloud.",
                @"Impossibile aprire la foto.", @"Scegli una foto JPG, PNG o HEIC sotto i 120 megapixel.",
                @"Impossibile leggere la foto.", @"Prova un’altra foto.",
                @"Scegli un file locale non vuoto fino a 32 MiB.",
                @"Scegli un PDF non cifrato di massimo 300 pagine con testo copiabile.",
                @"Dividi il PDF in file più piccoli.", @"Nessun testo. Esegui il riconoscimento sul dispositivo.",
                @"Aggiorna e riprova.", @"Reinstalla mylifebook.", @"Fai doppio clic su Read.command sul Mac.",
                @"File troppo grande. Seleziona meno elementi.",
                @"Controlla installazione e permessi dell’archivio locale.",
                @"Usa un nuovo nome .html in una cartella locale.", @"Copia non riuscita. Riprova.",
                @"Formato di esportazione sconosciuto.",
                @"Salvataggio non riuscito. Usa un nuovo nome .%@ in Download.",
                @"Controlla l’anteprima e riprova a esportare.", @"Controlla il formato o l’archivio locale.",
                @"Scegli un formato supportato.",
            ],
            @"pt-BR": @[
                @"Encerrar mylifebook", @"Editar", @"Desfazer", @"Refazer", @"Recortar", @"Copiar", @"Colar",
                @"Selecionar tudo", @"Janela", @"Fechar", @"Minimizar", @"Confirmar", @"Cancelar", @"OK",
                @"Minha história", @"Cartão de apresentação", @"Meu currículo", @"Abrir", @"Salvar",
                @"Escolha uma foto ou gravação de até 32 MiB.",
                @"Escolha uma conversa exportada, arquivo de texto, documento do Word ou PDF com texto de até 32 MiB.",
                @"Use um novo nome em uma pasta local sem sincronização.",
                @"Use um novo nome em uma pasta local sem sincronização, como Downloads. Evite Mesa, Documentos e a nuvem.",
                @"Não foi possível abrir a foto.",
                @"Escolha uma foto JPG, PNG ou HEIC com menos de 120 megapixels.", @"Não foi possível ler a foto.",
                @"Tente outra foto.", @"Escolha um arquivo local não vazio de até 32 MiB.",
                @"Escolha um PDF sem criptografia de até 300 páginas que permita copiar o texto.",
                @"Divida o PDF em arquivos menores.",
                @"Nenhum texto encontrado. Use o reconhecimento de texto no dispositivo.",
                @"Atualize e tente novamente.", @"Reinstale o mylifebook.",
                @"Clique duas vezes em Read.command no Mac.", @"Arquivo muito grande. Selecione menos itens.",
                @"Verifique a instalação e as permissões do acervo local.",
                @"Use um novo nome .html em uma pasta local.", @"Erro ao copiar. Tente novamente.",
                @"Formato de exportação desconhecido.", @"Erro ao salvar. Use um novo nome .%@ em Downloads.",
                @"Confira a prévia e exporte novamente.", @"Verifique o formato ou o acervo local.",
                @"Escolha um formato compatível.",
            ],
            @"ru": @[
                @"Завершить mylifebook", @"Правка", @"Отменить", @"Повторить", @"Вырезать", @"Скопировать",
                @"Вставить", @"Выбрать все", @"Окно", @"Закрыть", @"Свернуть", @"Подтвердить", @"Отмена", @"ОК",
                @"Моя история", @"Карточка для знакомства", @"Моё резюме", @"Открыть", @"Сохранить",
                @"Выберите фото или аудиозапись размером до 32 МиБ.",
                @"Выберите экспорт чата, текстовый файл, документ Word или PDF с текстом размером до 32 МиБ.",
                @"Укажите новое имя файла в локальной папке без синхронизации.",
                @"Используйте новое имя в локальной папке без синхронизации, например «Загрузки». Избегайте папок «Рабочий стол», «Документы» и облачных дисков.",
                @"Не удалось открыть фото.", @"Выберите JPG, PNG или HEIC менее 120 мегапикселей.",
                @"Не удалось прочитать фото.", @"Попробуйте другое фото.",
                @"Выберите непустой локальный файл до 32 МиБ.",
                @"Выберите незашифрованный PDF до 300 страниц с возможностью копировать текст.",
                @"Разделите PDF на несколько файлов.", @"Текст не найден. Сначала распознайте его на устройстве.",
                @"Обновите и повторите попытку.", @"Переустановите mylifebook.",
                @"Дважды нажмите Read.command на Mac.", @"Файл слишком большой. Выберите меньше элементов.",
                @"Проверьте установку и доступ к локальному архиву.",
                @"Введите новое имя файла .html в локальной папке.", @"Ошибка копирования. Повторите попытку.",
                @"Неизвестный формат экспорта.",
                @"Ошибка сохранения. Введите новое имя файла .%@ в папке «Загрузки».",
                @"Проверьте предпросмотр и повторите экспорт.", @"Проверьте формат файла или локальный архив.",
                @"Выберите поддерживаемый формат.",
            ],
            @"nl": @[
                @"Stop mylifebook", @"Wijzig", @"Herstel", @"Opnieuw", @"Knip", @"Kopieer", @"Plak",
                @"Selecteer alles", @"Venster", @"Sluit", @"Minimaliseer", @"Bevestig", @"Annuleer", @"OK",
                @"Mijn verhaal", @"Kennismakingskaart", @"Mijn cv", @"Open", @"Bewaar",
                @"Kies een foto of geluidsopname van maximaal 32 MiB.",
                @"Kies een geëxporteerde chat, tekstbestand, Word-document of doorzoekbare pdf van maximaal 32 MiB.",
                @"Gebruik een nieuwe naam in een lokale map zonder synchronisatie.",
                @"Gebruik een nieuwe naam in een lokale map zonder synchronisatie, zoals Downloads. Vermijd Bureaublad, Documenten en cloudopslag.",
                @"Foto kan niet worden geopend.",
                @"Kies een JPG-, PNG- of HEIC-foto van minder dan 120 megapixels.",
                @"Foto kan niet worden gelezen.", @"Probeer een andere foto.",
                @"Kies een niet-leeg lokaal bestand van maximaal 32 MiB.",
                @"Kies een onbeveiligde pdf van maximaal 300 pagina’s met kopieerbare tekst.",
                @"Splits de pdf in kleinere bestanden.",
                @"Geen tekst gevonden. Gebruik eerst tekstherkenning op je apparaat.",
                @"Vernieuw en probeer het opnieuw.", @"Installeer mylifebook opnieuw.",
                @"Dubbelklik op Read.command op je Mac.", @"Bestand te groot. Selecteer minder onderdelen.",
                @"Controleer de installatie en toegang tot het lokale archief.",
                @"Gebruik een nieuwe .html-naam in een lokale map.", @"Kopiëren mislukt. Probeer opnieuw.",
                @"Onbekende exportindeling.", @"Bewaren mislukt. Kies een nieuwe .%@-naam in Downloads.",
                @"Controleer de voorvertoning en exporteer opnieuw.",
                @"Controleer de indeling of het lokale archief.", @"Kies een ondersteunde bestandsindeling.",
            ],
            @"pl": @[
                @"Zakończ mylifebook", @"Edycja", @"Cofnij", @"Ponów", @"Wytnij", @"Kopiuj", @"Wklej",
                @"Zaznacz wszystko", @"Okno", @"Zamknij", @"Minimalizuj", @"Potwierdź", @"Anuluj", @"OK",
                @"Moja historia", @"Wizytówka", @"Moje CV", @"Otwórz", @"Zachowaj",
                @"Wybierz zdjęcie lub nagranie do 32 MiB.",
                @"Wybierz eksport czatu, plik tekstowy, dokument Word lub PDF z tekstem do 32 MiB.",
                @"Użyj nowej nazwy w lokalnym folderze bez synchronizacji.",
                @"Użyj nowej nazwy w lokalnym folderze bez synchronizacji, np. Pobrane. Unikaj Biurka, Dokumentów i dysków w chmurze.",
                @"Nie można otworzyć zdjęcia.", @"Wybierz zdjęcie JPG, PNG lub HEIC poniżej 120 megapikseli.",
                @"Nie można odczytać zdjęcia.", @"Spróbuj innego zdjęcia.",
                @"Wybierz niepusty plik lokalny do 32 MiB.",
                @"Wybierz niezaszyfrowany PDF do 300 stron, który pozwala kopiować tekst.",
                @"Podziel PDF na mniejsze pliki.", @"Nie znaleziono tekstu. Rozpoznaj tekst na urządzeniu.",
                @"Odśwież i spróbuj ponownie.", @"Zainstaluj ponownie mylifebook.",
                @"Kliknij dwukrotnie Read.command na Macu.", @"Plik za duży. Wybierz mniej elementów.",
                @"Sprawdź instalację i dostęp do lokalnego archiwum.",
                @"Użyj nowej nazwy pliku .html w folderze lokalnym.", @"Nie udało się skopiować. Spróbuj ponownie.",
                @"Nieznany format eksportu.", @"Błąd zapisu. Użyj nowej nazwy pliku .%@ w folderze Pobrane.",
                @"Sprawdź podgląd i ponów eksport.", @"Sprawdź format lub archiwum lokalne.",
                @"Wybierz obsługiwany format.",
            ],
            @"tr": @[
                @"mylifebook’tan Çık", @"Düzen", @"Geri Al", @"Yinele", @"Kes", @"Kopyala", @"Yapıştır",
                @"Tümünü Seç", @"Pencere", @"Kapat", @"Simge Durumuna Küçült", @"Onayla", @"Vazgeç", @"Tamam",
                @"Hikâyem", @"Tanışma kartı", @"Özgeçmişim", @"Aç", @"Kaydet",
                @"En fazla 32 MiB boyutunda bir fotoğraf veya ses kaydı seçin.",
                @"Dışa aktarılan sohbet, metin, Word belgesi veya aranabilir PDF seçin. En fazla 32 MiB.",
                @"Eşitlenmeyen yerel bir klasörde yeni bir ad kullanın.",
                @"İndirilenler gibi eşitlenmeyen yerel bir klasörde yeni bir ad kullanın. Masaüstü, Belgeler ve bulut sürücülerinden kaçının.",
                @"Fotoğraf açılamadı.", @"120 megapikselin altında JPG, PNG veya HEIC seçin.",
                @"Fotoğraf okunamadı.", @"Başka bir fotoğraf deneyin.",
                @"En fazla 32 MiB boyutunda boş olmayan yerel dosya seçin.",
                @"En fazla 300 sayfalık, şifresiz, metin kopyalamaya izin veren PDF seçin.",
                @"PDF’yi küçük dosyalara bölün.", @"Metin bulunamadı. Önce aygıtta metin tanımayı çalıştırın.",
                @"Yenileyip tekrar deneyin.", @"mylifebook’u yeniden yükleyin.",
                @"Mac’te Read.command dosyasını çift tıklayın.", @"Dosya çok büyük. Daha az öğe seçin.",
                @"Kurulumu ve yerel arşiv izinlerini kontrol edin.",
                @"Yerel bir klasörde yeni .html dosya adı kullanın.", @"Kopyalanamadı. Tekrar deneyin.",
                @"Bilinmeyen dışa aktarma biçimi.",
                @"Kaydedilemedi. İndirilenler’de yeni bir .%@ dosya adı kullanın.",
                @"Önizlemeyi kontrol edip tekrar dışa aktarın.", @"Dosya biçimini veya yerel arşivi kontrol edin.",
                @"Desteklenen bir biçim seçin.",
            ],
            @"id": @[
                @"Keluar dari mylifebook", @"Edit", @"Urung", @"Ulangi", @"Potong", @"Salin", @"Tempel",
                @"Pilih Semua", @"Jendela", @"Tutup", @"Minimalkan", @"Konfirmasi", @"Batal", @"Oke",
                @"Cerita saya", @"Kartu perkenalan", @"CV saya", @"Buka", @"Simpan",
                @"Pilih foto atau rekaman audio hingga 32 MiB.",
                @"Pilih ekspor obrolan, teks, dokumen Word, atau PDF berisi teks hingga 32 MiB.",
                @"Gunakan nama baru di folder lokal yang tidak disinkronkan.",
                @"Gunakan nama baru di folder lokal tanpa sinkronisasi seperti Unduhan. Hindari Desktop, Dokumen, dan penyimpanan awan.",
                @"Foto tidak dapat dibuka.", @"Pilih foto JPG, PNG, atau HEIC di bawah 120 megapiksel.",
                @"Foto tidak terbaca.", @"Coba foto lain.", @"Pilih file lokal tidak kosong hingga 32 MiB.",
                @"Pilih PDF tanpa enkripsi hingga 300 halaman yang teksnya dapat disalin.",
                @"Pisahkan PDF menjadi file lebih kecil.",
                @"Teks tidak ditemukan. Gunakan pengenalan teks di perangkat terlebih dahulu.",
                @"Segarkan dan coba lagi.", @"Instal ulang mylifebook.", @"Klik dua kali Read.command di Mac.",
                @"File terlalu besar. Pilih lebih sedikit item.", @"Periksa instalasi dan akses arsip lokal.",
                @"Gunakan nama .html baru di folder lokal.", @"Penyalinan gagal. Coba lagi.",
                @"Format ekspor tidak dikenal.", @"Gagal menyimpan. Gunakan nama .%@ baru di Unduhan.",
                @"Periksa pratinjau dan ekspor lagi.", @"Periksa format atau arsip lokal.",
                @"Pilih format yang didukung.",
            ],
            @"vi": @[
                @"Thoát mylifebook", @"Sửa", @"Hoàn tác", @"Làm lại", @"Cắt", @"Sao chép", @"Dán", @"Chọn tất cả",
                @"Cửa sổ", @"Đóng", @"Thu nhỏ", @"Xác nhận", @"Hủy", @"OK", @"Câu chuyện của tôi",
                @"Thẻ giới thiệu", @"CV của tôi", @"Mở", @"Lưu",
                @"Chọn ảnh hoặc bản ghi âm tối đa 32 MiB.",
                @"Chọn tệp trò chuyện đã xuất, văn bản, tài liệu Word hoặc PDF có văn bản, tối đa 32 MiB.",
                @"Dùng tên mới trong thư mục cục bộ không đồng bộ hóa.",
                @"Dùng tên mới trong thư mục cục bộ không đồng bộ hóa như Tải về. Tránh Màn hình nền, Tài liệu và ổ đĩa đám mây.",
                @"Không mở được ảnh.", @"Chọn ảnh JPG, PNG hoặc HEIC dưới 120 megapixel.", @"Không đọc được ảnh.",
                @"Hãy thử ảnh khác.", @"Chọn tệp cục bộ không rỗng, tối đa 32 MiB.",
                @"Chọn PDF không mã hóa, tối đa 300 trang và cho phép sao chép văn bản.",
                @"Tách PDF thành các tệp nhỏ hơn.",
                @"Không tìm thấy văn bản. Hãy nhận dạng văn bản trên thiết bị trước.", @"Làm mới rồi thử lại.",
                @"Cài lại mylifebook.", @"Bấm hai lần vào Read.command trên máy Mac.",
                @"Tệp quá lớn. Chọn ít mục hơn.", @"Kiểm tra cài đặt và quyền truy cập kho lưu trữ cục bộ.",
                @"Dùng tên .html mới trong thư mục cục bộ.", @"Không sao chép được. Thử lại.",
                @"Định dạng xuất không xác định.", @"Không lưu được. Dùng tên .%@ mới trong Tải về.",
                @"Kiểm tra bản xem trước rồi xuất lại.", @"Kiểm tra định dạng hoặc kho lưu trữ cục bộ.",
                @"Chọn định dạng được hỗ trợ.",
            ],
            @"th": @[
                @"ออกจาก mylifebook", @"แก้ไข", @"เลิกทำ", @"ทำซ้ำ", @"ตัด", @"คัดลอก", @"วาง", @"เลือกทั้งหมด",
                @"หน้าต่าง", @"ปิด", @"ย่อหน้าต่าง", @"ยืนยัน", @"ยกเลิก", @"ตกลง", @"เรื่องราวของฉัน",
                @"การ์ดแนะนำตัว", @"ประวัติย่อของฉัน", @"เปิด", @"บันทึก",
                @"เลือกภาพถ่ายหรือไฟล์บันทึกเสียงขนาดไม่เกิน 32 MiB",
                @"เลือกแชตที่ส่งออก ไฟล์ข้อความ เอกสาร Word หรือ PDF ที่ค้นหาข้อความได้ ขนาดไม่เกิน 32 MiB",
                @"ตั้งชื่อใหม่ในโฟลเดอร์บนเครื่องที่ไม่ได้ซิงค์",
                @"ใช้ชื่อใหม่ในโฟลเดอร์บนเครื่องที่ไม่ได้ซิงค์ เช่น ดาวน์โหลด หลีกเลี่ยงเดสก์ท็อป เอกสาร และไดรฟ์คลาวด์",
                @"เปิดภาพไม่ได้", @"เลือกภาพ JPG, PNG หรือ HEIC ต่ำกว่า 120 ล้านพิกเซล", @"อ่านภาพไม่ได้",
                @"ลองใช้ภาพอื่น", @"เลือกไฟล์บนเครื่องที่ไม่ว่างและไม่เกิน 32 MiB",
                @"เลือก PDF ไม่เข้ารหัส ไม่เกิน 300 หน้า และคัดลอกข้อความได้", @"แบ่ง PDF เป็นไฟล์เล็กลง",
                @"ไม่พบข้อความ โปรดใช้การรู้จำข้อความบนอุปกรณ์ก่อน", @"รีเฟรชแล้วลองอีกครั้ง",
                @"ติดตั้ง mylifebook ใหม่", @"คลิกสองครั้งที่ Read.command บน Mac",
                @"ไฟล์ใหญ่เกินไป เลือกรายการน้อยลง", @"ตรวจสอบการติดตั้งและสิทธิ์เข้าถึงคลังบนเครื่อง",
                @"ใช้ชื่อไฟล์ .html ใหม่ในโฟลเดอร์บนเครื่อง", @"คัดลอกไม่ได้ ลองอีกครั้ง", @"ไม่รู้จักรูปแบบส่งออก",
                @"บันทึกไม่ได้ ใช้ชื่อ .%@ ใหม่ในดาวน์โหลด", @"ตรวจสอบตัวอย่างแล้วส่งออกอีกครั้ง",
                @"ตรวจสอบรูปแบบไฟล์หรือคลังบนเครื่อง", @"เลือกรูปแบบที่รองรับ",
            ],
            @"hi": @[
                @"mylifebook बंद करें", @"संपादन", @"पूर्ववत करें", @"फिर से करें", @"काटें", @"कॉपी करें",
                @"पेस्ट करें", @"सभी चुनें", @"विंडो", @"बंद करें", @"छोटा करें", @"पुष्टि करें", @"रद्द करें",
                @"ठीक है", @"मेरी कहानी", @"परिचय कार्ड", @"मेरा बायोडाटा", @"खोलें", @"सहेजें",
                @"32 MiB तक की फ़ोटो या ऑडियो रिकॉर्डिंग चुनें।",
                @"32 MiB तक की निर्यात की गई चैट, टेक्स्ट फ़ाइल, Word दस्तावेज़ या खोजने योग्य PDF चुनें।",
                @"सिंक न होने वाले स्थानीय फ़ोल्डर में नया नाम इस्तेमाल करें।",
                @"डाउनलोड जैसे स्थानीय फ़ोल्डर में नया नाम इस्तेमाल करें जो सिंक नहीं होता। डेस्कटॉप, दस्तावेज़ और क्लाउड ड्राइव से बचें।",
                @"फ़ोटो नहीं खुली।", @"120 मेगापिक्सेल से कम की JPG, PNG या HEIC फ़ोटो चुनें।",
                @"फ़ोटो पढ़ी नहीं जा सकी।", @"दूसरी फ़ोटो आज़माएँ।",
                @"32 MiB तक की स्थानीय फ़ाइल चुनें जो खाली न हो।",
                @"300 पन्नों तक की बिना एन्क्रिप्शन वाली PDF चुनें जिसका टेक्स्ट कॉपी हो सके।",
                @"PDF को छोटी फ़ाइलों में बाँटें।", @"टेक्स्ट नहीं मिला। पहले डिवाइस पर टेक्स्ट पहचान चलाएँ।",
                @"रीफ़्रेश करके फिर कोशिश करें।", @"mylifebook फिर से इंस्टॉल करें।",
                @"Mac पर Read.command पर डबल-क्लिक करें।", @"फ़ाइल बहुत बड़ी है। कम आइटम चुनें।",
                @"इंस्टॉलेशन और स्थानीय संग्रह की अनुमतियाँ जाँचें।", @"स्थानीय फ़ोल्डर में नया .html नाम दें।",
                @"कॉपी नहीं हुआ। फिर कोशिश करें।", @"अज्ञात निर्यात फ़ॉर्मैट।",
                @"सहेज नहीं सके। डाउनलोड में नया .%@ नाम दें।", @"प्रीव्यू जाँचें और दोबारा निर्यात करें।",
                @"फ़ाइल फ़ॉर्मैट या स्थानीय संग्रह जाँचें।", @"समर्थित फ़ॉर्मैट चुनें।",
            ],
            @"ar": @[
                @"إنهاء mylifebook", @"تحرير", @"تراجع", @"إعادة", @"قص", @"نسخ", @"لصق", @"تحديد الكل", @"نافذة",
                @"إغلاق", @"تصغير", @"تأكيد", @"إلغاء", @"موافق", @"قصتي", @"بطاقة تعارف", @"سيرتي الذاتية", @"فتح",
                @"حفظ",
                @"اختر صورة أو تسجيلًا صوتيًا لا يتجاوز 32 MiB.",
                @"اختر محادثة مصدّرة أو ملفًا نصيًا أو مستند Word أو ملف PDF قابلًا للبحث بحجم لا يتجاوز 32 MiB.",
                @"استخدم اسمًا جديدًا في مجلد محلي لا تتم مزامنته.",
                @"استخدم اسمًا جديدًا في مجلد محلي غير متزامن مثل التنزيلات. تجنّب سطح المكتب والمستندات والتخزين السحابي.",
                @"تعذّر فتح الصورة.", @"اختر صورة JPG أو PNG أو HEIC بأقل من 120 ميغابكسل.",
                @"تعذّرت قراءة الصورة.", @"جرّب صورة أخرى.", @"اختر ملفًا محليًا غير فارغ لا يتجاوز 32 MiB.",
                @"اختر ملف PDF غير مشفّر لا يتجاوز 300 صفحة ويسمح بنسخ النص.", @"قسّم ملف PDF إلى ملفات أصغر.",
                @"لم يُعثر على نص. استخدم التعرّف على النص في جهازك أولًا.", @"حدّث الصفحة وحاول مجددًا.",
                @"أعد تثبيت mylifebook.", @"انقر مرتين على Read.command في Mac.",
                @"الملف كبير جدًا. اختر عناصر أقل.", @"تحقّق من التثبيت وأذونات الأرشيف المحلي.",
                @"استخدم اسم ملف ‎.html جديدًا في مجلد محلي.", @"تعذّر النسخ. حاول مجددًا.",
                @"تنسيق تصدير غير معروف.", @"تعذّر الحفظ. استخدم اسم ملف ‎.%@ جديدًا في التنزيلات.",
                @"راجع المعاينة وأعد التصدير.", @"تحقّق من التنسيق أو الأرشيف المحلي.", @"اختر تنسيقًا مدعومًا.",
            ],
            @"sv": @[
                @"Avsluta mylifebook", @"Redigera", @"Ångra", @"Gör om", @"Klipp ut", @"Kopiera", @"Klistra in",
                @"Markera allt", @"Fönster", @"Stäng", @"Minimera", @"Bekräfta", @"Avbryt", @"OK",
                @"Min berättelse", @"Presentationskort", @"Mitt CV", @"Öppna", @"Spara",
                @"Välj ett foto eller en ljudinspelning på högst 32 MiB.",
                @"Välj en exporterad chatt, en textfil, ett Word-dokument eller en sökbar PDF på högst 32 MiB.",
                @"Använd ett nytt filnamn i en lokal mapp som inte synkroniseras.",
                @"Använd ett nytt filnamn i en lokal mapp utan synkronisering, till exempel Hämtade filer. Undvik Skrivbord, Dokument och molnlagring.",
                @"Bilden kunde inte öppnas.", @"Välj en JPG-, PNG- eller HEIC-bild under 120 megapixlar.",
                @"Bilden kunde inte läsas.", @"Prova en annan bild.",
                @"Välj en lokal fil med innehåll på högst 32 MiB.",
                @"Välj en okrypterad PDF på högst 300 sidor med kopierbar text.",
                @"Dela upp PDF-filen i mindre filer.",
                @"Ingen text hittades. Kör textigenkänning på enheten först.", @"Uppdatera och försök igen.",
                @"Installera om mylifebook.", @"Dubbelklicka på Read.command på din Mac.",
                @"Filen är för stor. Välj färre objekt.",
                @"Kontrollera installationen och åtkomsten till det lokala arkivet.",
                @"Använd ett nytt .html-namn i en lokal mapp.", @"Kunde inte kopiera. Försök igen.",
                @"Okänt exportformat.", @"Kunde inte spara. Använd ett nytt .%@-namn i Hämtade filer.",
                @"Kontrollera förhandsvisningen och exportera igen.",
                @"Kontrollera filformatet eller det lokala arkivet.", @"Välj ett format som stöds.",
            ],
        };
    });
    return catalog;
}

// Both the main thread and the serial file worker can report a localized error.
static NSString *nativeLanguage = @"en";
static NSString *nativeText(StudioLabel label) {
    NSDictionary *catalog = nativeCatalog();
    @synchronized (catalog) {
        return catalog[nativeLanguage][label];
    }
}

static BOOL updateNativeLanguage(id code) {
    NSDictionary *catalog = nativeCatalog();
    if (![code isKindOfClass:NSString.class] || [catalog[code] count] != StudioLabelCount) return NO;
    @synchronized (catalog) {
        if ([nativeLanguage isEqual:code]) return NO;
        nativeLanguage = [code copy];
        return YES;
    }
}

static const NSUInteger STUDIO_MAX_INPUT = 32 * 1024 * 1024;
static NSDictionary *failure(NSString *message) { return @{@"error": message}; }

static NSArray<NSString *> *studioAssets(void) {
    return @[@"index.html", @"style.css", @"profile.css", @"locale.js", @"app.js", @"social.js", @"profile.js"];
}

static BOOL localURL(NSURL *url) {
    if (!url.isFileURL || url.host.length) return NO;
    struct statfs fs;
    return !statfs(url.URLByDeletingLastPathComponent.fileSystemRepresentation, &fs)
        && (fs.f_flags & MNT_LOCAL);
}

// The browser never supplies paths. Read only the file picked by the owner.
static NSData *readSource(NSURL *url) {
    if (!localURL(url)) return nil;
    int fd = open(url.fileSystemRepresentation, O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_NOFOLLOW);
    if (fd < 0) return nil;
    struct stat info;
    struct statfs fs;
    if (fstat(fd,&info) || !S_ISREG(info.st_mode) || info.st_size <= 0 ||
        info.st_size > STUDIO_MAX_INPUT || fstatfs(fd, &fs) || !(fs.f_flags & MNT_LOCAL)) {
        close(fd);
        return nil;
    }
    NSFileHandle *file = [[NSFileHandle alloc] initWithFileDescriptor:fd closeOnDealloc:YES];
    NSData *raw = [file readDataOfLength:STUDIO_MAX_INPUT+1];
    [file closeFile];
    return raw.length == info.st_size && raw.length <= STUDIO_MAX_INPUT ? raw : nil;
}

static NSDictionary *imageData(NSData *raw) {
    CGImageSourceRef source = CGImageSourceCreateWithData((__bridge CFDataRef)raw, NULL);
    if (!source) return failure(nativeText(StudioPhotoOpen));
    NSString *kind = (__bridge NSString *)CGImageSourceGetType(source);
    NSDictionary *info = CFBridgingRelease(CGImageSourceCopyPropertiesAtIndex(source,0,NULL));
    double pixels = [info[(__bridge NSString *)kCGImagePropertyPixelWidth] doubleValue] *
                    [info[(__bridge NSString *)kCGImagePropertyPixelHeight] doubleValue];
    if (![@[@"public.jpeg",@"public.png",@"public.heic",@"public.heif"] containsObject:kind ?: @""] ||
        !(pixels > 0 && pixels <= 120000000)) {
        CFRelease(source);
        return failure(nativeText(StudioPhotoSize));
    }
    NSDictionary *exif = info[(__bridge NSString *)kCGImagePropertyExifDictionary];
    NSString *stamp = exif[(__bridge NSString *)kCGImagePropertyExifDateTimeOriginal];
    NSString *day = @"";
    if ([stamp isKindOfClass:NSString.class] && stamp.length >= 10) {
        NSString *s = [[stamp substringToIndex:10] stringByReplacingOccurrencesOfString:@":" withString:@"-"];
        NSDateFormatter *fmt = [NSDateFormatter new];
        fmt.locale = [[NSLocale alloc] initWithLocaleIdentifier:@"en_US_POSIX"];
        fmt.dateFormat = @"yyyy-MM-dd";
        NSDate *date = [fmt dateFromString:s];
        if (date && [[fmt stringFromDate:date] isEqualToString:s]) day = s;
    }
    NSDictionary *thumb = @{(__bridge NSString *)kCGImageSourceCreateThumbnailFromImageAlways:@YES,
        (__bridge NSString *)kCGImageSourceCreateThumbnailWithTransform:@YES,
        (__bridge NSString *)kCGImageSourceThumbnailMaxPixelSize:@2560};
    CGImageRef img = CGImageSourceCreateThumbnailAtIndex(source,0,(__bridge CFDictionaryRef)thumb);
    CFRelease(source);
    if (!img) return failure(nativeText(StudioPhotoRead));
    // Encode pixels only, never copy the source image dictionary, GPS or thumbnails.
    NSMutableData *jpeg = [NSMutableData data];
    CGImageDestinationRef encoder = CGImageDestinationCreateWithData((__bridge CFMutableDataRef)jpeg,
                                                CFSTR("public.jpeg"),1,NULL);
    BOOL encoded = NO;
    if (encoder) {
        NSDictionary *options = @{(__bridge NSString *)kCGImageDestinationLossyCompressionQuality:@0.88};
        CGImageDestinationAddImage(encoder,img,(__bridge CFDictionaryRef)options);
        encoded = CGImageDestinationFinalize(encoder);
        CFRelease(encoder);
    }
    CGImageRelease(img);
    if (!encoded || jpeg.length > STUDIO_MAX_INPUT) return failure(nativeText(StudioPhotoProcess));
    return @{@"mime":@"image/jpeg", @"data":[jpeg base64EncodedStringWithOptions:0], @"date":day};
}

static NSDictionary *pickedData(NSURL *url, BOOL media) {
    NSData *raw = readSource(url);
    if (!raw) return failure(nativeText(StudioLocalFile));
    NSString *ext = url.pathExtension.lowercaseString;
    if (media) {
        NSDictionary *types = @{@"m4a":@"audio/mp4",@"mp3":@"audio/mpeg",@"wav":@"audio/wav"};
        if (types[ext]) return @{@"mime":types[ext], @"data":[raw base64EncodedStringWithOptions:0], @"date":@""};
        return imageData(raw);
    }
    NSString *name = url.lastPathComponent;
    if ([ext isEqualToString:@"pdf"]) {
        PDFDocument *document = [[PDFDocument alloc] initWithData:raw];
        if (!document || document.isLocked || !document.allowsCopying || document.pageCount > 300)
            return failure(nativeText(StudioPdfLocked));
        NSMutableString *text = [NSMutableString string];
        for (NSUInteger i = 0; i < document.pageCount; i++) {
            @autoreleasepool {
                NSString *page = [[document pageAtIndex:i].string
                    stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
                if (page.length) {
                    if (text.length) [text appendString:@"\n\n"];
                    [text appendString:page];
                }
                if (text.length > 4194304) return failure(nativeText(StudioPdfLength));
            }
        }
        if (!text.length) return failure(nativeText(StudioPdfScan));
        raw = [text dataUsingEncoding:NSUTF8StringEncoding];
        name = [name stringByAppendingPathExtension:@"txt"];
    }
    return @{@"op":@"preview",@"name":name,@"data":[raw base64EncodedStringWithOptions:0]};
}

static NSURL *homeURL(void) {
    return [NSURL fileURLWithPath:NSProcessInfo.processInfo.environment[@"HOME"] isDirectory:YES];
}

static BOOL writeNewHTML(NSURL *url, NSString *html) {
    if (![url.pathExtension.lowercaseString isEqualToString:@"html"] || !localURL(url)) return NO;
    // Only create new files. Finder's replace confirmation cannot discard an existing document.
    return [[html dataUsingEncoding:NSUTF8StringEncoding] writeToURL:url
                                                  options:NSDataWritingWithoutOverwriting error:NULL];
}

// Only user-selected destinations are accepted. Match the archive's known
// sync-folder exclusions, including the macOS Desktop and Documents aliases.
static BOOL allowedFolder(NSString *path) {
    if (!path.absolutePath) return NO;
    NSArray *blocked = @[@"cloudstorage", @"mobile documents", @"icloud drive", @"icloudrive",
        @"iclouddrive", @"dropbox", @"onedrive", @"google drive", @"googledrive",
        @"my drive", @"box sync", @"box drive", @"nextcloud", @"owncloud", @"syncthing",
        @"pcloud drive", @"proton drive", @"..", @"."];
    for (NSString *item in path.lowercaseString.pathComponents) {
        if ([blocked containsObject:item] || [item hasPrefix:@"onedrive -"] ||
            [item hasPrefix:@"dropbox ("] || [item hasPrefix:@"googledrive-"]) return NO;
    }
    NSString *volume = @"/system/volumes/data/";
    NSString *normal = path.lowercaseString;
    if ([normal hasPrefix:volume]) normal = [normal substringFromIndex:volume.length - 1];
    for (NSString *dir in @[@"Desktop", @"Documents"]) {
        NSString *root = [homeURL().path stringByAppendingPathComponent:dir].lowercaseString;
        if ([normal isEqual:root] || [normal hasPrefix:[root stringByAppendingString:@"/"]]) return NO;
    }
    return YES;
}

static BOOL writeProfileFile(NSURL *url, NSString *format, NSData *data) {
    if (!url.isFileURL || url.host.length || !data.length ||
        ![@[@"html", @"docx", @"png", @"pdf"] containsObject:format] ||
        ![url.pathExtension.lowercaseString isEqual:format]) return NO;
    NSString *folder = url.URLByDeletingLastPathComponent.path;
    if (!allowedFolder(folder) || [url.lastPathComponent containsString:@"/"]) return NO;
    // Check the directory we actually opened and create the file relative to
    // that descriptor. Refuse symbolic links and existing destinations.
    int dir = open(folder.fileSystemRepresentation, O_RDONLY|O_DIRECTORY|O_CLOEXEC|O_NOFOLLOW_ANY);
    if (dir < 0) return NO;
    struct statfs fs;
    char physical[MAXPATHLEN];
    if (fstatfs(dir, &fs) || !(fs.f_flags & MNT_LOCAL) || fcntl(dir,F_GETPATH,physical) ||
        !allowedFolder([NSFileManager.defaultManager stringWithFileSystemRepresentation:physical
                                                                                length:strlen(physical)])) {
        close(dir);
        return NO;
    }
    NSString *name = url.lastPathComponent;
    int file = openat(dir, name.fileSystemRepresentation,
                      O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW, 0600);
    if (file < 0) { close(dir); return NO; }
    const uint8_t *p = data.bytes;
    NSUInteger left = data.length;
    while (left) {
        ssize_t written = write(file, p, left);
        if (written < 0 && errno == EINTR) continue;
        if (written <= 0) break;
        p += written;
        left -= (NSUInteger)written;
    }
    BOOL ok = !left && fsync(file) == 0;
    if (!ok) {
        struct stat created, current;
        if (!fstat(file, &created) && !fstatat(dir, name.fileSystemRepresentation, &current, AT_SYMLINK_NOFOLLOW)
            && created.st_dev == current.st_dev && created.st_ino == current.st_ino)
            unlinkat(dir, name.fileSystemRepresentation, 0);
    }
    if (close(file) != 0) ok = NO;
    close(dir);
    return ok;
}

// Python rechecks the selection and returns only that artifact. Never infer a
// format from a filename, honor a path from the page, or echo the payload to JS.
static NSData *profilePayload(NSString *format, NSDictionary *result) {
    if (![format isKindOfClass:NSString.class] || ![format isEqual:result[@"format"]] ||
        result[@"error"]) return nil;
    if ([format isEqual:@"pdf"]) {
        if (![result[@"data"] isKindOfClass:NSDictionary.class]) return nil;
        NSData *pdf = TecillasResumePDF(result[@"data"]);
        if (pdf.length > STUDIO_MAX_INPUT || pdf.length < 32 || memcmp(pdf.bytes,"%PDF-",5)) return nil;
        return pdf;
    }
    NSString *value = result[@"data"];
    if (![value isKindOfClass:NSString.class] || !value.length) return nil;
    if ([format isEqual:@"copy"] || [format isEqual:@"html"]) {
        NSUInteger cap = [format isEqual:@"copy"] ? 256 * 1024 : 4 * 1024 * 1024;
        if (value.length > cap || [value lengthOfBytesUsingEncoding:NSUTF8StringEncoding] > cap ||
            ![value stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet].length)
            return nil;
        return [value dataUsingEncoding:NSUTF8StringEncoding];
    }
    if (![@[@"png", @"docx"] containsObject:format] || value.length > (STUDIO_MAX_INPUT+2)/3*4) return nil;
    NSData *raw = [[NSData alloc] initWithBase64EncodedString:value options:0];
    if (raw.length > STUDIO_MAX_INPUT || raw.length < 32) return nil;
    const uint8_t *bytes = raw.bytes;
    if ([format isEqual:@"png"]) {
        if (memcmp(bytes, "\211PNG\r\n\032\n\000\000\000\015IHDR", 16) ||
            memcmp(bytes+raw.length-12, "\000\000\000\000IEND\256B\140\202", 12)) return nil;
    } else {
        if (memcmp(bytes, "PK\003\004", 4)) return nil;
        for (NSString *required in @[@"[Content_Types].xml", @"word/document.xml"]) {
            NSData *needle = [required dataUsingEncoding:NSUTF8StringEncoding];
            if ([raw rangeOfData:needle options:0 range:NSMakeRange(0,raw.length)].location == NSNotFound) return nil;
        }
    }
    return raw;
}

static BOOL copyProfileText(NSPasteboard *board, NSData *data) {
    NSString *text = [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding];
    if (!text.length) return NO;
    [board prepareForNewContentsWithOptions:NSPasteboardContentsCurrentHostOnly];
    return [board setString:text forType:NSPasteboardTypeString];
}

#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
@interface Studio : NSObject <NSApplicationDelegate,WKNavigationDelegate,WKUIDelegate,WKScriptMessageHandler,WKURLSchemeHandler,
    WebUIDelegate,WebPolicyDelegate,WebResourceLoadDelegate,WebFrameLoadDelegate>
@property(nonatomic,strong) NSWindow *window;
@property(nonatomic,strong) WebView *local;
@property(nonatomic) BOOL ready;
@property(nonatomic) BOOL attached;
@property(nonatomic,strong) WKWebView *web;
@property(nonatomic,copy) NSString *python;
@property(nonatomic,copy) NSString *root;
@property(nonatomic,strong) NSURL *page;
@property(nonatomic,strong) dispatch_queue_t tasks;
@end

@implementation Studio

- (NSDictionary *)run:(NSDictionary *)request {
    BOOL reader = [request[@"op"] isEqual:@"readBook"];
    NSString *file = reader ? @"scripts/open_book.py" : @"scripts/studio.py";
    NSTask *task = [NSTask new];
    task.executableURL = [NSURL fileURLWithPath:self.python];
    task.arguments = @[@"-E", @"-s", @"-S", @"-B", [self.root stringByAppendingPathComponent:file]];
    task.currentDirectoryURL = [NSURL fileURLWithPath:self.root isDirectory:YES];
    // The existing book viewer checks for an interactive local terminal.
    // All archive data for other operations travels solely through anonymous pipes.
    NSPipe *input = [NSPipe pipe], *output = [NSPipe pipe];
    NSData *payload = nil;
    if (!reader) {
        task.standardInput = input;
        task.standardOutput = output;
        task.standardError = NSFileHandle.fileHandleWithNullDevice;
        payload = [NSJSONSerialization dataWithJSONObject:request options:0 error:NULL];
        if (!payload) return failure(nativeText(StudioRefresh));
    }
    if (![task launchAndReturnError:NULL]) return failure(nativeText(StudioInstall));
    if (reader) {
        [task waitUntilExit];
        return task.terminationStatus == 0 ? @{@"opened":@YES} : failure(nativeText(StudioReadCommand));
    }
    NSFileHandle *writer = input.fileHandleForWriting;
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0), ^{
        [writer writeData:payload error:NULL];
        [writer closeAndReturnError:NULL];
    });
    BOOL profile = [request[@"op"] isEqual:@"profileExport"];
    NSUInteger limit = 48 * 1024 * 1024;
    NSFileHandle *readerPipe = output.fileHandleForReading;
    NSData *answer;
    if (profile) {
        NSMutableData *buffer = [NSMutableData data];
        while (buffer.length <= limit) {
            @autoreleasepool {
                NSData *chunk = [readerPipe readDataOfLength:65536];
                if (!chunk.length) break;
                [buffer appendData:chunk];
            }
        }
        answer = buffer;
    } else answer = [readerPipe readDataToEndOfFile];
    if (profile && answer.length > limit) {
        [readerPipe closeAndReturnError:NULL];
        if (task.running) [task terminate];
        [task waitUntilExit];
        return failure(nativeText(StudioFileSize));
    }
    [task waitUntilExit];
    id result = answer.length ? [NSJSONSerialization JSONObjectWithData:answer options:0 error:NULL] : nil;
    if (![result isKindOfClass:NSDictionary.class] || (task.terminationStatus && !result[@"error"]))
        return failure(nativeText(StudioPermissions));
    return result;
}

- (void)respond:(NSDictionary *)result token:(NSNumber *)token {
    if (self.local) {
        NSData *data = [NSJSONSerialization dataWithJSONObject:@[token, result] options:0 error:NULL];
        NSString *json = [[NSString alloc] initWithData:data encoding:NSUTF8StringEncoding];
        if (json) [self.local.windowScriptObject callWebScriptMethod:@"receiveTecillasReply" withArguments:@[json]];
        return;
    }
    [self.web callAsyncJavaScript:@"window.tecillasReply(token, result)"
                        arguments:@{@"token": token, @"result": result}
                          inFrame:nil inContentWorld:WKContentWorld.pageWorld completionHandler:nil];
}

- (void)exportFile:(NSString *)html token:(NSNumber *)token {
    NSSavePanel *panel = [NSSavePanel savePanel];
    panel.allowedContentTypes = @[UTTypeHTML];
    panel.prompt = nativeText(StudioSave);
    panel.canCreateDirectories = YES;
    panel.nameFieldStringValue = [nativeText(StudioBookFile) stringByAppendingPathExtension:@"html"];
    panel.directoryURL = [homeURL() URLByAppendingPathComponent:@"Downloads" isDirectory:YES];
    panel.message = nativeText(StudioSaveBook);
    [panel beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse response) {
        if (response != NSModalResponseOK) {
            [self respond:@{@"cancelled":@YES} token:token];
            return;
        }
        NSURL *destination = panel.URL;
        dispatch_async(self.tasks, ^{
            BOOL ok = writeNewHTML(destination, html);
            dispatch_async(dispatch_get_main_queue(), ^{
                [self respond:ok ? @{@"saved":@YES} : failure(nativeText(StudioHtmlName))
                        token:token];
            });
        });
    }];
}

- (void)saveProfile:(NSData *)data format:(NSString *)format token:(NSNumber *)token {
    if ([format isEqual:@"copy"]) {
        BOOL ok = copyProfileText(NSPasteboard.generalPasteboard, data);
        [self respond:ok ? @{@"saved":@YES} : failure(nativeText(StudioClipboard)) token:token];
        return;
    }
    UTType *type = [UTType typeWithFilenameExtension:format];
    if (!type) { [self respond:failure(nativeText(StudioUnknownFormat)) token:token]; return; }
    NSSavePanel *panel = [NSSavePanel savePanel];
    panel.allowedContentTypes = @[type];
    panel.prompt = nativeText(StudioSave);
    panel.allowsOtherFileTypes = NO;
    panel.canCreateDirectories = YES;
    NSString *name = [format isEqual:@"png"] ? nativeText(StudioCardFile) : nativeText(StudioResumeFile);
    panel.nameFieldStringValue = [name stringByAppendingPathExtension:format];
    panel.directoryURL = [homeURL() URLByAppendingPathComponent:@"Downloads" isDirectory:YES];
    panel.message = nativeText(StudioSaveProfile);
    [panel beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse response) {
        if (response != NSModalResponseOK) {
            [self respond:@{@"cancelled":@YES} token:token];
            return;
        }
        NSURL *destination = panel.URL;
        dispatch_async(self.tasks, ^{
            BOOL ok = writeProfileFile(destination,format,data);
            dispatch_async(dispatch_get_main_queue(), ^{
                NSString *message = [NSString stringWithFormat:nativeText(StudioSaveFailed),format];
                [self respond:ok ? @{@"saved":@YES} : failure(message) token:token];
            });
        });
    }];
}

- (void)queue:(NSDictionary *)request file:(NSURL *)url token:(NSNumber *)token {
    dispatch_async(self.tasks, ^{
        @autoreleasepool {
            NSDictionary *result;
            NSData *artifact = nil;
            BOOL profile = [request[@"op"] isEqual:@"profileExport"];
            BOOL media = [request[@"op"] isEqual:@"pickMedia"];
            @try {
                NSDictionary *action = url ? pickedData(url, media) : request;
                result = (media || action[@"error"]) ? action : [self run:action];
                if (profile) {
                    artifact = profilePayload(request[@"format"],result);
                    NSString *error = result[@"error"];
                    result = failure([error isKindOfClass:NSString.class] && error.length && error.length <= 150 ?
                                        error : nativeText(StudioCheckPreview));
                }
            } @catch (NSException *exception) {
                result = failure(nativeText(StudioCheckFile));
            }
            dispatch_async(dispatch_get_main_queue(), ^{
                if (([request[@"op"] isEqual:@"state"] || [request[@"op"] isEqual:@"language"]) &&
                    !result[@"error"] && updateNativeLanguage(result[@"language"])) {
                    [self installStudioMenu];
                }
                if (profile && artifact)
                    [self saveProfile:artifact format:request[@"format"] token:token];
                else if ([request[@"op"] isEqual:@"export"] && [result[@"html"] isKindOfClass:NSString.class])
                    [self exportFile:result[@"html"] token:token];
                else [self respond:result token:token];
            });
        }
    });
}

- (void)userContentController:(WKUserContentController *)controller didReceiveScriptMessage:(WKScriptMessage *)message {
    if (!message.frameInfo.mainFrame || message.webView != self.web ||
        ![message.frameInfo.request.URL.path isEqual:self.page.path] ||
        ![message.frameInfo.request.URL.scheme isEqual:self.page.scheme] ||
        ![message.frameInfo.request.URL.host isEqual:self.page.host] ||
        ![message.body isKindOfClass:NSDictionary.class]) return;
    self.ready = YES;
    [self receive:message.body];
}

- (void)receive:(NSDictionary *)message {
    NSNumber *token = message[@"token"];
    NSDictionary *request = message[@"request"];
    if (![token isKindOfClass:NSNumber.class] || token.longLongValue != token.doubleValue ||
        ![request isKindOfClass:NSDictionary.class] ||
        ![request[@"op"] isKindOfClass:NSString.class]) return;
    NSString *op = request[@"op"];
    BOOL media = [op isEqual:@"pickMedia"];
    if (!media && ![op isEqual:@"pick"]) {
        [self queue:request file:nil token:token];
        return;
    }
    NSOpenPanel *panel = [NSOpenPanel openPanel];
    panel.prompt = nativeText(StudioOpen);
    panel.message = media ? nativeText(StudioPickMedia) :
                            nativeText(StudioPickText);
    panel.allowsMultipleSelection = NO;
    panel.canChooseDirectories = NO;
    panel.canChooseFiles = YES;
    panel.resolvesAliases = NO;
    NSArray *extensions = media ? @[@"jpg",@"jpeg",@"png",@"heic",@"heif",@"m4a",@"mp3",@"wav"] :
        @[@"json",@"jsonl",@"txt",@"md",@"markdown",@"docx",@"zip",@"pdf"];
    NSMutableArray *types = [NSMutableArray array];
    for (NSString *ext in extensions) {
        UTType *type = [UTType typeWithFilenameExtension:ext];
        if (type) [types addObject:type];
    }
    panel.allowedContentTypes = types;
    [panel beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse response) {
        if (response == NSModalResponseOK && panel.URL &&
            [extensions containsObject:panel.URL.pathExtension.lowercaseString])
            [self queue:request file:panel.URL token:token];
        else [self respond:response == NSModalResponseOK ? failure(nativeText(StudioFileType)) :
                                             @{@"cancelled":@YES} token:token];
    }];
}

// Serve only packaged assets by name. The WebView never receives file:// access.
- (void)webView:(WKWebView *)webView startURLSchemeTask:(id<WKURLSchemeTask>)task {
    NSURL *url = task.request.URL;
    NSString *name = url.lastPathComponent;
    NSString *mime = [name isEqual:@"index.html"] ? @"text/html" :
        @{@"css":@"text/css",@"js":@"application/javascript"}[name.pathExtension];
    NSData *asset = nil;
    if ([url.host isEqual:@"studio"] && [studioAssets() containsObject:name] && mime &&
        [url.path isEqual:[@"/" stringByAppendingString:name]] &&
        ![name containsString:@"/"] && ![name hasPrefix:@"."] && !url.query) {
        NSString *file = [[self.root stringByAppendingPathComponent:@"studio"] stringByAppendingPathComponent:name];
        asset = readSource([NSURL fileURLWithPath:file]);
    }
    if (!asset) {
        [task didFailWithError:[NSError errorWithDomain:NSURLErrorDomain code:NSURLErrorResourceUnavailable userInfo:nil]];
        return;
    }
    [task didReceiveResponse:[[NSURLResponse alloc] initWithURL:url MIMEType:mime
                                        expectedContentLength:asset.length textEncodingName:@"utf-8"]];
    [task didReceiveData:asset];
    [task didFinish];
}
- (void)webView:(WKWebView *)webView stopURLSchemeTask:(id<WKURLSchemeTask>)task {
    // Small local assets complete synchronously on the same queue.
}

- (void)webView:(WKWebView *)webView decidePolicyForNavigationAction:(WKNavigationAction *)action
        decisionHandler:(void (^)(WKNavigationActionPolicy))decide {
    NSURL *target = action.request.URL;
    BOOL valid = action.targetFrame.mainFrame && [target.scheme isEqual:self.page.scheme] &&
        [target.host isEqual:self.page.host] &&
        [target.path isEqual:self.page.path] && !target.query &&
        action.navigationType != WKNavigationTypeLinkActivated;
    decide(valid ? WKNavigationActionPolicyAllow : WKNavigationActionPolicyCancel);
}

- (void)webView:(WKWebView *)webView runOpenPanelWithParameters:(WKOpenPanelParameters *)parameters
 initiatedByFrame:(WKFrameInfo *)frame completionHandler:(void (^)(NSArray<NSURL *> *))completion {
    completion(nil); // Direct input[type=file] is not a path to the archive.
}
- (void)webView:(WKWebView *)webView runJavaScriptConfirmPanelWithMessage:(NSString *)message
         initiatedByFrame:(WKFrameInfo *)frame completionHandler:(void (^)(BOOL))completion {
    NSAlert *alert = [NSAlert new];
    alert.messageText = message;
    [alert addButtonWithTitle:nativeText(StudioConfirm)];
    [alert addButtonWithTitle:nativeText(StudioCancel)];
    [alert beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse reply) {
        completion(reply == NSAlertFirstButtonReturn);
    }];
}
- (void)webView:(WKWebView *)webView runJavaScriptAlertPanelWithMessage:(NSString *)message
       initiatedByFrame:(WKFrameInfo *)frame completionHandler:(void (^)(void))completion {
    NSAlert *alert = [NSAlert new];
    alert.messageText = message;
    [alert addButtonWithTitle:nativeText(StudioOK)];
    [alert beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse reply) { completion(); }];
}


// WebKit's helper process cannot start in some managed macOS environments.
// In that case keep the same local page, CSP and data-only request protocol.
// Both renderers accept only the packaged document and its scripts and styles.
- (NSURL *)assetURL:(NSString *)file {
    return [NSURL fileURLWithPath:[[self.root stringByAppendingPathComponent:@"studio"]
                                    stringByAppendingPathComponent:file]];
}

- (void)openLocalRenderer {
    if (self.local || self.ready) return;
    [self.web stopLoading];
    [self.web.configuration.userContentController removeScriptMessageHandlerForName:@"tecillas"];
    self.web.navigationDelegate = nil;
    self.web.UIDelegate = nil;
    self.web = nil;
    self.local = [[WebView alloc] initWithFrame:self.window.contentView.bounds frameName:nil groupName:nil];
    WebPreferences *prefs = [[WebPreferences alloc] initWithIdentifier:@"TecillasLocal"];
    prefs.autosaves = NO;
    prefs.privateBrowsingEnabled = YES;
    prefs.cacheModel = WebCacheModelDocumentViewer;
    prefs.javaScriptCanOpenWindowsAutomatically = NO;
    prefs.plugInsEnabled = NO;
    self.local.preferences = prefs;
    self.local.policyDelegate = self;
    self.local.resourceLoadDelegate = self;
    self.local.frameLoadDelegate = self;
    self.local.UIDelegate = self;
    self.window.contentView = self.local;
    NSURL *index = [self assetURL:@"index.html"];
    NSData *html = readSource(index);
    if (html) [self.local.mainFrame loadData:html MIMEType:@"text/html"
                  textEncodingName:@"utf-8" baseURL:index];
}

- (NSURLRequest *)webView:(WebView *)sender resource:(id)identifier willSendRequest:(NSURLRequest *)request
         redirectResponse:(NSURLResponse *)redirect fromDataSource:(WebDataSource *)source {
    if (redirect || sender != self.local) return nil;
    NSURL *url = request.URL;
    if ([url.scheme isEqual:@"data"] || [url.scheme isEqual:@"blob"]) return request;
    for (NSString *name in studioAssets()) {
        if ([url isEqual:[self assetURL:name]]) return request;
    }
    return nil;
}

- (void)webView:(WebView *)sender decidePolicyForNavigationAction:(NSDictionary *)action
        request:(NSURLRequest *)request frame:(WebFrame *)frame decisionListener:(id<WebPolicyDecisionListener>)decision {
    if (sender == self.local && frame == sender.mainFrame && [request.URL isEqual:[self assetURL:@"index.html"]]
        && !self.attached) [decision use];
    else [decision ignore];
}

- (void)webView:(WebView *)sender decidePolicyForNewWindowAction:(NSDictionary *)action
        request:(NSURLRequest *)request newFrameName:(NSString *)name decisionListener:(id<WebPolicyDecisionListener>)decision {
    [decision ignore];
}

- (void)webView:(WebView *)sender didClearWindowObject:(WebScriptObject *)object forFrame:(WebFrame *)frame {
    if (self.attached || sender != self.local || frame != sender.mainFrame) return;
    // A fresh WebView can deliver a transient about:blank before the real page.
    NSString *location = [object evaluateWebScript:@"document.URL"];
    if (![location isKindOfClass:NSString.class] ||
        ![[NSURL URLWithString:location] isEqual:[self assetURL:@"index.html"]]) return;
    self.attached = YES;
    [object setValue:self forKey:@"tecillasLocal"];
    [object evaluateWebScript:@"window.webkit = window.webkit || {};"
         "window.webkit.messageHandlers = {tecillas:{postMessage:function(msg){"
         "window.tecillasLocal.submit(JSON.stringify(msg))}}};"
         "window.receiveTecillasReply = function(str){var args=JSON.parse(str);"
         "window.tecillasReply(args[0],args[1])};"];
}

+ (BOOL)isSelectorExcludedFromWebScript:(SEL)selector { return selector != @selector(submit:); }
+ (BOOL)isKeyExcludedFromWebScript:(const char *)name { return YES; }
+ (NSString *)webScriptNameForSelector:(SEL)selector {
    return selector == @selector(submit:) ? @"submit" : nil;
}
- (void)submit:(NSString *)body {
    if (![body isKindOfClass:NSString.class] || body.length > 64*1024*1024) return;
    id data = [NSJSONSerialization JSONObjectWithData:[body dataUsingEncoding:NSUTF8StringEncoding]
                                              options:0 error:NULL];
    if ([data isKindOfClass:NSDictionary.class])
        dispatch_async(dispatch_get_main_queue(), ^{ [self receive:data]; });
}

- (BOOL)webView:(WebView *)sender runJavaScriptConfirmPanelWithMessage:(NSString *)message
        initiatedByFrame:(WebFrame *)frame {
    NSAlert *alert = [NSAlert new];
    alert.messageText = message;
    [alert addButtonWithTitle:nativeText(StudioConfirm)];
    [alert addButtonWithTitle:nativeText(StudioCancel)];
    return [alert runModal] == NSAlertFirstButtonReturn;
}
- (void)webView:(WebView *)sender runJavaScriptAlertPanelWithMessage:(NSString *)message
        initiatedByFrame:(WebFrame *)frame {
    NSAlert *alert = [NSAlert new];
    alert.messageText = message;
    [alert addButtonWithTitle:nativeText(StudioOK)];
    [alert runModal];
}
- (void)webView:(WebView *)sender runOpenPanelForFileButtonWithResultListener:(id<WebOpenPanelResultListener>)listener
                                                allowMultipleFiles:(BOOL)allowMultipleFiles {
    [listener cancel];
}

- (BOOL)applicationShouldTerminateAfterLastWindowClosed:(NSApplication *)sender { return YES; }

- (void)startStudio {
    self.tasks = dispatch_queue_create("Tecillas.localStudio", DISPATCH_QUEUE_SERIAL);
    self.page = [NSURL URLWithString:@"tecillas://studio/index.html"];
    WKWebViewConfiguration *config = [WKWebViewConfiguration new];
    config.websiteDataStore = WKWebsiteDataStore.nonPersistentDataStore;
    [config setURLSchemeHandler:self forURLScheme:@"tecillas"];
    config.preferences.javaScriptCanOpenWindowsAutomatically = NO;
    [config.userContentController addScriptMessageHandler:self name:@"tecillas"];
    // Restrict browsing and resource loads independently of the page's CSP.
    NSMutableArray *blocked = [NSMutableArray array];
    for (NSString *scheme in @[@"https?", @"wss?", @"ftp", @"file"])
        [blocked addObject:@{@"trigger":@{@"url-filter":[NSString stringWithFormat:@"^%@:",scheme]},
                             @"action":@{@"type":@"block"}}];
    NSString *rules = [[NSString alloc] initWithData:[NSJSONSerialization dataWithJSONObject:blocked options:0 error:NULL]
                                          encoding:NSUTF8StringEncoding];
    // Compile directly into the temporary directory created by Studio.command.
    NSURL *scratch = [NSURL fileURLWithPath:NSProcessInfo.processInfo.arguments.firstObject].URLByDeletingLastPathComponent;
    [[WKContentRuleListStore storeWithURL:scratch] compileContentRuleListForIdentifier:@"TecillasStudioOffline"
            encodedContentRuleList:rules completionHandler:^(WKContentRuleList *list, NSError *error) {
        if (list) [config.userContentController addContentRuleList:list];
        [self openWithConfiguration:list ? config : nil];
    }];
}

- (void)installStudioMenu {
    NSMenu *menu = [NSMenu new];
    NSMenu *app = [NSMenu new];
    [app addItemWithTitle:nativeText(StudioQuit) action:@selector(terminate:) keyEquivalent:@"q"];
    [menu addItemWithTitle:@"" action:NULL keyEquivalent:@""].submenu = app;
    NSMenu *edit = [[NSMenu alloc] initWithTitle:nativeText(StudioEdit)];
    [edit addItemWithTitle:nativeText(StudioUndo) action:@selector(undo:) keyEquivalent:@"z"];
    [edit addItemWithTitle:nativeText(StudioRedo) action:@selector(redo:) keyEquivalent:@"Z"];
    [edit addItemWithTitle:nativeText(StudioCut) action:@selector(cut:) keyEquivalent:@"x"];
    [edit addItemWithTitle:nativeText(StudioCopy) action:@selector(copy:) keyEquivalent:@"c"];
    [edit addItemWithTitle:nativeText(StudioPaste) action:@selector(paste:) keyEquivalent:@"v"];
    [edit addItemWithTitle:nativeText(StudioSelectAll) action:@selector(selectAll:) keyEquivalent:@"a"];
    [menu addItemWithTitle:@"" action:NULL keyEquivalent:@""].submenu = edit;
    NSMenu *windowMenu = [[NSMenu alloc] initWithTitle:nativeText(StudioWindow)];
    [windowMenu addItemWithTitle:nativeText(StudioClose) action:@selector(performClose:) keyEquivalent:@"w"];
    [windowMenu addItemWithTitle:nativeText(StudioMinimize) action:@selector(performMiniaturize:) keyEquivalent:@"m"];
    [menu addItemWithTitle:@"" action:NULL keyEquivalent:@""].submenu = windowMenu;
    NSApp.mainMenu = menu;
}

- (void)openWithConfiguration:(WKWebViewConfiguration *)config {
    [self installStudioMenu];
    NSRect screen = NSScreen.mainScreen.visibleFrame;
    NSRect rect = NSMakeRect(0, 0, MAX(510,MIN(1190,screen.size.width-40)),
                                  MAX(440,MIN(850,screen.size.height-60)));
    self.window = [[NSWindow alloc] initWithContentRect:rect styleMask:NSWindowStyleMaskTitled |
        NSWindowStyleMaskClosable | NSWindowStyleMaskResizable | NSWindowStyleMaskMiniaturizable
        backing:NSBackingStoreBuffered defer:NO];
    self.window.title = @"Tecillas mylifebook";
    self.window.releasedWhenClosed = NO;
    self.window.restorable = NO;
    self.window.contentMinSize = NSMakeSize(510,440);
    if (config) self.web = [[WKWebView alloc] initWithFrame:rect configuration:config];
    self.web.navigationDelegate = self;
    self.web.UIDelegate = self;
    self.web.allowsLinkPreview = NO;
    self.web.allowsBackForwardNavigationGestures = NO;
    if (self.web) self.window.contentView = self.web;
    [self.window center];
    [self.window makeKeyAndOrderFront:nil];
    [NSApp activateIgnoringOtherApps:YES];
    if (!self.web) { [self openLocalRenderer]; return; }
    [self.web loadRequest:[NSURLRequest requestWithURL:self.page]];
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW, 3 * NSEC_PER_SEC), dispatch_get_main_queue(), ^{
        if (!self.ready) [self openLocalRenderer];
    });
}

@end

#pragma clang diagnostic pop

int main(int argc, const char *argv[]) {
    @autoreleasepool {
        if (argc != 3 || argv[1][0] != '/' || argv[2][0] != '/') return 2;
        umask(077);
        signal(SIGPIPE, SIG_IGN);
        NSApplication *app = NSApplication.sharedApplication;
        [app setActivationPolicy:NSApplicationActivationPolicyRegular];
        Studio *studio = [Studio new];
        studio.python = [NSString stringWithUTF8String:argv[1]];
        studio.root = [NSString stringWithUTF8String:argv[2]];
        app.delegate = studio;
        [studio startStudio];
        [app run];
        (void)studio;
    }
    return 0;
}
