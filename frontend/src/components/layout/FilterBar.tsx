import { useMemo } from "react";

import { CalendarDays, MapPin, RefreshCw, X } from "lucide-react";

import { dateLocale, t } from "../../i18n";
import { useFilters } from "../../hooks/FiltersContext";
import type { MetaResponse } from "../../types/api";
import { cn } from "../../utils/cn";
import { plural } from "../../utils/format";
import { Button } from "../ui/Button";
import { Select } from "../ui/Select";

interface DatePreset {
  id: string;
  label: string;
  start: string | null;
  end: string | null;
}

function shiftDays(isoDate: string, days: number): string {
  const [year, month, day] = isoDate.split("-").map(Number);
  const date = new Date(Date.UTC(year, month - 1, day + days));
  return date.toISOString().slice(0, 10);
}

const monthLabel = new Intl.DateTimeFormat(dateLocale, { month: "long", year: "numeric" });
const MAX_MONTH_PRESETS = 24;

function lastDayOfMonth(year: number, month: number): string {
  return new Date(Date.UTC(year, month, 0)).toISOString().slice(0, 10);
}

/**
 * Presets are relative to the END OF THE DATA, not to today's date, and
 * include one entry per calendar month that the data covers.
 */
function buildPresets(meta: MetaResponse): DatePreset[] {
  const end = meta.max_date;
  const clamp = (start: string) => (start < meta.min_date ? meta.min_date : start);
  const presets: DatePreset[] = [
    { id: "all", label: t("All time"), start: null, end: null },
    { id: "7d", label: t("Last 7 days of data"), start: clamp(shiftDays(end, -6)), end },
    { id: "30d", label: t("Last 30 days of data"), start: clamp(shiftDays(end, -29)), end },
  ];

  let [year, month] = meta.min_date.split("-").map(Number);
  const [endYear, endMonth] = end.split("-").map(Number);
  // The cap keeps the menu short for datasets that span many years.
  for (let count = 0; (year < endYear || (year === endYear && month <= endMonth)) && count < MAX_MONTH_PRESETS; count += 1) {
    const first = `${year}-${String(month).padStart(2, "0")}-01`;
    const last = lastDayOfMonth(year, month);
    presets.push({
      id: first.slice(0, 7),
      label: monthLabel.format(new Date(year, month - 1, 1)),
      start: clamp(first),
      end: last > end ? end : last,
    });
    month += 1;
    if (month > 12) {
      month = 1;
      year += 1;
    }
  }
  return presets;
}

const dateInputClass =
  "h-9 rounded-lg border border-line-strong bg-surface px-2.5 text-sm font-medium text-ink transition-colors hover:bg-canvas";

export function FilterBar() {
  const { filters, setDateRange, setRegion, resetFilters, hasActiveFilters, meta, refresh, refreshing } = useFilters();
  const presets = useMemo(() => (meta ? buildPresets(meta) : []), [meta]);
  const regionLabel = meta?.dataset.labels.region ?? "Region";

  const activePreset =
    presets.find((preset) => preset.start === filters.startDate && preset.end === filters.endDate)?.id ?? "custom";

  const handlePreset = (id: string) => {
    const preset = presets.find((item) => item.id === id);
    if (preset) setDateRange(preset.start, preset.end);
  };

  // An empty date input means "no limit on this side".
  const handleStart = (value: string) => setDateRange(value || null, filters.endDate);
  const handleEnd = (value: string) => setDateRange(filters.startDate, value || null);

  return (
    <div className="flex flex-wrap items-center gap-2">
      <Select
        label={t("Date range")}
        icon={<CalendarDays className="size-4" aria-hidden />}
        value={activePreset}
        onChange={(event) => handlePreset(event.target.value)}
        disabled={!meta}
        className="w-48"
      >
        {presets.map((preset) => (
          <option key={preset.id} value={preset.id}>
            {preset.label}
          </option>
        ))}
        {activePreset === "custom" && <option value="custom">{t("Custom range")}</option>}
      </Select>

      <div className="flex items-center gap-1.5">
        <label className="sr-only" htmlFor="filter-start-date">
          {t("From date")}
        </label>
        <input
          id="filter-start-date"
          type="date"
          className={dateInputClass}
          value={filters.startDate ?? ""}
          min={meta?.min_date}
          max={filters.endDate ?? meta?.max_date}
          onChange={(event) => handleStart(event.target.value)}
          disabled={!meta}
        />
        <span className="text-sm text-ink-faint" aria-hidden>
          –
        </span>
        <label className="sr-only" htmlFor="filter-end-date">
          {t("To date")}
        </label>
        <input
          id="filter-end-date"
          type="date"
          className={dateInputClass}
          value={filters.endDate ?? ""}
          min={filters.startDate ?? meta?.min_date}
          max={meta?.max_date}
          onChange={(event) => handleEnd(event.target.value)}
          disabled={!meta}
        />
      </div>

      {(!meta || meta.dataset.capabilities.region) && (
        <Select
          label={t(regionLabel)}
          icon={<MapPin className="size-4" aria-hidden />}
          value={filters.region ?? ""}
          onChange={(event) => setRegion(event.target.value || null)}
          disabled={!meta}
          className="w-52"
        >
          <option value="">{t("All {regions}", { regions: plural(regionLabel) })}</option>
          <optgroup label={t("{region}, by revenue", { region: regionLabel })}>
            {meta?.regions.map((region) => (
              <option key={region} value={region}>
                {region}
              </option>
            ))}
          </optgroup>
        </Select>
      )}

      {hasActiveFilters && (
        <Button variant="ghost" onClick={resetFilters} icon={<X className="size-4" aria-hidden />}>
          {t("Reset")}
        </Button>
      )}

      <Button
        onClick={() => void refresh()}
        disabled={refreshing}
        icon={<RefreshCw className={cn("size-4", refreshing && "animate-spin")} aria-hidden />}
        title={t("Reload the dataset on the server and fetch everything again")}
      >
        {t("Refresh")}
      </Button>
    </div>
  );
}
