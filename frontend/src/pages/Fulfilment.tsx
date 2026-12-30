import { PackageCheck, PackageX, Truck, Undo2 } from "lucide-react";
import { Link } from "react-router-dom";

import { ColumnChart } from "../components/charts/ColumnChart";
import { RankedBarChart } from "../components/charts/RankedBarChart";
import { TrendLineChart } from "../components/charts/TrendLineChart";
import { chartColors } from "../components/charts/chartTheme";
import { DataCard } from "../components/dashboard/DataCard";
import { KpiCard, KpiGrid } from "../components/dashboard/KpiCard";
import { SectionHeading } from "../components/dashboard/PageHeader";
import { DataTable, type Column } from "../components/tables/DataTable";
import { ExportButton } from "../components/tables/ExportButton";
import { EmptyState } from "../components/ui/States";
import { useDataset } from "../hooks/FiltersContext";
import { useAnalytics } from "../hooks/useAnalytics";
import { lang, t } from "../i18n";
import { api } from "../services/api";
import type { RateRow, SegmentRow, StatusRow } from "../types/api";
import { cn } from "../utils/cn";
import { downloadCsv } from "../utils/csv";
import { formatCurrency, formatCurrencyCompact, formatDate, formatNumber, formatPercent, plural } from "../utils/format";

/** A rate from a handful of lines says little, so small groups are left out of the charts. */
const MIN_LINES_FOR_RATE = 200;

const STATUS_NOTES: Record<string, string> = {
  Delivered: t("Confirmed delivered or completed"),
  Shipped: t("Shipped; the final outcome is not recorded"),
  "In transit": t("Picked up or out for delivery"),
  Pending: t("Not yet shipped"),
  Other: t("A status that fits no other group; counted as a sale"),
  Returned: t("Returned, refunded or rejected by the buyer"),
  "Lost or damaged": t("Lost or damaged in transit"),
  Cancelled: t("Cancelled before shipping"),
};

const statusColumns: Column<StatusRow>[] = [
  {
    id: "status",
    header: t("Status"),
    render: (row) => (
      <div>
        <p className="font-medium">{t(row.status)}</p>
        <p className="text-xs text-ink-faint">{STATUS_NOTES[row.status]}</p>
      </div>
    ),
  },
  { id: "lines", header: t("Order lines"), align: "right", render: (row) => formatNumber(row.lines) },
  { id: "share", header: t("Share of lines"), align: "right", render: (row) => formatPercent(row.lines_share_pct) },
  { id: "value", header: t("Value"), align: "right", render: (row) => formatCurrency(row.value) },
];

function segmentColumns(heading: string, showCancellations: boolean, showReturns: boolean): Column<SegmentRow>[] {
  const columns: Column<SegmentRow>[] = [
    { id: "segment", header: heading, render: (row) => <span className="font-medium">{t(row.segment)}</span> },
    { id: "revenue", header: t("Gross revenue"), align: "right", render: (row) => formatCurrency(row.gross_revenue) },
    { id: "share", header: t("Share"), align: "right", render: (row) => formatPercent(row.revenue_share_pct) },
    { id: "orders", header: t("Orders"), align: "right", render: (row) => formatNumber(row.orders) },
    { id: "aov", header: t("Avg order value"), align: "right", render: (row) => formatCurrency(row.average_order_value) },
  ];
  if (showCancellations) {
    columns.push({ id: "cancel", header: t("Cancellation rate"), align: "right", render: (row) => formatPercent(row.cancellation_rate_pct) });
  }
  if (showReturns) {
    columns.push({
      id: "returns",
      header: t("Return rate"),
      align: "right",
      render: (row) => (row.return_rate_pct === null ? <span className="text-ink-faint">{t("not recorded")}</span> : formatPercent(row.return_rate_pct)),
    });
  }
  return columns;
}

const rateFooter = (row: Record<string, unknown> | undefined) =>
  row
    ? t("{cancelled} of {placed} order lines", { cancelled: formatNumber(Number(row.cancelled_lines)), placed: formatNumber(Number(row.lines_placed)) })
    : null;

