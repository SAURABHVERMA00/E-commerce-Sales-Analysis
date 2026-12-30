import type { ReactNode } from "react";

export interface StatItem {
  label: string;
  value: ReactNode;
  hint?: ReactNode;
}

/** A compact label / value list for summary panels. */
export function StatList({ items }: { items: StatItem[] }) {
  return (
    <dl className="divide-y divide-line">
      {items.map((item) => (
        <div key={item.label} className="flex items-baseline justify-between gap-4 py-2.5 first:pt-0 last:pb-0">
          <dt className="text-[13px] text-ink-soft">{item.label}</dt>
          <dd className="text-right">
            <span className="tabular text-sm font-semibold text-ink">{item.value}</span>
            {item.hint && <span className="block text-xs text-ink-faint">{item.hint}</span>}
          </dd>
        </div>
      ))}
    </dl>
  );
}
