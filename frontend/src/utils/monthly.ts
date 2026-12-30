import type { MonthlyPoint } from "../types/api";
import { t } from "../i18n";

export function partialMonthNote(row: Record<string, unknown> | undefined): string | null {
  if (!row?.is_partial) return null;
  return t("Partial month: {days} trading days in this selection", { days: String(row.trading_days) });
}

/** Months with enough trading days to be compared fairly with each other. */
export function completeMonths(months: MonthlyPoint[]): MonthlyPoint[] {
  return months.filter((month) => !month.is_partial);
}

export function hasPartialMonth(months: MonthlyPoint[]): boolean {
  return months.some((month) => month.is_partial);
}