/** Groups large enough to compare, highest cancellation rate first. */
function comparable(rows: RateRow[], limit: number): RateRow[] {
  return rows
    .filter((row) => row.lines_placed >= MIN_LINES_FOR_RATE && row.name !== "Unknown")
    .sort((a, b) => b.cancellation_rate_pct - a.cancellation_rate_pct)
    .slice(0, limit);
}

export function Fulfilment() {
  const summary = useAnalytics(api.fulfilmentSummary);
  const cancellations = useAnalytics(api.cancellations);
  const { labels, can, silentChannels } = useDataset();

  const kpi = summary.data?.kpis ?? null;
  const ready = Boolean(summary.data);
  const regionWord = t(labels.region).toLowerCase();
  const channelWord = t(labels.channel).toLowerCase();
  const partialReturns = silentChannels.length > 0;
  const recordedNote = partialReturns ? t("Not recorded for: {channels}", { channels: silentChannels.join(", ") }) : null;

  // A plain list of sales has nothing to show here; say so instead of showing empty charts.
  if (!can.status && !can.cancellations && !can.returns && !can.channel && !can.customer_type) {
    return (
      <div className="rounded-xl border border-line bg-surface">
        <EmptyState
          title={t("This dataset has no order outcomes to analyse")}
          message={t("This page needs at least one of: an order status column, cancelled or returned orders, a channel column, or a customer type column.")}
          minHeight={260}
        />
        <p className="pb-8 text-center text-[13px]">
          <Link to="/data" className="font-medium text-brand-700 hover:underline">
            {t("Review the column mapping")}
          </Link>
        </p>
      </div>
    );
  }

  const missing = [
    !can.status && t("an order status column"),
    !can.channel && t("a channel column"),
    !can.customer_type && t("a customer type column"),
    !can.category && t("a category column"),
  ].filter((item): item is string => Boolean(item));
  const kpiCount = 1 + Number(can.cancellations) * 2 + Number(can.returns);
  const showRegionRates = can.cancellations && can.region;
  const showCategoryRates = can.cancellations && can.category;
  const showCategoryReturns = can.returns && can.category;

  return (
    <>
      <KpiGrid columns={kpiCount >= 4 ? 4 : kpiCount === 3 ? 3 : 2}>
        <KpiCard
          label={t("Order lines placed")}
          value={ready ? formatNumber(kpi?.lines_placed ?? 0) : null}
          detail={kpi && (can.cancellations ? t("{count} billed (not cancelled)", { count: formatNumber(kpi.billed_lines) }) : t("All billed"))}
          icon={<PackageCheck className="size-4" aria-hidden />}
          loading={summary.loading}
        />
        {can.cancellations && (
          <KpiCard
            label={t("Cancellation rate")}
            value={ready ? formatPercent(kpi?.cancellation_rate_pct ?? 0) : null}
            detail={kpi && t("{count} lines cancelled before shipping", { count: formatNumber(kpi.cancelled_lines) })}
            icon={<PackageX className="size-4" aria-hidden />}
            loading={summary.loading}
          />
        )}
        {can.returns && (
          <KpiCard
            label={partialReturns ? t("Return rate (where recorded)") : t("Return rate")}
            value={ready ? formatPercent(kpi?.recorded_return_rate_pct ?? 0) : null}
            detail={kpi && [t("{amount} returned", { amount: formatCurrencyCompact(-kpi.returns_value) }), recordedNote].filter(Boolean).join(" · ")}
            icon={<Undo2 className="size-4" aria-hidden />}
            loading={summary.loading}
          />
        )}
        {can.cancellations && (
          <KpiCard
            label={t("Value of cancelled lines")}
            value={ready ? formatCurrencyCompact(kpi?.cancelled_value_recorded ?? 0) : null}
            detail={kpi && t("Recorded on {recorded} of {total} cancelled lines", { recorded: formatNumber(kpi.cancelled_lines_with_value), total: formatNumber(kpi.cancelled_lines) })}
            icon={<Truck className="size-4" aria-hidden />}
            loading={summary.loading}
          />
        )}
      </KpiGrid>

      {(can.status || can.cancellations) && (
        <div className={cn("grid grid-cols-1 gap-6", can.status && can.cancellations && "xl:grid-cols-2")}>
          {can.status && (
            <DataCard
              title={t("What happened to each order line")}
              subtitle={t("Order lines by their latest status")}
              state={summary}
              isEmpty={(data) => data.statuses.length === 0}
              height={300}
            >
              {(data) => (
                <RankedBarChart
                  data={data.statuses.map((row) => ({ ...row, status_label: t(row.status) }))}
                  labelKey="status_label"
                  valueKey="lines"
                  valueName={t("Order lines")}
                  formatValue={formatNumber}
                  labelWidth={120}
                  tooltipFooter={(row) => (row ? `${t("{share} of lines", { share: formatPercent(Number(row.lines_share_pct)) })} · ${STATUS_NOTES[String(row.status)] ?? ""}` : null)}
                />
              )}
            </DataCard>
          )}

          {can.cancellations && (
            <DataCard
              title={t("Cancellation rate over time")}
              subtitle={t("Share of order lines cancelled, by order date, with a 7-day rate")}
              state={cancellations}
              isEmpty={(data) => data.daily.length === 0}
              height={300}
            >
              {(data) => (
                <TrendLineChart
                  data={data.daily}
                  xKey="date"
                  series={[
                    { key: "cancellation_rate_pct", name: t("Daily rate"), color: chartColors.muted, width: 1 },
                    { key: "cancellation_rate_7d_pct", name: t("7-day rate"), color: chartColors.primary },
                  ]}
                  formatValue={(value) => formatPercent(value)}
                  formatAxis={(value) => `${value}%`}
                  formatX={(value) => formatDate(value, "short")}
                  tooltipTitle={(label) => formatDate(String(label))}
                  tooltipFooter={rateFooter}
                  minTickGap={48}
                  height={300}
                />
              )}
            </DataCard>
          )}
        </div>
      )}

      {(showCategoryRates || showCategoryReturns || showRegionRates) && (
        <SectionHeading
          title={can.cancellations && can.returns ? t("Where cancellations and returns are highest") : can.cancellations ? t("Where cancellations are highest") : t("Where returns are highest")}
          description={t("Groups with fewer than {count} order lines are left out, because their rates are not reliable.", { count: MIN_LINES_FOR_RATE })}
        />
      )}

      {(showCategoryRates || showCategoryReturns) && (
        <div className={cn("grid grid-cols-1 gap-6", showCategoryRates && showCategoryReturns && "xl:grid-cols-2")}>
          {showCategoryRates && (
            <DataCard
              title={t("Cancellation rate by category")}
              subtitle={t("Share of order lines cancelled before shipping")}
              state={cancellations}
              isEmpty={(data) => comparable(data.by_category, 10).length === 0}
              emptyMessage={t("No category has {count} or more order lines in this selection.", { count: MIN_LINES_FOR_RATE })}
              height={300}
            >
              {(data) => (
                <ColumnChart
                  data={comparable(data.by_category, 10)}
                  xKey="name"
                  series={[{ key: "cancellation_rate_pct", name: t("Cancellation rate") }]}
                  formatValue={(value) => formatPercent(value)}
                  formatAxis={(value) => `${value}%`}
                  showLabels
                  angledLabels
                  height={320}
                  tooltipFooter={rateFooter}
                />
              )}
            </DataCard>
          )}

          {showCategoryReturns && (
            <DataCard
              title={t("Return rate by category")}
              subtitle={
                partialReturns
                  ? t("Returned value as a share of gross revenue, leaving out {channels} (returns not recorded)", { channels: silentChannels.join(", ") })
                  : t("Returned value as a share of gross revenue")
              }
              state={cancellations}
              isEmpty={(data) => data.returns_by_category.filter((row) => row.units_sold >= MIN_LINES_FOR_RATE).length === 0}
              emptyMessage={t("No category has {count} or more units with return data in this selection.", { count: MIN_LINES_FOR_RATE })}
              height={300}
            >
              {(data) => (
                <ColumnChart
                  data={data.returns_by_category.filter((row) => row.units_sold >= MIN_LINES_FOR_RATE).slice(0, 10)}
                  xKey="name"
                  series={[{ key: "return_rate_pct", name: t("Return rate") }]}
                  formatValue={(value) => formatPercent(value)}
                  formatAxis={(value) => `${value}%`}
                  showLabels
                  tooltipFooter={(row) => (row ? t("{returned} returned of {gross}", { returned: formatCurrency(-Number(row.returns_value)), gross: formatCurrency(Number(row.gross_revenue)) }) : null)}
                />
              )}
            </DataCard>
          )}
        </div>
      )}

      {showRegionRates && (
        <DataCard
          title={t("{region} cancellation rates", { region: t(labels.region) })}
          subtitle={t("The 12 {regions} with the highest share of order lines cancelled", { regions: plural(labels.region) })}
          state={cancellations}
          isEmpty={(data) => comparable(data.by_region, 12).length === 0}
          emptyMessage={t("No {region} has {count} or more order lines in this selection.", { region: regionWord, count: MIN_LINES_FOR_RATE })}
          actions={
            <ExportButton
              disabled={!cancellations.data?.by_region.length}
              onExport={() =>
                downloadCsv("cancellations-by-region.csv", cancellations.data?.by_region ?? [], [
                  { header: t(labels.region), value: (row) => row.name },
                  { header: t("Order lines placed"), value: (row) => row.lines_placed },
                  { header: t("Cancelled lines"), value: (row) => row.cancelled_lines },
                  { header: t("Cancellation rate (%)"), value: (row) => row.cancellation_rate_pct.toFixed(2) },
                ])
              }
            />
          }
          height={440}
        >
          {(data) => (
            <RankedBarChart
              data={comparable(data.by_region, 12)}
              labelKey="name"
              valueKey="cancellation_rate_pct"
              valueName={t("Cancellation rate")}
              formatValue={(value) => formatPercent(value)}
              formatAxis={(value) => `${value}%`}
              labelWidth={150}
              tooltipFooter={rateFooter}
            />
          )}
        </DataCard>
      )}

      {(can.status || can.channel || can.customer_type) && (
        <SectionHeading title={t("Detail tables")} description={t("How order outcomes differ between groups of orders.")} />
      )}

      {can.status && (
        <DataCard title={t("Order status")} flush state={summary} isEmpty={(data) => data.statuses.length === 0} height={300}>
          {(data) => <DataTable caption={t("Order lines by status")} columns={statusColumns} rows={data.statuses} rowKey={(row) => row.status} />}
        </DataCard>
      )}

      {(can.channel || can.customer_type) && (
        <div className={cn("grid grid-cols-1 gap-6", can.channel && can.customer_type && "2xl:grid-cols-2")}>
          {can.channel && (
            <DataCard
              title={t("Orders by {channel}", { channel: channelWord })}
              subtitle={partialReturns ? t("Return rate: not recorded for: {channels}", { channels: silentChannels.join(", ").toLowerCase() }) : undefined}
              flush
              state={summary}
              isEmpty={(data) => data.channels.length === 0}
              height={160}
            >
              {(data) => (
                <DataTable
                  caption={t("Orders by {channel}", { channel: channelWord })}
                  columns={segmentColumns(t(labels.channel), can.cancellations, can.returns)}
                  rows={data.channels.slice(0, 15)}
                  rowKey={(row) => row.segment}
                />
              )}
            </DataCard>
          )}

          {can.customer_type && (
            <DataCard
              title={t("Orders by customer type")}
              subtitle={partialReturns ? t("Return rates are not shown, because returns are recorded for only part of the orders") : undefined}
              flush
              state={summary}
              isEmpty={(data) => data.customer_types.length === 0}
              height={160}
            >
              {(data) => (
                <DataTable
                  caption={t("Orders by customer type")}
                  columns={segmentColumns(t("Customer type"), can.cancellations, can.returns && !partialReturns)}
                  rows={data.customer_types.slice(0, 15)}
                  rowKey={(row) => row.segment}
                />
              )}
            </DataCard>
          )}
        </div>
      )}

      {missing.length > 0 && (
        <p className="rounded-xl border border-dashed border-line bg-surface px-5 py-4 text-[13px] text-ink-soft">
          {t("This page shows more when the file has {columns}.", { columns: new Intl.ListFormat(lang, { type: "disjunction" }).format(missing) })}{" "}
          <Link to="/data" className="font-medium text-brand-700 hover:underline">
            {t("Review the column mapping")}
          </Link>
        </p>
      )}
    </>
  );
}
