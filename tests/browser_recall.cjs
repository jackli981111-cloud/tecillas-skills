// Offline popup contract. Run with node --test tests/browser_recall.cjs.
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const { test } = require('node:test');
const { runInNewContext } = require('node:vm');
const read = name => readFileSync(join(__dirname, '../persona-core/browser', name), 'utf8');
const manifest = JSON.parse(read('manifest.json'));
const html = read(manifest.action.default_popup);
const script = read('recall.js');
const record = { id:12, kind:'note', source:'manual', offset:0, total:55, snippet:'出行 <img src=x>' };

class Element {
  constructor(tag) { this.tag = tag; this.handlers = {}; this.children = []; }
  set textContent(text) { this.children = [text]; }
  get textContent() { return this.children.map(e => typeof e === 'string' ? e : e.textContent).join(''); }
  setAttribute(name, value) { this[name] = value; }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  addEventListener(name, fn) { this.handlers[name] = fn; }
  emit(name) { this.handlers[name]({ preventDefault() {} }); }
  click() { this.emit('click'); }
  focus() { this.focused = true; }
  scrollIntoView() {}
  all(tag) {
    return this.children.filter(e => e instanceof Element)
      .flatMap(e => e.tag === tag ? [e] : e.all(tag));
  }
  button(label) { return this.all('button').find(e => e.textContent === label); }
}

