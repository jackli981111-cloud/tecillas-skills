// Read only the active, recognized composer around a real user submit gesture.
// Do not query message history, capture pastes, edit submitted text, or send a form.
(() => {
  const kimiEditor = '#chat-box .chat-input-editor, .chat-input-editor[contenteditable="true"]';
  const composers = {
    "chatgpt.com": '#prompt-textarea, textarea[name="prompt-textarea"]',
    "claude.ai": '[data-testid="chat-input"], [data-testid="chat-input"] [contenteditable="true"], .ProseMirror[role="textbox"]',
    "gemini.google.com": 'rich-textarea .ql-editor[contenteditable="true"]',
    "chat.deepseek.com": 'textarea#chat-input, textarea[placeholder*="DeepSeek" i]',
    "grok.com": '.ProseMirror[contenteditable="true"], textarea[placeholder*="Ask anything" i]',
    "muse.ai": 'textarea[aria-label="Message"]',
    "chat.qwen.ai": 'textarea.message-input-textarea',
    "chat.z.ai": 'textarea#chat-input',
    "chat.mistral.ai": 'div.rich-text-editor[contenteditable="true"]',
    "duck.ai": 'textarea[name="user-prompt"]',
    "www.kimi.com": kimiEditor,
    "www.kimi.ai": kimiEditor,
    "www.doubao.com": 'textarea[data-testid="chat_input_input"], [data-testid="chat_input"] textarea, [data-testid="chat_input_editor"]',
    "www.perplexity.ai": '#ask-input, div.composer-editable[contenteditable="true"], div[contenteditable="true"][role="textbox"][data-lexical-editor]'
  };
  const selector = composers[location.hostname];
  if (!selector || window !== window.top) return;

  // A popup may ask for exactly one public attribute. Never send the raw
  // attribute, a URL or any part of the page's text in this reply.
  const pageLanguage = () => bookLanguage(document.documentElement?.lang);
  chrome.runtime.onMessage.addListener((message, sender, reply) => {
    if (sender.id === chrome.runtime.id && sender.url === chrome.runtime.getURL("recall.html") &&
        message?.type === "pageLanguage" && Object.keys(message).length === 1) {
      reply(pageLanguage());
    }
  });

  const buttons = {
    "muse.ai": 'button[aria-label="Send"]',
    "chat.qwen.ai": '.message-input-right-button-send',
    "chat.z.ai": '#send-message-button',
    "chat.mistral.ai": 'button[type="submit"]',
    "duck.ai": 'button[aria-label="Send"]',
    "www.kimi.com": '.send-button-container',
    "www.kimi.ai": '.send-button-container',
    "www.perplexity.ai": 'button[aria-label*="submit" i], button[data-testid*="submit" i]'
  };
  const sendButton = buttons[location.hostname] || [
    'button[data-testid="send-button"]', 'button[data-testid="send-message"]',
    '[data-testid="chat_input_send_button"]',
    'button.send-button', 'button[aria-label^="Send" i]', 'button[aria-label^="发送"]',
    'button[aria-label="Submit" i]', 'button[aria-label="提交"]', 'form button[type="submit"]'
  ].join(",");
  const pending = new WeakMap();

  function usable(editor) {
    return editor && (editor instanceof HTMLTextAreaElement || editor.isContentEditable)
      && !editor.disabled && !editor.readOnly && editor.getClientRects().length > 0
      && !editor.closest('article, [data-message-author-role], [hidden], [inert], [aria-hidden="true"], [aria-disabled="true"], [role="dialog"], [role="search"], [aria-readonly="true"]');
  }

  function textOf(editor) {
    return editor instanceof HTMLTextAreaElement ? editor.value : editor.innerText;
  }

  function caretAtEnd(editor) {
    if (editor instanceof HTMLTextAreaElement) {
      return editor.selectionStart === editor.value.length && editor.selectionEnd === editor.value.length;
    }
    const selection = window.getSelection();
    if (!selection.rangeCount || !selection.isCollapsed || !editor.contains(selection.focusNode)) return false;
    const node = selection.focusNode;
    const element = node instanceof Element ? node : node.parentElement;
    if (element.closest("pre, code, li, td, th")) return false;
    const tail = document.createRange();
    tail.selectNodeContents(editor);
    tail.setStart(node, selection.focusOffset);
    return !tail.toString().length;
  }

  function suggesting(editor) {
    if (editor.matches('[aria-activedescendant], [aria-expanded="true"], [aria-autocomplete="inline"], [aria-autocomplete="both"]')) return true;
    return Array.from(document.querySelectorAll('[role="listbox"], [role="menu"]'))
      .some(menu => !menu.closest('[aria-hidden="true"]') && menu.getClientRects().length);
  }

  // Match daily_hook.py. Any terminal -n wins, even in "abc-n-t".
  // Walk backwards once so repeated flags in a long paste remain inexpensive.
  function suffix(input) {
    let end = input.length;
    let remember = false;
    for (;;) {
      while (end && /[\s\u200b\u200e\u200f\u2060\ufeff]/u.test(input[end - 1])) end--;
      if (end < 2 || input[end - 2] !== "-") break;
      if (input[end - 1] === "n") return "n";
      if (input[end - 1] !== "t") break;
      end -= 2;
      if (!end || !/[A-Za-z_-]/.test(input[end - 1])) remember = true;
    }
    return remember ? "t" : "";
  }

  function complete(editor, key) {
    if (!caretAtEnd(editor) || suggesting(editor)) return;
    const text = textOf(editor);
    if (text.trim() === "-r") {
      key.preventDefault();
      key.stopImmediatePropagation();
      pending.delete(editor);
      // Don't let the next keystrokes land in chat while the popup opens.
      editor.blur();
      chrome.runtime.sendMessage({type: "openRecall"}).catch(() => {});
      return;
    }
    if (/(?:^|\s)-r\s*$/u.test(text)) return;
    if (!text.trim() || suffix(text) || /(?:^|\s)[/@][^\s]*$/u.test(text)) return;
    // Chrome's editing command participates in Undo and notifies controlled
    // textareas and rich editors through their ordinary input event.
    const marker = /[ \t]$/.test(text) ? "-t" : " -t";
    if (document.execCommand("insertText", false, marker)) {
      key.preventDefault();
      key.stopImmediatePropagation();
    }
  }

  function watchSubmit(editor) {
    const prompt = textOf(editor);
    if (!prompt.trim()) return;
    if (suffix(prompt) === "n") {
      pending.delete(editor);
      return;
    }
    pending.set(editor, check);
    // Some sites clear their composer on the following render. Never store a
    // draft that remains in place or a newline inserted by the site.
    const delays = [0, 50, 150, 400, 600];
    function check() {
      if (pending.get(editor) !== check) return;
      const current = editor.isConnected ? editor : document.querySelector(selector);
      if (current && !textOf(current).trim()) {
        pending.delete(editor);
        const message = { type: "submit", prompt };
        // A browser UI fallback is for the popup only. Never replace an AI preference with it.
        const aiLanguage = pageLanguage();
        if (aiLanguage) message.aiLanguage = aiLanguage;
        chrome.runtime.sendMessage(message).catch(() => {});
      } else if (!delays.length || (current && textOf(current) !== prompt)) {
        pending.delete(editor);
      } else {
        setTimeout(check, delays.shift());
      }
    }
    setTimeout(check, delays.shift());
  }

  window.addEventListener("keydown", event => {
    if (!event.isTrusted || event.defaultPrevented || event.repeat || event.isComposing ||
        event.keyCode === 229 || event.altKey || event.shiftKey ||
        (event.key !== "Enter" && event.key !== "Tab")) return;
    const editor = event.target.closest?.(selector);
    if (!usable(editor) || document.activeElement !== editor) return;
    if (event.key === "Tab") {
      if (!event.ctrlKey && !event.metaKey) complete(editor, event);
    } else if (!suggesting(editor)) {
      watchSubmit(editor);
    }
  }, true);

  window.addEventListener("click", event => {
    if (!event.isTrusted || event.defaultPrevented || event.button !== 0) return;
    const button = event.target.closest?.(sendButton);
    if (!button || button.closest('[disabled], [aria-disabled="true"]')) return;
    const container = button.closest("form") || document;
    const editors = Array.from(container.querySelectorAll(selector)).filter(usable);
    if (editors.length === 1) watchSubmit(editors[0]);
  }, true);

  window.addEventListener("beforeinput", event => {
    if (!event.isTrusted || !event.inputType?.startsWith("delete")) return;
    const editor = event.target.closest?.(selector);
    if (editor) pending.delete(editor);
  }, true);
})();
