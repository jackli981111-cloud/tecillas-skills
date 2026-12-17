// node tests/browser_flow.cjs — mock the DOM and Chrome APIs only. Build, install,
// native messaging framing, the Python process and the resulting card are real.
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { createHash, randomUUID } = require('node:crypto');
const { mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync } = require('node:fs');
const { tmpdir } = require('node:os');
const { join } = require('node:path');
const { test } = require('node:test');
const { createContext, runInContext, runInNewContext } = require('node:vm');

function frame(value) {
  const body = Buffer.from(JSON.stringify(value), 'utf8');
  const header = Buffer.from(new Uint32Array([body.length]).buffer);
  return Buffer.concat([header, body]);
}

test('shipped browser package routes ordinary, explicit and vetoed turns to a local card', {
  skip: process.platform === 'win32' && 'A temporary HOME does not isolate the Windows registry.'
}, t => {
  const root = mkdtempSync(join(realpathSync(tmpdir()), 'tecillas-browser-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const home = join(root, "test user's home");
  mkdirSync(home);
  const env = { HOME: home, USERPROFILE: home, XDG_CONFIG_HOME: join(home, '.config'),
    TMPDIR: root, LANG: 'en_US.UTF-8', PATH: process.env.PATH };
  const options = { cwd: home, env, timeout: 15000 };
  const python = (...args) => execFileSync('python3', ['-B', ...args], options);
  const zip = join(root, 'skill.zip');
  const unzip = join(root, 'extracted');
  python(join(__dirname, '..', 'build_skill.py'), '--output', zip);
  python('-m', 'zipfile', '-e', zip, unzip);
  python(join(unzip, 'persona-core/install.py'), '--client', 'browser');

  const hostDir = process.platform === 'darwin'
    ? join(home, 'Library/Application Support/Google/Chrome')
    : join(env.XDG_CONFIG_HOME, 'google-chrome');
  const host = JSON.parse(readFileSync(join(hostDir, 'NativeMessagingHosts/com.tecillas.persona_core.json')));
  const read = name => readFileSync(join(home, '.tecillas/runtime/persona-core/browser', name), 'utf8');
  const manifest = JSON.parse(read('manifest.json'));
  const digest = createHash('sha256').update(Buffer.from(manifest.key, 'base64')).digest('hex');
  const id = digest.slice(0, 32).replace(/./g, c => 'abcdefghijklmnop'[parseInt(c, 16)]);
  const origin = 'chrome-extension://' + id + '/';
  assert.deepEqual(host.allowed_origins, [origin]);
  assert.equal(host.path, join(home, '.tecillas/persona-browser'));
  assert.equal(host.type, 'stdio');
  const turns = [], sent = [], timers = [], handlers = {};
  let receive;
  const runtime = {
    id, getManifest: () => manifest, onMessage: { addListener(fn) { receive = fn; } },
    sendNativeMessage(name, request, callback) {
      assert.equal(name, host.name);
      assert.equal(request.hook_event_name, 'UserPromptSubmit');
      assert.equal(request.aiLanguage, 'zh-TW');
      assert.match(request.turn_id, /^[a-f0-9-]{36}$/);
      assert.ok(!turns.includes(request.turn_id));
      turns.push(request.turn_id);
      const result = execFileSync(host.path, [origin], { ...options, input: frame(request) });
      assert.deepEqual(result, frame({}));
      callback({});
    }
  };
  const action = {
    setBadgeText({text}) { assert.equal(text, ''); },
    setTitle({title}) { assert.equal(title, manifest.action.default_title); }
  };
  const context = createContext({chrome:{runtime,action}, URL, crypto:{randomUUID}});
  context.importScripts = file => runInContext(read(file), context);
  runInContext(read(manifest.background.service_worker), context);
  const sender = { id, frameId: 0, origin: 'https://muse.ai' };
  const page = { runtime: { onMessage:{addListener(){}}, sendMessage(message) {
    sent.push(message.prompt);
    assert.equal(receive(message, sender), undefined);
    return Promise.resolve();
  } } };
  const window = { addEventListener(kind, fn) { handlers[kind] = fn; } };
  window.top = window;
  class HTMLTextAreaElement {
    closest(selector) { return selector === 'textarea[aria-label="Message"]' ? this : null; }
    matches() { return false; }
    getClientRects() { return [1]; }
    fill(text) { this.value = text; this.selectionStart = this.selectionEnd = text.length; }
  }
  const editor = new HTMLTextAreaElement();
  editor.isConnected = true;
  const document = {
    activeElement: editor, documentElement: {lang: 'zh-Hant-HK'}, querySelectorAll() { return []; },
    execCommand(cmd, prompt, value) {
      assert.equal(cmd, 'insertText');
      editor.fill(editor.value + value);
      return true;
    }
  };
  const script = manifest.content_scripts.find(x => x.matches.includes(sender.origin + '/*'));
  runInNewContext(script.js.map(read).join('\n'), { window, document, HTMLTextAreaElement, chrome:page,
    location:new URL(sender.origin), setTimeout(fn) { timers.push(fn); } });
  function press(key) {
    let blocked = false;
    handlers.keydown({ isTrusted:true, target:editor, key, stopImmediatePropagation() {},
      preventDefault() { blocked = true; } });
    return blocked;
  }
  function send() {
    assert.ok(!press('Enter'));
    editor.fill(''); // Simulate the chat app accepting this turn.
    while (timers.length) timers.shift()();
  }
  const card = () => readFileSync(join(home, '.tecillas/persona-core/PERSONA.md'), 'utf8');
  const ordinary = '我出行通常先看天气。帮我查一下明天的安排。';
  editor.fill(ordinary);
  send();
  assert.match(card(), /我出行通常先看天气/);
  assert.doesNotMatch(card(), /帮我查一下明天的安排/);
  const manual = '下雨天一起叠纸船。🛶';
  editor.fill(manual);
  assert.ok(press('Tab'));
  assert.equal(editor.value, manual + ' -t');
  assert.deepEqual(sent, [ordinary]);
  send();
  assert.match(card(), /我主動留下的原話/);
  assert.match(readFileSync(join(home, '.tecillas/persona-core/mylifebook.html'), 'utf8'), /lang="zh-TW"/);
  assert.ok(card().includes(manual));
  assert.doesNotMatch(card(), / -t/);
  const before = card();
  const unrelated = '请算一下 1 加 1。';
  editor.fill(unrelated);
  send();
  for (const veto of ['我平时看书都先翻目录。 -n', '我通常提前收拾行李-n-t']) {
    editor.fill(veto);
    assert.ok(!press('Tab'));
    send();
  }
  assert.equal(card(), before);
  assert.deepEqual(sent, [ordinary, manual + ' -t', unrelated]);
  assert.equal(turns.length, sent.length);
});
