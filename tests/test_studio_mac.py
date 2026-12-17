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
        NSDate *timeout = [NSDate dateWithTimeIntervalSinceNow:15];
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
 const until=async(fn)=>{for(let i=0;i<160;i++){
   if(fn())return;await new Promise(r=>setTimeout(r,20))
 } throw Error('timeout')};
 const dialog=by('dialog'),view=by('view');
 (async()=>{
   check(document.querySelectorAll('nav button').length===10,'nav');
   by('new').click();check(dialog.open,'dialog');
   const message='我小时候曾在溪边划木船。';
   dialog.querySelector('textarea').value=message;
   dialog.querySelector('textarea').dispatchEvent(new Event('input'));
   dialog.querySelector('input').value='2007';
   click('添加或替换照片 / 录音',dialog);
   await until(()=>!!dialog.querySelector('img'));
   click('确认保存',dialog);await until(()=>!dialog.open);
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
   window.result='passed';
 })().catch(e=>{window.result=String(e)});
})()
"""


@unittest.skipUnless(sys.platform == "darwin", "macOS only")
class NativeStudioTest(unittest.TestCase):
    def test_local_renderer(self):
        import base64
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
            with (wd/"large.txt").open("wb") as file:
                file.truncate((32 << 20)+1)
            (wd/"sample.png").write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M/wHwAF/gL+Xg+YcwAAAABJRU5ErkJggg=="))
            run("/usr/bin/clang", "-fobjc-arc", "-Wno-deprecated-declarations", "-mmacosx-version-min=12.0",
                "-framework","Cocoa","-framework","WebKit","-framework","PDFKit","-framework","ImageIO",
                "-framework","UniformTypeIdentifiers","-I",runtime/"scripts","Test.m","-o","Test")
            run(wd/"Test",runtime,sys.executable)
            self.assertEqual((wd/"sample.html").read_text(),"mine")
            book = (wd/"book.html").read_text()
            self.assertIn("小船", book)
            for excluded in ["木船", "北京", "还说不准", "data:image/jpeg;base64"]:
                self.assertNotIn(excluded, book)
            archive = home/".tecillas/persona-core"
            for name in ["PERSONA.md", "mylifebook.html"]:
                self.assertNotIn("船", (archive/name).read_text())
