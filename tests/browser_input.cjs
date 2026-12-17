// Run with node tests/browser_input.cjs. Synthetic events only, no browser profile.
const assert = require('node:assert/strict');
const { randomUUID } = require('node:crypto');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const { runInNewContext } = require('node:vm');
const source = name => readFileSync(join(__dirname, '../persona-core/browser', name), 'utf8');
const manifest = JSON.parse(source('manifest.json'));

test('worker accepts only own top-frame submits and only reports connectivity', () => {
  const sender = { id: 'test', origin: 'https://chatgpt.com', frameId: 0 };
  const request = { type: 'submit', prompt: '原话 -t', url: 'ignore', turn_id: 'ignore' };
  const calls = [];
  let receive, badge, title;
  const runtime = {
    id: sender.id, getManifest: () => manifest,
    onMessage: { addListener(listener) { receive = listener; } },
    sendNativeMessage(host, payload, done) {
      assert.equal(host, 'com.tecillas.persona_core');
      calls.push({ ...payload });
      done({});
    }
  };
  const action = {
    setBadgeText(opts) { badge = opts.text; },
    setTitle(opts) { title = opts.title; }
  };
  runInNewContext(source('background.js'), { chrome: { runtime, action }, URL, crypto: {randomUUID} });
  for (const bad of [{id: 'other'}, {frameId: 2}, {origin: 'https://chatgpt.com.other'}]) {
    receive(request, { ...sender, ...bad });
  }
  for (const bad of [{type: 'read'}, {prompt: []}, {prompt: '  '}]) receive({ ...request, ...bad }, sender);
  assert.equal(calls.length, 0);
  runtime.lastError = { message: 'unavailable' };
  assert.equal(receive(request, sender), undefined);
  assert.equal(badge, '!');
  assert.match(title, /无法连接本机程序/);
  delete runtime.lastError;
  for (const pattern of manifest.content_scripts[0].matches) {
    assert.equal(receive(request, { ...sender, origin: new URL(pattern).origin }), undefined);
  }
  assert.equal(calls.length, manifest.content_scripts[0].matches.length + 1);
  assert.equal(new Set(calls.map(c => c.turn_id)).size, calls.length);
  for (const event of calls) {
    assert.match(event.turn_id, /^[a-f\d-]{36}$/);
    assert.deepEqual(event, { hook_event_name: 'UserPromptSubmit', prompt: request.prompt, turn_id: event.turn_id });
  }
  assert.equal(badge, '');
  assert.equal(title, manifest.action.default_title);
});

function fixture(hostname = 'chatgpt.com', match = '#prompt-textarea', send = 'send-button') {
  const handlers = {}, messages = [], timers = [];
  const window = { addEventListener(kind, fn) { handlers[kind] = fn; } };
  window.top = window;
  class HTMLTextAreaElement {
    blur() { this.blurred = true; }
    closest(selector) { return selector.includes(match) ? this : null; }
    getClientRects() { return [1]; }
    matches() { return !!this.suggesting; }
  }
  const editor = new HTMLTextAreaElement();
  editor.isConnected = true;
  function set(text, pos = text.length) {
    editor.value = text;
    editor.selectionStart = editor.selectionEnd = pos;
  }
  const document = {
    activeElement: editor,
    execCommand(command, prompt, marker) {
      assert.equal(command, 'insertText');
      set(editor.value + marker);
      return true;
    },
    querySelectorAll(selector) { return selector.includes(match) ? [editor] : []; }
  };
  const runtime = { async sendMessage(msg) { messages.push({ ...msg }); } };
  runInNewContext(source('composer.js'), {
    window, document, HTMLTextAreaElement, chrome: { runtime },
    location: { hostname }, setTimeout(fn) { timers.push(fn); }
  });
  function press(key, overrides = {}) {
    let blocked = false;
    handlers.keydown({ key, isTrusted: true, target: editor, ...overrides,
      preventDefault() { blocked = true; }, stopImmediatePropagation() {} });
    return blocked;
  }
  function click() {
    const button = { closest: selector => selector.includes(send) ? button : null };
    handlers.click({ button: 0, isTrusted: true, target: button });
  }
  function flush() { while (timers.length) timers.shift()(); }
  return { handlers, editor, set, press, messages, click, flush };
}

test('only a bare -r plus Tab can ask the worker to open an empty private window', () => {
  const page = fixture();
  page.set('纸船 -r');
  assert.ok(!page.press('Tab'));
  page.set('-r');
  assert.ok(!page.press('Tab', {isComposing: true}));
  assert.ok(!page.press('Tab', {isTrusted: false}));
  assert.ok(page.press('Tab'));
  assert.equal(page.editor.value, '-r');
  assert.ok(page.editor.blurred);
  assert.deepEqual(page.messages, [{type:'openRecall'}]);
  let listener, openings = 0;
  const sender = {id:'local', frameId:0, origin:'https://chatgpt.com'};
  const runtime = {
    id:'local', getManifest:() => manifest, onMessage:{addListener(fn) { listener = fn; }},
    sendNativeMessage() { assert.fail("A page must never issue a reader command"); }
  };
  const action = {async openPopup() { openings++; }};
  runInNewContext(source('background.js'), {chrome:{runtime,action}, URL});
  for (const message of [{type:'openRecall', query:'纸船'}, {action:'source', id:1, offset:0},
                          {type:'recall', query:'纸船'}, {action:'recall', query:'出行'}]) {
    assert.equal(listener(message,sender), undefined);
  }
  listener(page.messages[0], {...sender,frameId:1});
  assert.equal(openings,0);
  assert.equal(listener(page.messages[0],sender), undefined);
  assert.equal(openings,1);
});

