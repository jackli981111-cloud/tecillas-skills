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

static const NSUInteger STUDIO_MAX_INPUT = 32 * 1024 * 1024;
static NSDictionary *failure(NSString *message) { return @{@"error": message}; }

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
    if (!source) return failure(@"无法打开这张照片。");
    NSString *kind = (__bridge NSString *)CGImageSourceGetType(source);
    NSDictionary *info = CFBridgingRelease(CGImageSourceCopyPropertiesAtIndex(source,0,NULL));
    double pixels = [info[(__bridge NSString *)kCGImagePropertyPixelWidth] doubleValue] *
                    [info[(__bridge NSString *)kCGImagePropertyPixelHeight] doubleValue];
    if (![@[@"public.jpeg",@"public.png",@"public.heic",@"public.heif"] containsObject:kind ?: @""] ||
        !(pixels > 0 && pixels <= 120000000)) {
        CFRelease(source);
        return failure(@"请选用小于 1.2 亿像素的 JPG、PNG 或 HEIC 照片。");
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
    if (!img) return failure(@"无法读取照片。");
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
    if (!encoded || jpeg.length > STUDIO_MAX_INPUT) return failure(@"照片处理失败，请换一张重试。");
    return @{@"mime":@"image/jpeg", @"data":[jpeg base64EncodedStringWithOptions:0], @"date":day};
}

static NSDictionary *pickedData(NSURL *url, BOOL media) {
    NSData *raw = readSource(url);
    if (!raw) return failure(@"请选择本机非空文件，每个不超过 32 MiB。");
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
            return failure(@"请选择允许复制、未加密且不超过 300 页的文字版 PDF。");
        NSMutableString *text = [NSMutableString string];
        for (NSUInteger i = 0; i < document.pageCount; i++) {
            @autoreleasepool {
                NSString *page = [[document pageAtIndex:i].string
                    stringByTrimmingCharactersInSet:NSCharacterSet.whitespaceAndNewlineCharacterSet];
                if (page.length) {
                    if (text.length) [text appendString:@"\n\n"];
                    [text appendString:page];
                }
                if (text.length > 4194304) return failure(@"PDF 文字过多，请分成较小的文件。");
            }
        }
        if (!text.length) return failure(@"没有提取到文字。扫描件需要先在本机识别成文字。");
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
        if (!payload) return failure(@"无法读取这次操作，请刷新重试。");
    }
    if (![task launchAndReturnError:NULL]) return failure(@"无法启动本机程序，请重新安装。");
    if (reader) {
        [task waitUntilExit];
        return task.terminationStatus == 0 ? @{@"opened":@YES} : failure(@"请在 Mac 上双击 Read.command 阅读。");
    }
    NSFileHandle *writer = input.fileHandleForWriting;
    dispatch_async(dispatch_get_global_queue(QOS_CLASS_USER_INITIATED,0), ^{
        [writer writeData:payload error:NULL];
        [writer closeAndReturnError:NULL];
    });
    NSData *answer = [output.fileHandleForReading readDataToEndOfFile];
    [task waitUntilExit];
    id result = answer.length ? [NSJSONSerialization JSONObjectWithData:answer options:0 error:NULL] : nil;
    if (![result isKindOfClass:NSDictionary.class] || (task.terminationStatus && !result[@"error"]))
        return failure(@"书房没有收到完整的结果，请检查安装与本机档案权限。");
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
    panel.canCreateDirectories = YES;
    panel.nameFieldStringValue = @"我的故事.html";
    panel.directoryURL = [homeURL() URLByAppendingPathComponent:@"Downloads" isDirectory:YES];
    panel.message = @"另存到个人电脑的非同步目录，请用新的文件名。";
    [panel beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse response) {
        if (response != NSModalResponseOK) {
            [self respond:@{@"cancelled":@YES} token:token];
            return;
        }
        NSURL *destination = panel.URL;
        dispatch_async(self.tasks, ^{
            BOOL ok = writeNewHTML(destination, html);
            dispatch_async(dispatch_get_main_queue(), ^{
                [self respond:ok ? @{@"saved":@YES} : failure(@"无法写入，请选本机目录并使用未占用的 .html 文件名。")
                        token:token];
            });
        });
    }];
}

