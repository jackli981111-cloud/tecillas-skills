// All searches and results stay between this reader and the native host.
(() => {
  const form = document.getElementById("lookup");
  const query = document.getElementById("query");
  const welcome = document.getElementById("welcome");
  const status = document.getElementById("status");
  const list = document.getElementById("results");
  const label = window.recallLabel;
  const sources = new Set(["manual", "automatic", "confirmed"]);
  const errors = new Set(["invalid", "missing", "unindexed"]);
  let generation = 0;

  function message(error) {
    return errors.has(error) ? error : "unavailable";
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

  function announce(key, type = "", count = "") {
    welcome.hidden = true;
    status.hidden = false;
    status.className = type;
    status.replaceChildren(label(part("span"), key, count));
    if (count === 5) status.append(" ", label(part("span"), "refine"));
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
    const meta = part("span", "", "meta " + source);
    const entry = part("bdi", "#" + id);
    entry.setAttribute("dir", "ltr");
    meta.append(label(part("span"), source), " ", entry);
    const toggle = label(part("button"), "show");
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
      const state = label(part("p"), "reading");
      state.setAttribute("role", "status");
      detail.replaceChildren(state);
      item.scrollIntoView({block:"start"});
      request({action:"source", id, offset:start}, value => {
        if (expected !== page) return;
        const {next_offset:next, total, text} = value;
        if (value.error || value.id !== id || value.offset !== start || typeof text !== "string" ||
            !natural(total) || total < start || !(next === null || (natural(next) && next > start && next < total))) {
          state.className = "error";
          label(state, message(value.error));
          return;
        }
        const quote = part("blockquote");
        display(quote, text, keyword);
        const controls = part("div", "", "controls");
        function action(key, fn) {
          const button = label(part("button"), key);
          button.addEventListener("click", fn);
          controls.append(button);
        }
        // Only keep offsets for back navigation. The host owns Unicode boundaries.
        if (previous.length) action("previous", () => read(previous.at(-1), previous.slice(0, -1)));
        if (start > 0 && previous.at(-1) !== 0) action("start", () => read(0));
        if (next !== null) action("next", () => read(next, [...previous, start]));
        detail.replaceChildren(quote, controls);
        item.scrollIntoView({block:"start"});
      });
    }

    toggle.addEventListener("click", () => {
      const open = detail.hidden;
      detail.hidden = !open;
      summary.hidden = open;
      toggle.setAttribute("aria-expanded", String(open));
      label(toggle, open ? "hide" : "show");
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
      announce("limit", "error");
      return;
    }
    announce("looking");
    request({action:"recall", query:keyword, limit:5}, value => {
      const hits = value.results;
      if (value.error || !Array.isArray(hits) || hits.length > 5 ||
          !hits.every(hit => hit && natural(hit.id) && hit.id > 0 && natural(hit.offset) &&
            typeof hit.snippet === "string" && sources.has(hit.source))) {
        announce(message(value.error), "error");
        return;
      }
      if (!hits.length) {
        announce("empty");
        return;
      }
      announce("count", "hits", hits.length);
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
