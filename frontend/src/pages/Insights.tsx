import { FileDown } from "lucide-react";

import { DataCard } from "../components/dashboard/DataCard";
import { InsightCard } from "../components/dashboard/InsightCard";
import { SectionHeading } from "../components/dashboard/PageHeader";
import { DataTable, type Column } from "../components/tables/DataTable";
import { ExportButton } from "../components/tables/ExportButton";
import { Badge } from "../components/ui/Badge";
import { Card, CardHeader } from "../components/ui/Card";
import { EmptyState } from "../components/ui/States";
import { useDataset, useFilters } from "../hooks/FiltersContext";
import { useAnalytics } from "../hooks/useAnalytics";
import { t } from "../i18n";
import { api } from "../services/api";
import type { DataQualityRow, Insight, Recommendation } from "../types/api";
import { downloadCsv, downloadTextFile } from "../utils/csv";
import { formatCurrency, formatDate, formatNumber, formatPercent, plural } from "../utils/format";

const PRIORITY_TONES: Record<Recommendation["priority"], "negative" | "warning" | "neutral"> = {
  High: "negative",
  Medium: "warning",
  Low: "neutral",
};

const RECORD_TYPE_LABELS: Record<string, string> = {
  sale: t("Billed order lines (analysed as sales)"),
  returned: t("Billed, then returned or lost (sales and returns)"),
  refund: t("Refunds: negative quantity or amount (returns)"),
  cancelled: t("Cancelled before shipping (cancellation analysis)"),
  no_value: t("No quantity or amount recorded (excluded)"),
  invalid_date: t("Date could not be read (excluded)"),
  "exact_duplicate (removed)": t("Exact duplicate rows (removed)"),
};

const qualityColumns: Column<DataQualityRow>[] = [
  { id: "type", header: t("Raw rows classified as"), render: (row) => RECORD_TYPE_LABELS[row.record_type] ?? row.record_type },
  { id: "rows", header: t("Rows"), align: "right", render: (row) => formatNumber(row.rows) },
  { id: "pct", header: t("% of raw rows"), align: "right", render: (row) => formatPercent(row.pct_of_raw_rows, 2) },
  { id: "value", header: t("Value"), align: "right", render: (row) => formatCurrency(row.value) },
];

function groupByCategory(insights: Insight[]): [string, Insight[]][] {
  const groups = new Map<string, Insight[]>();
  for (const insight of insights) {
    groups.set(insight.category, [...(groups.get(insight.category) ?? []), insight]);
  }
  return [...groups.entries()];
}

