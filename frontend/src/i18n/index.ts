/**
 * Two-language support (English and Hindi).
 *
 * How it works:
 *   - English text is written in the code as usual, wrapped in t("...").
 *   - The Hindi dictionaries in ./hi/ map each English text to its Hindi text.
 *     Text without a Hindi entry is shown in English, so nothing ever goes blank.
 *   - The chosen language is remembered in the browser. Changing it reloads the
 *     page, which lets every text, including ones defined outside components,
 *     pick up the new language without any extra wiring.
 *
 * To add text: write t("New text") and add "New text": "नया पाठ" to a file in ./hi/.
 * Placeholders use braces: t("{count} orders", { count: 5 }).
 */
import { HI } from "./hi";

export type Lang = "en" | "hi";

export const LANGUAGES: { code: Lang; name: string; short: string }[] = [
  { code: "en", name: "English", short: "EN" },
  { code: "hi", name: "हिन्दी", short: "हिं" },
];

const STORAGE_KEY = "dashboard-language";

function storedLanguage(): Lang {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === "hi" ? "hi" : "en";
  } catch {
    return "en"; // storage can be blocked, e.g. in private windows
  }
}

/** The language of this page load. */
export const lang: Lang = storedLanguage();
document.documentElement.lang = lang;

/** Locale for dates: month and weekday names follow the language. Digits stay 0-9 in both. */
export const dateLocale = lang === "hi" ? "hi-IN" : "en-GB";

export function setLanguage(next: Lang): void {
  if (next === lang) return;
  try {
    window.localStorage.setItem(STORAGE_KEY, next);
  } catch {
    return;
  }
  window.location.reload();
}

/** English texts that were shown without a Hindi version; read by the checks, harmless otherwise. */
const untranslated = new Set<string>();
(window as unknown as { __untranslated?: Set<string> }).__untranslated = untranslated;

/**
 * A word placed inside a sentence. Column labels such as "State" arrive from the
 * server in English, sometimes in lower case ("state"), so in Hindi they are
 * looked up as well. Anything without an entry (a product name, a number) is kept.
 */
function fillIn(value: string | number): string {
  if (lang !== "hi" || typeof value !== "string" || !value) return String(value);
  return HI[value] ?? HI[value.charAt(0).toUpperCase() + value.slice(1)] ?? value;
}

export function t(text: string, values?: Record<string, string | number>): string {
  let result = text;
  if (lang === "hi") {
    const hindi = HI[text];
    if (hindi !== undefined) result = hindi;
    else if (/[A-Za-z]/.test(text)) untranslated.add(text);
  }
  if (!values) return result;
  return result.replace(/\{(\w+)\}/g, (placeholder, name: string) =>
    name in values ? fillIn(values[name]) : placeholder,
  );
}
