"""Offscreen macOS smoke test, with a disposable installation, synthetic data and no OS dialogs."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

# Load the same engine used when WebKit's subprocess cannot run in a restricted environment.
# Exercise the native JSON bridge, not a simulated JavaScript RPC backend.
HARNESS = r"""
#define main studio_main
#import "studio_mac.m"
#undef main

// Never access the owner's pasteboard. Capture only type and local-only option.
@interface FixtureBoard : NSObject
@property(nonatomic) NSPasteboardContentsOptions options;
@property(nonatomic,copy) NSString *value;
@end
@implementation FixtureBoard
- (NSInteger)prepareForNewContentsWithOptions:(NSPasteboardContentsOptions)options {
    self.options = options;
    return 1;
}
- (BOOL)setString:(NSString *)value forType:(NSPasteboardType)type {
    if (![type isEqual:NSPasteboardTypeString]) return NO;
    self.value = value;
    return YES;
}
@end

// Substitute a known local path for the two OS file dialogs only.
@interface FixtureStudio : Studio
@end
@implementation FixtureStudio
- (void)receive:(NSDictionary *)message {
    NSString *op = message[@"request"][@"op"];
    if ([op isEqual:@"pick"] || [op isEqual:@"pickMedia"]) {
        NSString *name = [op isEqual:@"pick"] ? @"sample.txt" : @"sample.png";
        [self queue:message[@"request"] file:[NSURL fileURLWithPath:name] token:message[@"token"]];
    } else [super receive:message];
}
- (void)exportFile:(NSString *)html token:(NSNumber *)token {
    BOOL ok = writeNewHTML([NSURL fileURLWithPath:@"book.html"],html);
    [self respond:@{@"saved":@(ok)} token:token];
}
- (void)saveProfile:(NSData *)data format:(NSString *)format token:(NSNumber *)token {
    BOOL ok;
    if ([format isEqual:@"copy"]) {
        FixtureBoard *board = [FixtureBoard new];
        ok = copyProfileText((NSPasteboard *)board,data) &&
             board.options == NSPasteboardContentsCurrentHostOnly && board.value.length;
    } else {
        NSString *name = [@"profile" stringByAppendingPathExtension:format];
        ok = writeProfileFile([NSURL fileURLWithPath:name],format,data);
    }
    [self respond:@{@"saved":@(ok)} token:token];
}
@end

static void spin(void) {
    [[NSRunLoop currentRunLoop] runMode:NSDefaultRunLoopMode beforeDate:[NSDate dateWithTimeIntervalSinceNow:0.025]];
}