function popup() {
  const ui = Object.fromEntries([...html.matchAll(/<(\w+)[^>]* id="([^"]+)"/g)].map(m => [m[2], new Element(m[1])]));
  const window = new Element('window');
  window.close = () => { window.closed = true; };
  const document = new Element('document');
  document.getElementById = id => ui[id];
  document.createElement = tag => new Element(tag);
  const calls = [], timers = new Set();
  const runtime = {
    sendNativeMessage(host, request, reply) {
      assert.equal(host, 'com.tecillas.persona_core');
      calls.push({ request:{...request}, reply });
    }
  };
  runInNewContext(script, { document, window, chrome:{runtime},
    setTimeout(fn) { timers.add(fn); return fn; }, clearTimeout(fn) { timers.delete(fn); }
  });
  function type(value) { ui.query.value = value; ui.query.emit('input'); }
  function find(value) { type(value); ui.lookup.emit('submit'); }
  return { ...ui, window, document, runtime, calls, timers, type, find };
}

test('popup and keyboard shortcut require no extra access or persistence', () => {
  assert.equal(manifest.action.default_popup, 'recall.html');
  assert.equal(manifest.commands._execute_action.suggested_key.default, 'Alt+Shift+R');
  assert.deepEqual(manifest.permissions, ['nativeMessaging']);
  assert.match(html, /autocomplete="off"/);
  assert.match(html, /spellcheck="false"/);
  assert.match(html, /default-src 'none'/);
  assert.match(html, /form-action 'none'/);
  assert.match(html, /<script defer src="recall.js"><\/script>/);
  assert.doesNotMatch(script + html + read('recall.css'),
    /https?:|\bfetch\b|XMLHttpRequest|WebSocket|sendBeacon|sendMessage|postMessage|chrome\.(tabs|storage)|localStorage|sessionStorage|indexedDB|innerHTML|outerHTML|console\./);
});

test('launch and typing are silent, queries are explicit and limited by code points', () => {
  const page = popup();
  assert.equal(page.query.focused, true);
  page.type('草稿');
  page.find('   ');
  page.find('🙂'.repeat(257));
  assert.match(page.status.textContent, /256/);
  assert.equal(page.calls.length, 0);
  page.find('🙂'.repeat(256));
  assert.equal(page.calls.length, 1);
  page.find('  #12  ');
  assert.deepEqual(page.calls[1].request, {action:'recall', query:'#12', limit:5});
  page.calls[1].reply({results:[]});
  assert.match(page.status.textContent, /没找到.*#12/);
  page.calls[0].reply({results:[record]});
  assert.equal(page.results.textContent, '');
  assert.match(page.status.textContent, /没找到/);
});

test('quotes are inert, read on demand, follow host offsets and are discarded on collapse', () => {
  const page = popup();
  page.find('出行');
  page.calls[0].reply({results:[record, {...record,id:13,source:'automatic'}, {...record,id:14,source:'confirmed'}]});
  assert.equal(page.calls.length, 1);
  const list = page.results;
  assert.match(list.textContent, /主动留存.*<img src=x>.*自动筛选.*本人确认/);
  assert.equal(list.all('img').length, 0);
  const toggle = list.button('查看原话');
  toggle.click();
  assert.deepEqual(page.calls[1].request, {action:'source',id:12,offset:0});
  page.calls[1].reply({id:12,text:'出行 🛶 <script>literal</script>',offset:0,total:55,next_offset:43});
  assert.equal(list.all('blockquote')[0].textContent, '出行 🛶 <script>literal</script>');
  assert.equal(list.all('script').length, 0);
  list.button('下一段').click();
  assert.deepEqual(page.calls[2].request, {action:'source',id:12,offset:43});
  page.calls[2].reply({id:12,text:'结束',offset:43,total:55,next_offset:null});
  assert.equal(list.button('下一段'), undefined);
  list.button('上一段').click();
  assert.deepEqual(page.calls[3].request, {action:'source',id:12,offset:0});
  toggle.click();
  page.calls[3].reply({id:12,text:'过期',offset:0,total:55,next_offset:null});
  assert.equal(list.all('blockquote').length, 0);
  assert.doesNotMatch(list.textContent, /过期|结束|literal/);
});

test('later matches can restart at zero and incorrect source IDs fail closed', () => {
  const page = popup();
  page.find('出行');
  page.calls[0].reply({results:[{...record,offset:2048,total:2051}]});
  page.results.button('查看原话').click();
  assert.equal(page.calls[1].request.offset, 2048);
  page.calls[1].reply({id:12,text:'后一段',offset:2048,total:2051,next_offset:null});
  page.results.button('从头读').click();
  assert.equal(page.calls[2].request.offset, 0);
  page.calls[2].reply({id:14,text:'错误内容',offset:0,total:2051,next_offset:2048});
  assert.doesNotMatch(page.results.textContent, /错误内容/);
  assert.equal(page.results.all('blockquote').length, 0);
});

test('errors and unavailable hosts expose no native diagnostics', () => {
  const page = popup();
  for (const [error, hint] of [['unindexed', /安装器/], ['invalid', /关键词/], ['missing', /重新查找/], ['unavailable', /本机程序/]]) {
    page.find('出行');
    page.calls.at(-1).reply({error});
    assert.match(page.status.textContent, hint);
  }
  page.find('出行');
  page.runtime.lastError = {message:'private-path'};
  page.calls.at(-1).reply();
  assert.doesNotMatch(page.status.textContent, /private-path/);
  assert.match(page.status.textContent, /本机程序/);
  page.find('出行');
  for (const expire of page.timers) expire();
  assert.match(page.status.textContent, /本机程序/);
});

test('editing, hiding and closing discard displayed and pending data', () => {
  const page = popup();
  for (const action of ['edit', 'pagehide', 'hidden', 'close']) {
    page.find('出行');
    page.calls.at(-1).reply({results:[record]});
    page.results.button('查看原话').click();
    if (action === 'edit') page.type('新内容');
    if (action === 'pagehide') page.window.emit('pagehide');
    if (action === 'hidden') { page.document.hidden = true; page.document.emit('visibilitychange'); }
    if (action === 'close') page.close.click();
    page.calls.at(-1).reply({id:12,text:'迟到的原话',offset:0,total:55,next_offset:null});
    assert.equal(page.query.value, action === 'edit' ? '新内容' : '');
    assert.equal(page.results.textContent, '');
    assert.equal(page.status.textContent, '');
  }
  assert.equal(page.window.closed, true);
});
