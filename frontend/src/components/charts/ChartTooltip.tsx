import type { ReactNode } from "react";

interface TooltipEntry {
  dataKey?: unknown;
  name?: unknown;
  value?: unknown;
  color?: string;
  payload?: Record<string, unknown>;
}

export interface ChartTooltipProps {
  active?: boolean;
  payload?: readonly TooltipEntry[];
  label?: unknown;
  /** Text for the tooltip heading. Receives the hovered data row. */
  title?: (label: unknown, row: Record<string, unknown> | undefined) => ReactNode;
  formatValue: (value: number, dataKey: string) => string;
  /** Extra line under the values, e.g. a "partial month" note. */
  footer?: (row: Record<string, unknown> | undefined) => ReactNode;
}

/** Tooltip shared by all charts so they look and behave the same. */
export function ChartTooltip({ active, payload, label, title, formatValue, footer }: ChartTooltipProps) {
  if (!active || !payload?.length) return null;
  const row = payload[0]?.payload;
  const note = footer?.(row);

  return (
    <div className="min-w-36 rounded-lg border border-line bg-surface px-3 py-2 shadow-lg">
      <p className="text-xs font-semibold text-ink">{title ? title(label, row) : String(label ?? "")}</p>
      <ul className="mt-1.5 space-y-1">
        {payload.map((entry) => (
          <li key={String(entry.dataKey)} className="flex items-center justify-between gap-4 text-xs">
            <span className="flex items-center gap-1.5 text-ink-soft">
              <span className="size-2 rounded-full" style={{ background: entry.color }} aria-hidden />
              {String(entry.name ?? entry.dataKey)}
            </span>
            <span className="tabular font-semibold text-ink">
              {typeof entry.value === "number" ? formatValue(entry.value, String(entry.dataKey)) : "–"}
            </span>
          </li>
        ))}
      </ul>
      {note && <p className="mt-1.5 border-t border-line pt-1.5 text-xs text-ink-faint">{note}</p>}
    </div>
  );
}