- (void)queue:(NSDictionary *)request file:(NSURL *)url token:(NSNumber *)token {
    dispatch_async(self.tasks, ^{
        @autoreleasepool {
            NSDictionary *result;
            BOOL media = [request[@"op"] isEqual:@"pickMedia"];
            @try {
                NSDictionary *action = url ? pickedData(url, media) : request;
                result = (media || action[@"error"]) ? action : [self run:action];
            } @catch (NSException *exception) {
                result = failure(@"读取失败，请检查文件格式或本机档案。");
            }
            dispatch_async(dispatch_get_main_queue(), ^{
                if ([request[@"op"] isEqual:@"export"] && [result[@"html"] isKindOfClass:NSString.class])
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
    panel.message = media ? @"选择一张照片或一段原声，文件不超过 32 MiB。" :
                            @"选择一份聊天导出、文字、Word 文档或文字版 PDF，文件不超过 32 MiB。";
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
        else [self respond:response == NSModalResponseOK ? failure(@"请选择支持的文件格式。") :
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
    if ([url.host isEqual:@"studio"] && mime && [url.path isEqual:[@"/" stringByAppendingString:name]] &&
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
    [alert addButtonWithTitle:@"确认"];
    [alert addButtonWithTitle:@"取消"];
    [alert beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse reply) {
        completion(reply == NSAlertFirstButtonReturn);
    }];
}
- (void)webView:(WKWebView *)webView runJavaScriptAlertPanelWithMessage:(NSString *)message
       initiatedByFrame:(WKFrameInfo *)frame completionHandler:(void (^)(void))completion {
    NSAlert *alert = [NSAlert new];
    alert.messageText = message;
    [alert addButtonWithTitle:@"好"];
    [alert beginSheetModalForWindow:self.window completionHandler:^(NSModalResponse reply) { completion(); }];
}


// WebKit's helper process cannot start in some managed macOS environments.
// In that case keep the same local page, CSP and data-only request protocol.
// The compatibility renderer gets one document and two allowlisted files.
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
    for (NSString *name in @[@"index.html", @"style.css", @"app.js"]) {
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
    [alert addButtonWithTitle:@"确认"];
    [alert addButtonWithTitle:@"取消"];
    return [alert runModal] == NSAlertFirstButtonReturn;
}
- (void)webView:(WebView *)sender runJavaScriptAlertPanelWithMessage:(NSString *)message
        initiatedByFrame:(WebFrame *)frame {
    NSAlert *alert = [NSAlert new];
    alert.messageText = message;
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

- (void)openWithConfiguration:(WKWebViewConfiguration *)config {
    NSMenu *menu = [NSMenu new];
    NSMenu *app = [NSMenu new];
    [app addItemWithTitle:@"退出书房" action:@selector(terminate:) keyEquivalent:@"q"];
    [menu addItemWithTitle:@"" action:NULL keyEquivalent:@""].submenu = app;
    NSMenu *edit = [[NSMenu alloc] initWithTitle:@"编辑"];
    [edit addItemWithTitle:@"撤销" action:@selector(undo:) keyEquivalent:@"z"];
    [edit addItemWithTitle:@"重做" action:@selector(redo:) keyEquivalent:@"Z"];
    [edit addItemWithTitle:@"剪切" action:@selector(cut:) keyEquivalent:@"x"];
    [edit addItemWithTitle:@"复制" action:@selector(copy:) keyEquivalent:@"c"];
    [edit addItemWithTitle:@"粘贴" action:@selector(paste:) keyEquivalent:@"v"];
    [edit addItemWithTitle:@"全选" action:@selector(selectAll:) keyEquivalent:@"a"];
    [menu addItemWithTitle:@"" action:NULL keyEquivalent:@""].submenu = edit;
    NSMenu *windowMenu = [[NSMenu alloc] initWithTitle:@"窗口"];
    [windowMenu addItemWithTitle:@"关闭" action:@selector(performClose:) keyEquivalent:@"w"];
    [windowMenu addItemWithTitle:@"最小化" action:@selector(performMiniaturize:) keyEquivalent:@"m"];
    [menu addItemWithTitle:@"" action:NULL keyEquivalent:@""].submenu = windowMenu;
    NSApp.mainMenu = menu;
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