test('each allowed origin has a matching composer and send control', () => {
  const pairs = {
    'chatgpt.com': ['#prompt-textarea', 'button[data-testid="send-button"]'],
    'claude.ai': ['[data-testid="chat-input"]', 'button[aria-label^="Send" i]'],
    'gemini.google.com': ['rich-textarea .ql-editor[contenteditable="true"]', 'button.send-button'],
    'chat.deepseek.com': ['textarea#chat-input', 'button[aria-label^="发送"]'],
    'grok.com': ['.ProseMirror[contenteditable="true"]', 'button[aria-label^="Send" i]'],
    'muse.ai': ['textarea[aria-label="Message"]', 'button[aria-label="Send"]'],
    'www.doubao.com': ['textarea[data-testid="chat_input_input"]', '[data-testid="chat_input_send_button"]'],
    'www.perplexity.ai': ['div.composer-editable[contenteditable="true"]', 'button[aria-label*="submit" i]'],
    'www.kimi.com': ['#chat-box .chat-input-editor', '.send-button-container'],
    'www.kimi.ai': ['.chat-input-editor[contenteditable="true"]', '.send-button-container'],
    'chat.qwen.ai': ['textarea.message-input-textarea', '.message-input-right-button-send'],
    'chat.z.ai': ['textarea#chat-input', '#send-message-button'],
    'chat.mistral.ai': ['div.rich-text-editor[contenteditable="true"]', 'button[type="submit"]'],
    'duck.ai': ['textarea[name="user-prompt"]', 'button[aria-label="Send"]']
  };
  assert.deepEqual(Object.keys(pairs).sort(), manifest.content_scripts[0].matches.map(u => new URL(u).hostname).sort());
  for (const [host, match] of Object.entries(pairs)) {
    const page = fixture(host, ...match);
    page.set('记录');
    assert.ok(page.press('Tab'), host);
    page.click();
    page.set('');
    page.flush();
    assert.deepEqual(page.messages, [{type:'submit', prompt:'记录 -t'}], host);
  }
});

test('Muse matches its chat composer and exact Send control only', () => {
  assert.ok(manifest.content_scripts[0].matches.includes('https://muse.ai/*'));
  const muse = fixture('muse.ai', 'textarea[aria-label="Message"]', 'button[aria-label="Send"]');
  muse.set('日记里的一句话');
  assert.ok(muse.press('Tab'));
  muse.click();
  muse.set('');
  muse.flush();
  assert.deepEqual(muse.messages, [{type:'submit', prompt:'日记里的一句话 -t'}]);
  const login = fixture('muse.ai', 'input[type="password"]', 'button[aria-label="Send"]');
  login.set('登录框');
  assert.ok(!login.press('Tab'));
  login.press('Enter');
  login.click();
  login.set('');
  login.flush();
  assert.deepEqual(login.messages, []);
  const wrongButton = fixture('muse.ai', 'textarea[aria-label="Message"]', 'button[type="submit"]');
  wrongButton.set('草稿');
  wrongButton.click();
  wrongButton.set('');
  wrongButton.flush();
  assert.deepEqual(wrongButton.messages, []);
});

test('Tab makes one edit, never sends and leaves marked input or navigation alone', () => {
  const { editor, set, press, messages } = fixture();
  for (const plain of ['我喜欢夏天', 'model-t', '--t', 'x ', '语句\n第二段']) {
    set(plain);
    assert.ok(press('Tab'));
    assert.equal(editor.value, plain.trimEnd() + ' -t');
    assert.ok(!press('Tab'));
  }
  for (const text of ['', '  ', '/help', '@tool', '原话-t', '🙂-t', '2-t', '句子-t-t', '英文 -t  ']) {
    set(text);
    assert.ok(!press('Tab'));
  }
  set('两个字', 1);
  assert.ok(!press('Tab'));
  set('光标在末尾');
  for (const flags of [{keyCode:229}, {isComposing:true}, {shiftKey:true}, {repeat:true}, {altKey:true},
    {ctrlKey:true}, {metaKey:true}, {defaultPrevented:true}, {isTrusted:false}, {target:{}}]) {
    assert.ok(!press('Tab', flags));
  }
  editor.suggesting = true;
  assert.ok(!press('Tab'));
  assert.deepEqual(messages, []);
});

test('veto wins over any trailing flags, including joined forms', () => {
  const { set, press, click, flush, messages } = fixture();
  for (const veto of ['-n', 'English-n', '🙂-n', 'x -n -t', 'x-n-t', 'x-t-n', '句子 -n\n -t ',
      '私密-n-t-t', '一段话 -n\u200b', '一段话 -n\u2060 -t', '一段话 -n\u200f\n\ufeff']) {
    set(veto);
    assert.ok(!press('Tab'));
    press('Enter');
    click();
    set('');
    flush();
  }
  assert.deepEqual(messages, []);
});

test('only confirmed clears count, with one message per gesture pair', () => {
  const { set, editor, handlers, press, click, flush, messages } = fixture();
  set('草稿');
  press('Enter');
  flush();
  press('Enter');
  handlers.beforeinput({ isTrusted: true, target: editor, inputType: 'deleteContentBackward' });
  set('');
  flush();
  assert.deepEqual(messages, []);
  set('随便聊聊');
  assert.ok(!press('Enter'));
  click();
  set('');
  flush();
  set('请记住 -t');
  click();
  set('');
  flush();
  assert.deepEqual(messages, [
    {type:'submit', prompt:'随便聊聊'},
    {type:'submit', prompt:'请记住 -t'}
  ]);
});
