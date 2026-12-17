// The popup talks only to the native host. It has no connection to chat tabs.
(() => {
  const form = document.getElementById("lookup");
  const query = document.getElementById("query");
  const welcome = document.getElementById("welcome");
  const status = document.getElementById("status");
  const list = document.getElementById("results");
  const labels = new Map([["manual", "主动留存"], ["automatic", "自动筛选"], ["confirmed", "本人确认"]]);
  const errors = new Map([
    ["unavailable", "无法连接本机程序。请重新运行安装器，再打开扩展。"],
    ["invalid", "请缩短关键词，或检查记忆编号。"],
    ["missing", "这条记忆已不可用，请重新查找。"],
    ["unindexed", "请重新运行安装器（Mac 上为 Install.command）建立索引。已有记忆会保留。"]
  ]);
  let generation = 0;

  function message(error) {
    return errors.get(error) || errors.get("unavailable");
  }

  function request(payload, receive) {
    const ticket = generation;
    let done = false;
    function finish(value) {
      clearTimeout(timer);
      if (!done && ticket === generation) receive(value || {error: "unavailable"});
      done = true;
    }
    const timer = setTimeout(() => finish(null), 15000);
    try {
      chrome.runtime.sendNativeMessage("com.tecillas.persona_core", payload, value => {
        finish(chrome.runtime.lastError ? null : value);
      });
    } catch {
      finish(null);
    }
  }

  function reset() {
    generation++;
    list.replaceChildren();
    list.hidden = true;
    status.textContent = "";
    status.hidden = true;
    welcome.hidden = false;
  }

  function clear() {
    query.value = "";
    reset();
  }

  function announce(text, type = "") {
    welcome.hidden = true;
    status.hidden = false;
    status.className = type;
    status.textContent = text;
  }

  function part(tag, text = "", style = "") {
    const el = document.createElement(tag);
    el.className = style;
    el.textContent = text;
    return el;
  }

  // Treat even Markdown, URLs and HTML-like quotes as literal, inert text.
  function display(el, text, keyword) {
    const i = text.indexOf(keyword);
    if (i < 0) el.textContent = text;
    else el.replaceChildren(text.slice(0, i), part("mark", keyword), text.slice(i + keyword.length));
  }

  function natural(n) {
    return Number.isSafeInteger(n) && n >= 0;
  }

  function render({id, snippet, source, offset}, keyword) {
    const item = part("article");
    const row = part("div", "", "row");
    const meta = part("span", labels.get(source) + "　#" + id, "meta " + source);
    const toggle = part("button", "查看原话");
    const summary = part("p", "", "snippet");
    const detail = part("div");
    display(summary, snippet, keyword);
    detail.id = "source-" + id;
    detail.hidden = true;
    toggle.setAttribute("aria-controls", detail.id);
    toggle.setAttribute("aria-expanded", "false");
    row.append(meta, toggle);
    item.append(row, summary, detail);
    let page = 0;

    function read(start, previous = []) {
      const expected = ++page;
      const state = part("p", "正在读取原话…");
      state.setAttribute("role", "status");
      detail.replaceChildren(state);
      item.scrollIntoView({block:"start"});
      request({action:"source", id, offset:start}, value => {
        if (expected !== page) return;
        const {next_offset:next, total, text} = value;
        if (value.error || value.id !== id || value.offset !== start || typeof text !== "string" ||
            !natural(total) || total < start || !(next === null || (natural(next) && next > start && next < total))) {
          state.className = "error";
          state.textContent = message(value.error);
          return;
        }
        const quote = part("blockquote");
        display(quote, text, keyword);
        const controls = part("div", "", "controls");
        function action(label, fn) {
          const button = part("button", label);
          button.addEventListener("click", fn);
          controls.append(button);
        }
        // Only keep offsets for back navigation. The host owns Unicode boundaries.
        if (previous.length) action("上一段", () => read(previous.at(-1), previous.slice(0, -1)));
        if (start > 0 && previous.at(-1) !== 0) action("从头读", () => read(0));
        if (next !== null) action("下一段", () => read(next, [...previous, start]));
        detail.replaceChildren(quote, controls);
        item.scrollIntoView({block:"start"});
      });
    }

    toggle.addEventListener("click", () => {
      const open = detail.hidden;
      detail.hidden = !open;
      summary.hidden = open;
      toggle.setAttribute("aria-expanded", String(open));
      toggle.textContent = open ? "收起原话" : "查看原话";
      if (open) read(offset);
      else {
        page++;
        detail.replaceChildren();
        item.scrollIntoView({block:"nearest"});
      }
    });
    list.append(item);
  }

  form.addEventListener("submit", event => {
    event.preventDefault();
    reset();
    const keyword = query.value.trim();
    if (!keyword) {
      query.focus();
      return;
    }
    if (Array.from(keyword).length > 256) {
      announce("关键词过长，请缩短到 256 个字以内。", "error");
      return;
    }
    announce("正在查找本机记忆…");
    request({action:"recall", query:keyword, limit:5}, value => {
      const hits = value.results;
      if (value.error || !Array.isArray(hits) || hits.length > 5 ||
          !hits.every(hit => hit && natural(hit.id) && hit.id > 0 && natural(hit.offset) &&
            typeof hit.snippet === "string" && labels.has(hit.source))) {
        announce(message(value.error), "error");
        return;
      }
      if (!hits.length) {
        announce("没找到相关记忆。试试更短的关键词，或输入编号（如 #12）。");
        return;
      }
      announce("本机记忆 · 显示 " + hits.length + " 条" + (hits.length === 5 ? "，可缩小查找范围" : ""), "hits");
      for (const hit of hits) render(hit, keyword);
      list.hidden = false;
      list.scrollTop = 0;
    });
  });
  query.addEventListener("input", reset);
  window.addEventListener("pagehide", clear);
  document.addEventListener("visibilitychange", () => { if (document.hidden) clear(); });
  document.getElementById("close").addEventListener("click", () => {
    clear();
    window.close();
  });
  clear();
  query.focus();
})();
