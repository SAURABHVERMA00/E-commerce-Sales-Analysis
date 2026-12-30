import type { Insight } from "../../types/api";
import { t } from "../../i18n";

interface InsightCardProps {
  insight: Insight;
  /** Hide the category when the card already sits under a category heading. */
  showCategory?: boolean;
}

export function InsightCard({ insight, showCategory = true }: InsightCardProps) {
  return (
    <div className="rounded-lg border border-line bg-surface p-4">
      {showCategory && <p className="mb-1.5 text-xs font-medium uppercase tracking-wide text-ink-faint">{t(insight.category)}</p>}
      <p className="text-[13px] font-medium text-ink-soft">{insight.title}</p>
      <p className="mt-0.5 text-lg font-semibold leading-6 text-ink">{insight.value}</p>
      <p className="mt-2 text-[13px] leading-5 text-ink-soft">{insight.description}</p>
    </div>
  );
}
