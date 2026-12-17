// Shared by the isolated composer, worker and popup. Never inspect chat content.
const bookLanguages = new Set([
  "en", "zh-CN", "zh-TW", "ja", "ko", "es", "fr", "de", "it", "pt-BR",
  "ru", "nl", "pl", "tr", "id", "vi", "th", "hi", "ar", "sv"
]);

function bookLanguage(tag) {
  if (typeof tag !== "string" || tag.length > 64) return null;
  try {
    const {language, script, region} = new Intl.Locale(tag.trim().replaceAll("_", "-"));
    if (language === "zh") {
      const traditional = script ? script === "Hant" : ["TW", "HK", "MO"].includes(region);
      return traditional ? "zh-TW" : "zh-CN";
    }
    if (language === "pt") return "pt-BR";
    return bookLanguages.has(language) ? language : null;
  } catch {
    return null;
  }
}

function browserLanguage() {
  try { return bookLanguage(chrome.i18n.getUILanguage()); }
  catch { return null; }
}
