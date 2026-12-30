/**
 * Number, money and date formatting.
 *
 * Money follows the active dataset's currency, set once when the dataset
 * details arrive (see FiltersContext). Indian rupees use Indian digit
 * grouping with lakh and crore; every other currency uses K, M and B.
 */

import { dateLocale, lang, t } from "../i18n";

const MISSING = "–";
// A non-breaking space keeps "7.03 Cr" on one line in chart labels and table cells.
const NBSP = "\u00A0";

let currencyCode = "INR";
let currencySymbol = "₹";
let numberLocale = "en-IN";
let formatters = buildFormatters(numberLocale);

function buildFormatters(locale: string) {
  return {
    whole: new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }),
    oneDecimal: new Intl.NumberFormat(locale, { minimumFractionDigits: 1, maximumFractionDigits: 1 }),
    twoDecimals: new Intl.NumberFormat(locale, { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
    quantity: new Intl.NumberFormat(locale, { maximumFractionDigits: 2 }),
  };
}

/** Switch every money formatter to the dataset's currency. */
export function setCurrency(code: string, symbol: string): void {
  currencyCode = code;
  currencySymbol = symbol;
  numberLocale = code === "INR" ? "en-IN" : "en-US";
  formatters = buildFormatters(numberLocale);
}

export function getCurrencyCode(): string {
  return currencyCode;
}

function isMissing(value: number | null | undefined): value is null | undefined {
  return value === null || value === undefined || Number.isNaN(value);
}

/** 1234567 -> "12,34,567" for rupees, "1,234,567" otherwise. Fractions (1.5 kg) keep up to two decimals. */
export function formatNumber(value: number | null | undefined): string {
  if (isMissing(value)) return MISSING;
  return Number.isInteger(value) ? formatters.whole.format(value) : formatters.quantity.format(value);
}

function trimZero(value: number, digits: number): string {
  return value.toFixed(digits).replace(/\.?0+$/, "");
}

/**
 * Compact numbers for axes and KPI cards.
 * Rupees: 70283067 -> "7.03 Cr" (crore = 1,00,00,000), 856000 -> "8.56 L" (lakh = 1,00,000).
 * Others: 9726006 -> "9.73M", 45600 -> "45.6K".
 */
export function formatCompact(value: number | null | undefined): string {
  if (isMissing(value)) return MISSING;
  const magnitude = Math.abs(value);
  if (currencyCode === "INR") {
    if (magnitude >= 1e7) return `${trimZero(value / 1e7, 2)}${NBSP}${t("Cr")}`;
    if (magnitude >= 1e5) return `${trimZero(value / 1e5, 2)}${NBSP}${t("L")}`;
    // Hindi has an everyday word for thousand; "K" is kept for other currencies.
    if (lang === "hi" && magnitude >= 1e3) return `${trimZero(value / 1e3, 1)}${NBSP}${t("thousand")}`;
  } else {
    if (magnitude >= 1e9) return `${trimZero(value / 1e9, 2)}B`;
    if (magnitude >= 1e6) return `${trimZero(value / 1e6, 2)}M`;
  }
  if (magnitude >= 1e3) return `${trimZero(value / 1e3, 1)}K`;
  return formatters.whole.format(value);
}

/** Full currency: 1234.5 -> "₹1,235" (or "₹1,234.50" with `decimals`). */
export function formatCurrency(value: number | null | undefined, options: { decimals?: boolean } = {}): string {
  if (isMissing(value)) return MISSING;
  const formatter = options.decimals ? formatters.twoDecimals : formatters.whole;
  return `${value < 0 ? "-" : ""}${currencySymbol}${formatter.format(Math.abs(value))}`;
}

/** Compact currency for KPI cards and chart axes: 70283067 -> "₹7.03 Cr". */
export function formatCurrencyCompact(value: number | null | undefined): string {
  if (isMissing(value)) return MISSING;
  return `${value < 0 ? "-" : ""}${currencySymbol}${formatCompact(Math.abs(value))}`;
}

export function formatPercent(value: number | null | undefined, digits = 1): string {
  if (isMissing(value)) return MISSING;
  return `${digits === 1 ? formatters.oneDecimal.format(value) : value.toFixed(digits)}%`;
}

export function formatSignedPercent(value: number | null | undefined): string {
  if (isMissing(value)) return MISSING;
  return `${value > 0 ? "+" : ""}${formatters.oneDecimal.format(value)}%`;
}

const dateFormat = new Intl.DateTimeFormat(dateLocale, { day: "numeric", month: "short", year: "numeric" });
const shortDateFormat = new Intl.DateTimeFormat(dateLocale, { day: "numeric", month: "short" });

/** "2022-04-14" -> "14 Apr 2022". Parsed as a local date to avoid timezone shifts. */
export function formatDate(isoDate: string | null | undefined, style: "long" | "short" = "long"): string {
  if (!isoDate) return MISSING;
  const [year, month, day] = isoDate.slice(0, 10).split("-").map(Number);
  const date = new Date(year, month - 1, day);
  return (style === "long" ? dateFormat : shortDateFormat).format(date);
}

export function truncate(text: string, maxLength: number): string {
  return text.length <= maxLength ? text : `${text.slice(0, maxLength - 1).trimEnd()}…`;
}

/** 'State' -> 'states', 'Country' -> 'countries'. In Hindi: the translated word, unchanged. */
export function plural(label: string): string {
  // Hindi nouns keep the same form after a number or "all", so the translated word is used as it is.
  if (lang === "hi") return t(label);
  const word = label.toLowerCase();
  if (/[^aeiou]y$/.test(word)) return `${word.slice(0, -1)}ies`;
  return /(s|x|ch)$/.test(word) ? `${word}es` : `${word}s`;
}