int main(int argc, char **argv) {
    @autoreleasepool {
        [NSApplication sharedApplication];
        Studio *studio = [FixtureStudio new];
        studio.root = [NSString stringWithUTF8String:argv[1]];
        studio.python = [NSString stringWithUTF8String:argv[2]];
        studio.tasks = dispatch_queue_create("Studio-test", DISPATCH_QUEUE_SERIAL);
        studio.window = [[NSWindow alloc] initWithContentRect:NSMakeRect(0,0,1150,830)
                styleMask:NSWindowStyleMaskTitled backing:NSBackingStoreBuffered defer:NO];
        [studio openLocalRenderer];
        [studio.local setShouldUpdateWhileOffscreen:YES];
        NSDate *timeout = [NSDate dateWithTimeIntervalSinceNow:35];
        BOOL started = NO;
        while (timeout.timeIntervalSinceNow > 0) {
            spin();
            if (!started && [[studio.local stringByEvaluatingJavaScriptFromString:
                @"String(!!document.querySelector('#view textarea'))"] isEqual:@"true"]) {
                NSString *script = [NSString stringWithContentsOfFile:@"test.js"
                                    encoding:NSUTF8StringEncoding error:NULL];
                [studio.local stringByEvaluatingJavaScriptFromString:script];
                started = YES;
            }
            if (!started) continue;
            NSString *result = [studio.local stringByEvaluatingJavaScriptFromString:@"window.result || ''"];
            if ([result isEqual:@"passed"]) break;
            if (result.length) { fprintf(stderr, "Native UI failed: %s", result.UTF8String); return 10; }
        }
        if (timeout.timeIntervalSinceNow <= 0) return 11;
        NSURL *place = [NSURL fileURLWithPath:@"sample.html"];
        if (!writeNewHTML(place, @"mine") || writeNewHTML(place, @"replace")) return 12;
        if (readSource([NSURL fileURLWithPath:@"link.txt"])) return 13;
        if (readSource([NSURL fileURLWithPath:@"large.txt"])) return 14;
        NSDictionary *text=pickedData([NSURL fileURLWithPath:@"sample.txt"],NO);
        NSDictionary *voice=pickedData([NSURL fileURLWithPath:@"sample.wav"],YES);
        if (![text[@"op"] isEqual:@"preview"] || ![voice[@"mime"] isEqual:@"audio/wav"]) return 15;
        if (![voice[@"data"] isEqual:@"UklGRg=="]) return 16;
        NSDictionary *image=pickedData([NSURL fileURLWithPath:@"sample.png"],YES);
        if (![image[@"mime"] isEqual:@"image/jpeg"]) return 17;
        for (NSString *ext in @[@"png",@"docx"]) {
            NSData *raw = readSource([NSURL fileURLWithPath:[@"sample" stringByAppendingPathExtension:ext]]);
            NSDictionary *out = @{@"format":ext,@"data":[raw base64EncodedStringWithOptions:0]};
            NSData *payload = profilePayload(ext,out);
            if (![payload isEqual:raw] || profilePayload(@"copy",out)) return 18;
            NSURL *url = [NSURL fileURLWithPath:[@"safe-copy" stringByAppendingPathExtension:ext]];
            if (!writeProfileFile(url,ext,payload) || writeProfileFile(url,ext,payload)) return 19;
            if (writeProfileFile(url,@"html",payload)) return 20;
        }
        for (NSString *ext in @[@"png",@"docx",@"exe"]) {
            if (profilePayload(ext,@{@"format":ext,@"data":@"UklGRg=="})) return 21;
        }
        NSData *textData=profilePayload(@"copy",@{@"format":@"copy",@"data":@"你好\nHello"});
        FixtureBoard *board = [FixtureBoard new];
        if (!copyProfileText((NSPasteboard *)board,textData) ||
            board.options != NSPasteboardContentsCurrentHostOnly || ![board.value isEqual:@"你好\nHello"]) return 22;
        if (profilePayload(@"copy",@{@"format":@"copy",@"data":@[]}) ||
            profilePayload(@"copy",@{@"format":@"copy",@"data":@"bad",@"error":@"failed"})) return 23;
        NSData *body=profilePayload(@"html",@{@"format":@"html",@"data":@"<html>示例</html>"});
        if (!writeProfileFile([NSURL fileURLWithPath:@"test.html"],@"html",body)) return 24;
        for (NSString *blocked in @[@"CloudStorage",@"OneDrive - Test",@"Mobile Documents",@"link-dir"]) {
            NSURL *url = [NSURL fileURLWithPath:[blocked stringByAppendingPathComponent:@"secret.html"]];
            if (writeProfileFile(url,@"html",body)) return 25;
        }
        if (writeProfileFile([homeURL() URLByAppendingPathComponent:@"Documents/test.html"],@"html",body)) return 26;
        return 0;
    }
}
"""

TEST = r"""
(()=>{
 const by=id=>document.getElementById(id);
 const nav=id=>document.querySelector('[data-route="'+id+'"]').click();
 const click=(s,p)=>{let b=Array.from(p.querySelectorAll('button')).find(t=>t.textContent===s);
   if(!b)throw Error('missing '+s);b.click()};
 const check=(b,s)=>{if(!b)throw Error(s)};
 const until=async(fn)=>{for(let i=0;i<350;i++){
   if(fn())return;await new Promise(r=>setTimeout(r,20))
 } throw Error('timeout '+by('title').textContent+' '+by('toast').textContent)};
 const dialog=by('dialog'),view=by('view');
 (async()=>{
   check(document.documentElement.lang==='en'&&by('new').textContent.includes('Write a memory'),'English default');
   check(by('language').options.length===21&&by('language').value==='auto','language selector');
   async function language(code,expected){
     by('language').value=code;by('language').dispatchEvent(new Event('change'));
     await until(()=>document.documentElement.lang===expected&&by('language').value===code&&!by('language').disabled)
   }
   await language('ar','ar');check(document.documentElement.dir==='rtl','right to left');
   await language('auto','en');check(document.documentElement.dir==='ltr','return to host');
   await language('zh-CN','zh-CN');
   await until(()=>document.documentElement.lang==='zh-CN'&&by('new').textContent.includes('写一段回忆')&&!by('language').disabled);
   check(document.querySelectorAll('nav button').length===14,'nav');
   for (const id of ['profile','skills','social','resume'])
     check(document.querySelector('[data-route="'+id+'"]'),'missing '+id);
   by('new').click();check(dialog.open,'dialog');
   const message='我小时候曾在溪边划木船。';
   dialog.querySelector('textarea').value=message;
   dialog.querySelector('textarea').dispatchEvent(new Event('input'));
   dialog.querySelector('input').value='2007';
   click('添加或替换照片 / 录音',dialog);
   await until(()=>!!dialog.querySelector('img'));
   click('确认保存',dialog);await until(()=>!dialog.open);
   const paper=()=>view.querySelector('.journal');
   check(paper().querySelector('.trip-lines').textContent===message,'journal text');
   check(paper().querySelector('.trip-calendar').textContent==='2007','partial date');
   check(!paper().querySelector('img'),'no automatic photo display');
   click('查看本页照片',view);await until(()=>!!paper().querySelector('img'));
   click('收起照片',view);check(!paper().querySelector('img'),'photo dismissed');
   by('new').click();
   dialog.querySelector('textarea').value='小路上的风\n我在周末骑车去公园。';
   dialog.querySelector('input').value='2026-10-18';
   click('确认保存',dialog);await until(()=>!dialog.open);
   check(paper().querySelector('h2').textContent==='小路上的风','short title');
   check(paper().querySelector('.trip-calendar').textContent.includes('星期日'),'local date');
   click('← 上一页',view);check(paper().textContent.includes('木船'),'turn back');
   click('下一页 →',view);check(paper().textContent.includes('骑车'),'turn forward');
   click('查看全文',paper());click('删除这段',dialog);click('确认操作',dialog);
   await until(()=>!dialog.open);nav('home');
   check(!paper().textContent.includes('骑车'),'deleted memory removed');
   check([...view.querySelectorAll('.trip-turn button')].every(b=>b.disabled),'page bounds');
   for(let n of document.querySelectorAll('nav button')){
     n.click();
     check(n.textContent.includes(by('title').textContent),'nav '+n.textContent);
     check(view.childElementCount>0,'view '+n.textContent)
   }
   nav('all');check(view.textContent.includes('木船'),'save');
   click('查看 / 编辑',view);check(dialog.open,'edit');
   dialog.querySelector('textarea').value='我小时候曾在溪边划小船。';
   click('保存修改',dialog);await until(()=>!dialog.open);
   check(view.textContent.includes('小船'),'draft');
   nav('timeline');check(view.textContent.includes('2007'),'date');
   nav('import');click('选择本机文件',view);await until(()=>dialog.open);
   check(dialog.textContent.includes('北京'),'pick');
   dialog.querySelectorAll('input[type=checkbox]').forEach(i=>{if(!i.checked)i.click()});
   click('先读第一页',dialog);await until(()=>dialog.textContent.includes('试读，尚未入档'));
   click('确认导入',dialog);await until(()=>!dialog.open);
   nav('changes');click('放在一起看',view);
   click('还说不准',dialog);click('确认这就是我的想法',dialog);
   await until(()=>!dialog.open);check(view.textContent.includes('我写过的对照'),'comparison');
   nav('export');
   const story=Array.from(view.querySelectorAll('label.checkbox')).find(e=>e.textContent.includes('小船'));
   story.querySelector('input').click();click('检查并预览',view);await until(()=>dialog.open);
   dialog.querySelector('input[type=checkbox]').click();click('另存为离线小书',dialog);
   await until(()=>!dialog.open);
   nav('import');click('撤销这批',view);click('确认操作',view);
   await until(()=>!view.textContent.includes('撤销这批'));
   nav('all');check(!view.textContent.includes('北京')&&!view.textContent.includes('还说不准'),'undo');
   click('查看 / 编辑',view);check(dialog.textContent.includes('木船'),'original');
   click('删除这段',dialog);click('确认操作',dialog);await until(()=>!dialog.open);
   check(!view.textContent.includes('小船'),'delete');
   const set=(k,s)=>dialog.querySelector('[name="'+k+'"]').value=s;
   const save=async name=>{click(name,dialog);await until(()=>!dialog.open)};
   nav('profile');await until(()=>view.textContent.includes('编辑交友资料'));
   click('编辑交友资料',view);set('nickname','小鹿');set('bio','周末拍鸟');set('contact','private-account');
   click('添加照片',dialog);await until(()=>!!dialog.querySelector('img.pc-avatar'));
   await save('保存资料');
   click('编辑求职资料',view);set('name','林沐');set('role','开发工程师');
   set('summary','开发排班工具');set('email','hidden@example.org');await save('保存资料');
   click('添加工作经历',view);set('title','研发');set('org','虚构工作室');set('period','2022');
   set('detail','负责排班系统');await save('保存工作经历');
   nav('skills');await until(()=>view.textContent.includes('手动添加技能'));
   click('手动添加技能',view);set('name','Python');set('proof','非公开成果');await save('保存技能');
   nav('social');await until(()=>view.textContent.includes('预览交友卡片'));
   check(view.querySelector('option[value=journal]').selected,'postcard default');
   check(!!view.querySelector('option[value=lake]'),'existing lake style');
   const pick=s=>Array.from(view.querySelectorAll('label.pc-field')).find(t=>t.textContent.includes(s)).querySelector('input').click();
   for(const key of ['photo','contact'])check(!view.querySelector('input[name="'+key+'"]').checked,'default '+key);
   pick('Python');click('预览交友卡片',view);await until(()=>!!view.querySelector('.pc-poster'));
   const confirm=()=>view.querySelector('.pc-proof input[type=checkbox]').click();
   const proof=()=>view.querySelector('.pc-proof').textContent;
   check(proof().includes('小鹿')&&proof().includes('Python')&&!/private-account|林沐|非公开成果/.test(proof()),'social');
   check(view.querySelector('.pc-proof button').disabled,'review first');
   confirm();pick('照片');check(!view.querySelector('.pc-poster'),'invalidate');
   click('预览交友卡片',view);await until(()=>!!view.querySelector('.pc-poster'));confirm();
   const doExport=async name=>{
     const b=Array.from(view.querySelectorAll('.pc-proof button')).find(t=>t.textContent===name);
     by('toast').textContent='';b.click();await until(()=>!b.disabled);
     check(/已另存|已复制/.test(by('toast').textContent),name+' '+by('toast').textContent)
   };
   await doExport('保存为 PNG');await doExport('复制文字');
   nav('resume');await until(()=>view.textContent.includes('预览简历'));
   pick('Python');pick('虚构工作室');
   click('预览简历',view);await until(()=>!!view.querySelector('.pc-paper'));
   check(proof().includes('负责排班系统')&&!/非公开成果|hidden@|小鹿/.test(proof()),'resume');
   confirm();await doExport('保存 PDF');await doExport('保存 Word');
   await doExport('保存网页');await doExport('复制文字');
   window.result='passed';
 })().catch(e=>{window.result=String(e)});
})()
"""


@unittest.skipUnless(sys.platform == "darwin", "macOS only")
class NativeStudioTest(unittest.TestCase):
    def test_local_renderer(self):
        import base64
        import zipfile
        with tempfile.TemporaryDirectory() as tmp:
            wd = Path(tmp).resolve()
            home = wd / "临时 user"
            home.mkdir(mode=0o700)
            env = {**os.environ, "HOME":str(home), "USERPROFILE":str(home),
                   "CODEX_HOME":str(home/".codex"), "CLAUDE_CONFIG_DIR":str(home/".claude"),
                   "XDG_CONFIG_HOME":str(home/".config")}
            def run(*args):
                proc = subprocess.run(args, cwd=wd, env=env, capture_output=True, timeout=40)
                self.assertEqual(proc.returncode, 0, proc.stderr.decode(errors="replace")[-800:])
            run(sys.executable, "-B", ROOT/"install.py", "--client", "codex")
            runtime = home/".tecillas/runtime/persona-core"
            (wd/"Test.m").write_text(HARNESS)
            (wd/"test.js").write_text(TEST)
            (wd/"sample.txt").write_text("我小时候去过北京。")
            (wd/"link.txt").symlink_to("sample.txt")
            (wd/"sample.wav").write_bytes(b"RIFF")
            for folder in ("CloudStorage", "OneDrive - Test", "Mobile Documents", "target"):
                (wd/folder).mkdir()
            (wd/"link-dir").symlink_to("target")
            (home/"Documents").mkdir()
            with zipfile.ZipFile(wd/"sample.docx","w") as archive:
                archive.writestr("[Content_Types].xml", "<Types/>")
                archive.writestr("word/document.xml", "<document/>")
            with (wd/"large.txt").open("wb") as file:
                file.truncate((32 << 20)+1)
            (wd/"sample.png").write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M/wHwAF/gL+Xg+YcwAAAABJRU5ErkJggg=="))
            run("/usr/bin/clang", "-fobjc-arc", "-Wno-deprecated-declarations", "-mmacosx-version-min=12.0",
                "-framework","Cocoa","-framework","WebKit","-framework","PDFKit","-framework","ImageIO",
                "-framework","UniformTypeIdentifiers","-I",runtime/"scripts","Test.m","-o","Test")
            run(wd/"Test",runtime,sys.executable)
            self.assertEqual((wd/"test.html").read_text(), "<html>示例</html>")
            self.assertFalse((wd/"target/secret.html").exists())
            for ext in ("png","docx"):
                dest = wd/f"safe-copy.{ext}"
                self.assertEqual(dest.read_bytes(),(wd/f"sample.{ext}").read_bytes())
                self.assertEqual(dest.stat().st_mode & 0o777,0o600)
            self.assertEqual((wd/"sample.html").read_text(),"mine")
            self.assertTrue((wd/"profile.pdf").read_bytes().startswith(b"%PDF"))
            self.assertTrue((wd/"profile.png").read_bytes().startswith(b"\x89PNG"))
            with zipfile.ZipFile(wd/"profile.docx") as z:
                for doc in (z.read("word/document.xml").decode(), (wd/"profile.html").read_text()):
                    for term in ["林沐", "Python", "负责排班系统"]:
                        self.assertIn(term, doc)
                    for term in ["小鹿", "hidden@", "非公开成果", "private-account"]:
                        self.assertNotIn(term, doc)
            book = (wd/"book.html").read_text()
            self.assertIn("小船", book)
            for excluded in ["木船", "北京", "还说不准", "data:image/jpeg;base64"]:
                self.assertNotIn(excluded, book)
            archive = home/".tecillas/persona-core"
            for name in ["PERSONA.md", "mylifebook.html"]:
                self.assertNotIn("船", (archive/name).read_text())
