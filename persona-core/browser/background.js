// The page path can only submit text or open an empty extension-owned window.
// Only the separate popup reads results. Never route a native reply to a tab.
const nativeHost = "com.tecillas.persona_core";
const manifest = chrome.runtime.getManifest();
const sites = new Set(manifest.content_scripts[0].matches.map(pattern => new URL(pattern).origin));

function showConnectionError(unavailable) {
  // The badge only reports bridge availability. No message or memory status is shown.
  chrome.action.setBadgeText({ text: unavailable ? "!" : "" });
  chrome.action.setTitle({
    title: unavailable ? "Tecillas mylifebook · 无法连接本机程序。请重新运行安装器并刷新聊天网页。" :
      manifest.action.default_title
  });
}

chrome.runtime.onMessage.addListener((message, sender) => {
  if (sender.id !== chrome.runtime.id || sender.frameId !== 0 || !sites.has(sender.origin)) return;
  if (message?.type === "openRecall" && Object.keys(message).length === 1) {
    const hint = () => chrome.action.setTitle({title:"Tecillas mylifebook · 点击扩展图标，在本机回顾记忆。"});
    if (typeof chrome.action.openPopup === "function") chrome.action.openPopup().catch(hint);
    else hint();
    return;
  }
  if (message?.type !== "submit" || typeof message.prompt !== "string" || !message.prompt.trim()) return;
  const event = {
    hook_event_name: "UserPromptSubmit",
    prompt: message.prompt,
    turn_id: crypto.randomUUID()
  };
  chrome.runtime.sendNativeMessage(nativeHost, event, () => {
    showConnectionError(Boolean(chrome.runtime.lastError));
  });
});