export function Insights() {
  const { params, filters, meta } = useFilters();
  const { labels, can, silentChannels, name } = useDataset();
  const insights = useAnalytics(api.insights);
  const data = insights.data;

  const scope = [
    filters.startDate || filters.endDate
      ? `${formatDate(filters.startDate ?? meta?.min_date)} – ${formatDate(filters.endDate ?? meta?.max_date)}`
      : t("All dates"),
    ...(can.region ? [filters.region ?? t("All {regions}", { regions: plural(labels.region), region: t(labels.region) })] : []),
  ].join(" · ");

  const downloadReport = async () => {
    downloadTextFile("ecommerce-analytics-report.md", await api.insightsReport(params), "text/markdown");
  };

  const exportInsights = () => {
    const rows = [
      ...(data?.insights ?? []).map((item) => ({ type: t("Insight"), group: t(item.category), title: item.title, value: item.value, detail: item.description })),
      ...(data?.recommendations ?? []).map((item) => ({
        type: t("Recommendation"),
        group: t("{priority} priority", { priority: t(item.priority) }),
        title: item.title,
        value: "",
        detail: t("{rationale} Evidence: {evidence}", { rationale: item.rationale, evidence: item.evidence.join("; ") }),
      })),
    ];
    downloadCsv("insights.csv", rows, [
      { header: t("Type"), value: (row) => row.type },
      { header: t("Category / priority"), value: (row) => row.group },
      { header: t("Title"), value: (row) => row.title },
      { header: t("Value"), value: (row) => row.value },
      { header: t("Detail"), value: (row) => row.detail },
    ]);
  };

  return (
    <>
      <Card className="flex flex-wrap items-center justify-between gap-4 p-5">
        <div>
          <p className="text-sm font-semibold text-ink">{t("Calculated from your data, not generated")}</p>
          <p className="mt-0.5 max-w-3xl text-[13px] leading-5 text-ink-soft">
            {t(
              "Every figure below is computed by the API for the current selection ({scope}). A recommendation appears only when its rule is met, and it lists the numbers that triggered it. No language model is involved.",
              { scope },
            )}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <ExportButton label={t("Export CSV")} disabled={!data?.insights.length} onExport={exportInsights} />
          <ExportButton label={t("Download report")} disabled={!data?.insights.length} onExport={downloadReport} />
        </div>
      </Card>

      <DataCard
        title={t("Key insights")}
        subtitle={data ? t("{count} findings", { count: data.insights.length }) : undefined}
        state={insights}
        isEmpty={(result) => result.insights.length === 0}
        emptyMessage={t("No sales match the selected filters, so there is nothing to analyse.")}
        height={320}
      >
        {(result) => (
          <div className="space-y-6">
            {groupByCategory(result.insights).map(([category, items]) => (
              <section key={category}>
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-soft">{t(category)}</h4>
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
                  {items.map((insight) => (
                    <InsightCard key={insight.id} insight={insight} showCategory={false} />
                  ))}
                </div>
              </section>
            ))}
          </div>
        )}
      </DataCard>

      <SectionHeading
        title={t("Recommendations")}
        description={t("Rule-based suggestions. They are hypotheses to test: the dataset has no cost, margin, customer or marketing information.")}
      />
      <DataCard
        title={t("Supported by the current data")}
        subtitle={data ? t("{count} of 10 rules triggered", { count: data.recommendations.length }) : undefined}
        state={insights}
        isEmpty={(result) => result.recommendations.length === 0}
        emptyTitle={t("No recommendation rule was triggered")}
        emptyMessage={t("This selection is too small or too short to support a recommendation. Widen the filters.")}
        height={240}
      >
        {(result) => (
          <ol className="divide-y divide-line">
            {result.recommendations.map((item, index) => (
              <li key={item.id} className="flex gap-4 py-4 first:pt-0 last:pb-0">
                <span className="tabular flex size-7 shrink-0 items-center justify-center rounded-full bg-canvas text-[13px] font-semibold text-ink-soft">
                  {index + 1}
                </span>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <p className="text-sm font-semibold text-ink">{item.title}</p>
                    <Badge tone={PRIORITY_TONES[item.priority]}>{t("{priority} priority", { priority: t(item.priority) })}</Badge>
                  </div>
                  <p className="mt-1 max-w-3xl text-[13px] leading-5 text-ink-soft">{item.rationale}</p>
                  <ul className="mt-2 space-y-1">
                    {item.evidence.map((fact) => (
                      <li key={fact} className="flex gap-2 text-[13px] leading-5 text-ink">
                        <span className="mt-2 size-1 shrink-0 rounded-full bg-brand-600" aria-hidden />
                        {fact}
                      </li>
                    ))}
                  </ul>
                </div>
              </li>
            ))}
          </ol>
        )}
      </DataCard>

      <SectionHeading
        title={t("Data and method")}
        description={t("How the raw dataset was prepared. These counts describe the whole dataset and do not change with the filters.")}
      />
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-5">
        <Card className="xl:col-span-3">
          <CardHeader title={t("Data preparation")} subtitle={t("Every raw row is classified; nothing is dropped silently")} />
          <div className="mt-4">
            {meta ? (
              <DataTable caption={t("Classification of raw rows")} columns={qualityColumns} rows={meta.data_quality} rowKey={(row) => row.record_type} />
            ) : (
              <EmptyState title={t("Loading")} minHeight={200} />
            )}
          </div>
        </Card>

        <Card className="xl:col-span-2">
          <CardHeader title={t("How to read the numbers")} />
          <ul className="space-y-3 px-5 pb-5 pt-4 text-[13px] leading-5 text-ink-soft">
            <li>
              <strong className="text-ink">{t("Net revenue")}</strong> {t("is the value of billed order lines minus returns and refunds.")}
            </li>
            {silentChannels.length > 0 && (
              <li>
                <strong className="text-ink">{t("Returns are not recorded for: {channels}.", { channels: silentChannels.join(", ") })}</strong>{" "}
                {t(
                  "The file never shows a return there although returns are common elsewhere, so return rates leave those orders out and net revenue is somewhat overstated.",
                )}
              </li>
            )}
            {can.cancellations && (
              <li>
                <strong className="text-ink">{t("Cancellation rate")}</strong>{" "}
                {t("is counted in order lines, because cancelled lines often have no amount recorded.")}
              </li>
            )}
            <li>
              <strong className="text-ink">{t("A product")}</strong>{" "}
              {can.variant
                ? t(
                    "is one value of the column chosen as the product; its {variants} are combined. Charts that need a column the file does not have are hidden.",
                    { variants: plural(labels.variant), variant: t(labels.variant) },
                  )
                : t("is one value of the column chosen as the product. Charts that need a column the file does not have are hidden.")}
            </li>
            <li>
              <strong className="text-ink">{t("Partial months")}</strong>{" "}
              {t("(fewer than 15 trading days) are flagged and left out of month comparisons.")}
            </li>
            <li className="flex items-center gap-1.5 text-ink-faint">
              <FileDown className="size-3.5" aria-hidden />
              {t("Dataset: {name}, {period}", {
                name: name || t("loading"),
                period: meta ? `${formatDate(meta.min_date)} – ${formatDate(meta.max_date)}` : t("loading"),
              })}
            </li>
          </ul>
        </Card>
      </div>
    </>
  );
}
