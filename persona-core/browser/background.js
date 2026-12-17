// The page path can only submit text or open an empty extension-owned window.
// Only the separate popup reads results. Never route a native reply to a tab.
importScripts("language.js");
const nativeHost = "com.tecillas.persona_core";
const manifest = chrome.runtime.getManifest();
const sites = new Set(manifest.content_scripts[0].matches.map(pattern => new URL(pattern).origin));

function showConnectionError(unavailable) {
  // The badge only reports bridge availability. No message or memory status is shown.
  chrome.action.setBadgeText({ text: unavailable ? "!" : "" });
  chrome.action.setTitle({
    title: unavailable ? "Tecillas mylifebook · Can’t reach the local app. Run the installer again and reload your chat." :
      manifest.action.default_title
  });
}

chrome.runtime.onMessage.addListener((message, sender) => {
  if (sender.id !== chrome.runtime.id || sender.frameId !== 0 || !sites.has(sender.origin)) return;
  if (message?.type === "openRecall" && Object.keys(message).length === 1) {
    const hint = () => chrome.action.setTitle({title:"Tecillas mylifebook · Click the extension icon to find memories on this device."});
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
  if (bookLanguages.has(message.aiLanguage)) event.aiLanguage = message.aiLanguage;
  chrome.runtime.sendNativeMessage(nativeHost, event, () => {
    showConnectionError(Boolean(chrome.runtime.lastError));
  });
});
