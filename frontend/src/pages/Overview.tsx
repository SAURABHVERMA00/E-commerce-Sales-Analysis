import { Banknote, Boxes, PackageX, Receipt, ShoppingCart, Undo2 } from "lucide-react";
import { Link } from "react-router-dom";

import { ColumnChart } from "../components/charts/ColumnChart";
import { RankedBarChart } from "../components/charts/RankedBarChart";
import { TrendLineChart } from "../components/charts/TrendLineChart";
import { chartColors } from "../components/charts/chartTheme";
import { DataCard } from "../components/dashboard/DataCard";
import { InsightCard } from "../components/dashboard/InsightCard";
import { KpiCard, KpiGrid } from "../components/dashboard/KpiCard";
import { StatList } from "../components/dashboard/StatList";
import { DataTable, type Column } from "../components/tables/DataTable";
import { ExportButton } from "../components/tables/ExportButton";
import { ErrorState } from "../components/ui/States";
import { useDataset } from "../hooks/FiltersContext";
import { useAnalytics } from "../hooks/useAnalytics";
import { t } from "../i18n";
import { api } from "../services/api";
import type { DatasetCapabilities, Insight, MonthlyPoint, OverviewResponse, ProductRow } from "../types/api";
import { downloadCsv } from "../utils/csv";
import {
  formatCompact,
  formatCurrency,
  formatCurrencyCompact,
  formatDate,
  formatNumber,
  formatPercent,
  plural,
} from "../utils/format";
import { completeMonths, hasPartialMonth, partialMonthNote } from "../utils/monthly";

function productColumns(can: DatasetCapabilities): Column<ProductRow>[] {
  return [
    { id: "rank", header: "#", render: (row) => <span className="text-ink-faint">{row.rank}</span> },
    {
      id: "product",
      header: t("Product"),
      render: (row) => (
        <div className="max-w-72">
          <p className="truncate font-medium">{row.product}</p>
          <p className="text-xs text-ink-faint">{can.category ? row.category : row.product_code}</p>
        </div>
      ),
    },
    { id: "units", header: t("Net units"), align: "right", render: (row) => formatNumber(row.net_units) },
    { id: "revenue", header: t("Net revenue"), align: "right", render: (row) => formatCurrency(row.net_revenue) },
    { id: "share", header: t("Share"), align: "right", render: (row) => formatPercent(row.revenue_share_pct) },
  ];
}

const HIGHLIGHT_IDS = ["best-month", "top-category", "top-region", "cancellation-rate"];

/** Four insights for the overview: the preferred ones when present, otherwise the first available. */
function highlightInsights(insights: Insight[]): Insight[] {
  const preferred = insights.filter((insight) => HIGHLIGHT_IDS.includes(insight.id));
  const others = insights.filter((insight) => !HIGHLIGHT_IDS.includes(insight.id));
  return [...preferred, ...others].slice(0, 4);
}

function performanceItems(
  months: MonthlyPoint[],
  kpi: OverviewResponse | null,
  can: DatasetCapabilities,
  channelLabel: string,
  partialReturnData: boolean,
) {
  const full = completeMonths(months);
  const ranked = full.length ? full : months;
  // Months have different numbers of days, so they are compared per trading day.
  const best = ranked.reduce((a, b) => (b.revenue_per_day > a.revenue_per_day ? b : a));
  const worst = ranked.reduce((a, b) => (b.revenue_per_day < a.revenue_per_day ? b : a));
  const items = [{ label: t("Strongest month"), value: best.label, hint: t("{amount} per day", { amount: formatCurrency(best.revenue_per_day) }) }];
  if (worst.month !== best.month) {
    items.push({ label: t("Weakest month"), value: worst.label, hint: t("{amount} per day", { amount: formatCurrency(worst.revenue_per_day) }) });
  }
  if (!kpi) return items;
  // Each remaining row appears only when the dataset has the column behind it.
  if (can.quantity) items.push({ label: t("Units per order"), value: kpi.avg_units_per_order.toFixed(2), hint: t("average") });
  if (can.channel && kpi.top_channel) {
    items.push({
      label: t("Largest {channel}", { channel: channelLabel.toLowerCase() }),
      value: kpi.top_channel,
      hint: t("{percent} of gross revenue", { percent: formatPercent(kpi.top_channel_revenue_pct) }),
    });
  }
  if (can.returns) {
    items.push({
      label: t("Return rate"),
      value: formatPercent(kpi.recorded_return_rate_pct),
      hint: partialReturnData ? t("where returns are recorded") : t("of gross revenue"),
    });
  }
  if (kpi.business_revenue_pct > 0) {
    items.push({ label: t("Business (B2B) orders"), value: formatPercent(kpi.business_revenue_pct), hint: t("of gross revenue") });
  }
  return items;
}

export function Overview() {
  const overview = useAnalytics(api.overview);
  const monthly = useAnalytics(api.monthlySales);
  const trends = useAnalytics(api.salesTrends);
  const topProducts = useAnalytics((filters, signal) => api.topProducts(filters, { sort_by: "revenue", limit: 10 }, signal));
  const regions = useAnalytics(api.regionSales);
  const distribution = useAnalytics(api.orderValueDistribution);
  const insights = useAnalytics(api.insights);

  const kpi = overview.data;
  const { labels, can, silentChannels, currency } = useDataset();

  return (
    <>
      {overview.error && !kpi ? (
        <div className="rounded-xl border border-line bg-surface">
          <ErrorState title={t("Could not load the headline numbers")} message={overview.error} onRetry={overview.reload} minHeight={140} />
        </div>
      ) : (
        <KpiGrid>
          <KpiCard
            label={t("Total revenue")}
            value={kpi ? formatCurrencyCompact(kpi.total_revenue) : null}
            detail={kpi && (kpi.returns_value < 0 ? t("Net of {amount} returns", { amount: formatCurrencyCompact(-kpi.returns_value) }) : t("No returns in this selection"))}
            icon={<Banknote className="size-4" aria-hidden />}
            loading={overview.loading}
          />
          <KpiCard
            label={t("Total orders")}
            value={kpi ? formatNumber(kpi.total_orders) : null}
            detail={kpi && (can.quantity ? t("{count} units sold", { count: formatNumber(kpi.units_sold) }) : t("{count} order lines", { count: formatNumber(kpi.order_lines) }))}
            icon={<ShoppingCart className="size-4" aria-hidden />}
            loading={overview.loading}
          />
          <KpiCard
            label={t("Average order value")}
            value={kpi ? formatCurrency(kpi.average_order_value) : null}
            detail={kpi && t("Median order {amount}", { amount: formatCurrency(kpi.median_order_value) })}
            icon={<Receipt className="size-4" aria-hidden />}
            loading={overview.loading}
          />
          <KpiCard
            label={t("Total products")}
            value={kpi ? formatNumber(kpi.total_products) : null}
            detail={kpi && (can.category ? t("In {count} categories", { count: formatNumber(kpi.total_categories) }) : t("{count} SKUs", { count: formatNumber(kpi.total_skus) }))}
            icon={<Boxes className="size-4" aria-hidden />}
            loading={overview.loading}
          />
          {/* The fifth card shows cancellations when the data has them, otherwise returns. */}
          {can.cancellations || !can.returns ? (
            <KpiCard
              label={t("Cancellation rate")}
              value={kpi ? formatPercent(kpi.cancellation_rate_pct) : null}
              detail={kpi && t("{count} order lines cancelled", { count: formatNumber(kpi.cancelled_lines) })}
              icon={<PackageX className="size-4" aria-hidden />}
              loading={overview.loading}
            />
          ) : (
            <KpiCard
              label={t("Return rate")}
              value={kpi ? formatPercent(kpi.recorded_return_rate_pct) : null}
              detail={kpi && t("{amount} returned", { amount: formatCurrencyCompact(-kpi.returns_value) })}
              icon={<Undo2 className="size-4" aria-hidden />}
              loading={overview.loading}
            />
          )}
        </KpiGrid>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <DataCard
          className="xl:col-span-2"
          title={t("Daily revenue trend")}
          subtitle={t("Net revenue per day with a 7-day moving average")}
          state={trends}
          isEmpty={(data) => data.daily.length === 0}
          height={300}
        >
          {(data) => (
            <TrendLineChart
              data={data.daily}
              xKey="date"
              series={[
                { key: "net_revenue", name: t("Daily net revenue"), color: chartColors.muted, width: 1 },
                { key: "net_revenue_7d_avg", name: t("7-day average"), color: chartColors.primary },
              ]}
              formatValue={(value) => formatCurrency(value)}
              formatAxis={formatCurrencyCompact}
              formatX={(value) => formatDate(value, "short")}
              tooltipTitle={(label) => formatDate(String(label))}
              minTickGap={48}
              height={300}
            />
          )}
        </DataCard>

        <DataCard
          title={t("Revenue and order performance")}
          subtitle={t("Months are compared per trading day")}
          state={monthly}
          isEmpty={(data) => data.months.length === 0}
          height={300}
        >
          {(data) => <StatList items={performanceItems(data.months, kpi, can, labels.channel, silentChannels.length > 0)} />}
        </DataCard>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <DataCard
          title={t("Monthly revenue")}
          subtitle={
            monthly.data && hasPartialMonth(monthly.data.months)
              ? t("Net revenue after returns. Faded bars are months with fewer than 15 trading days.")
              : t("Net revenue after returns.")
          }
          state={monthly}
          isEmpty={(data) => data.months.length === 0}
        >
          {(data) => (
            <ColumnChart
              data={data.months}
              xKey="label"
              series={[{ key: "net_revenue", name: t("Net revenue") }]}
              formatValue={(value) => formatCurrency(value)}
              formatAxis={formatCurrencyCompact}
              tooltipFooter={(row) => partialMonthNote(row) ?? (row ? t("{count} orders", { count: formatNumber(Number(row.orders)) }) : null)}
              partialKey="is_partial"
            />
          )}
        </DataCard>

        <DataCard
          title={t("Monthly orders")}
          subtitle={t("Distinct orders placed each month")}
          state={monthly}
          isEmpty={(data) => data.months.length === 0}
        >
          {(data) => (
            <ColumnChart
              data={data.months}
              xKey="label"
              series={[{ key: "orders", name: t("Orders") }]}
              formatValue={formatNumber}
              formatAxis={formatCompact}
              tooltipFooter={partialMonthNote}
              partialKey="is_partial"
            />
          )}
        </DataCard>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <DataCard
          className={can.region ? undefined : "xl:col-span-2"}
          title={t("Top 10 products by revenue")}
          subtitle={can.variant ? t("Net revenue per product (all {variants} combined)", { variants: plural(labels.variant) }) : t("Net revenue per product")}
          state={topProducts}
          isEmpty={(data) => data.products.length === 0}
          height={370}
        >
          {(data) => (
            <RankedBarChart
              data={data.products}
              labelKey="product"
              valueKey="net_revenue"
              valueName={t("Net revenue")}
              formatValue={formatCurrencyCompact}
              tooltipFooter={(row) => (row ? t("{units} units · {percent} of net revenue", { units: formatNumber(Number(row.net_units)), percent: formatPercent(Number(row.revenue_share_pct)) }) : null)}
            />
          )}
        </DataCard>

        {can.region && (
          <DataCard
            title={t("Revenue by {region}", { region: labels.region.toLowerCase() })}
            subtitle={t("Top 10 {regions} by net revenue", { regions: plural(labels.region) })}
            state={regions}
            isEmpty={(data) => data.regions.length === 0}
            height={370}
          >
            {(data) => (
              <RankedBarChart
                data={data.regions.slice(0, 10)}
                labelKey="region"
                valueKey="net_revenue"
                valueName={t("Net revenue")}
                formatValue={formatCurrencyCompact}
                labelWidth={130}
                tooltipFooter={(row) => (row ? t("{percent} of net revenue · {count} orders", { percent: formatPercent(Number(row.revenue_share_pct)), count: formatNumber(Number(row.orders)) }) : null)}
              />
            )}
          </DataCard>
        )}
      </div>

      <DataCard
        title={t("Revenue distribution")}
        subtitle={
          distribution.data &&
          t("Number of orders in each order-value band. Median order {median}, mean {mean}.", {
            median: formatCurrency(distribution.data.median_order_value),
            mean: formatCurrency(distribution.data.mean_order_value),
          })
        }
        state={distribution}
        isEmpty={(data) => data.buckets.length === 0}
      >
        {(data) => (
          <ColumnChart
            data={data.buckets}
            xKey="label"
            series={[{ key: "orders", name: t("Orders") }]}
            formatValue={formatNumber}
            formatAxis={formatCompact}
            angledLabels
            height={300}
            tooltipTitle={(label) => t("Orders worth {band}", { band: String(label) })}
            tooltipFooter={(row) =>
              row
                ? t("{orders} of orders · {revenue} of revenue", {
                    orders: formatPercent(Number(row.order_share_pct)),
                    revenue: formatPercent(Number(row.revenue_share_pct)),
                  })
                : null
            }
          />
        )}
      </DataCard>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-5">
        <DataCard
          className="xl:col-span-3"
          title={t("Top-performing products")}
          subtitle={t("Ranked by net revenue")}
          flush
          actions={
            <ExportButton
              disabled={!topProducts.data?.products.length}
              onExport={() =>
                downloadCsv("top-products.csv", topProducts.data?.products ?? [], [
                  { header: t("Rank"), value: (row) => row.rank },
                  { header: t("Product code"), value: (row) => row.product_code },
                  { header: t("Product"), value: (row) => row.product },
                  { header: t("Category"), value: (row) => row.category },
                  { header: t("Net units"), value: (row) => row.net_units },
                  { header: t("Net revenue ({currency})", { currency }), value: (row) => row.net_revenue.toFixed(2) },
                  { header: t("Revenue share (%)"), value: (row) => row.revenue_share_pct.toFixed(2) },
                ])
              }
            />
          }
          state={topProducts}
          isEmpty={(data) => data.products.length === 0}
          height={320}
        >
          {(data) => (
            <DataTable caption={t("Top products by net revenue")} columns={productColumns(can)} rows={data.products} rowKey={(row) => row.product_code} />
          )}
        </DataCard>

        <DataCard
          className="xl:col-span-2"
          title={t("Recent business insights")}
          subtitle={t("Calculated from the current selection")}
          actions={
            <Link to="/insights" className="text-[13px] font-medium text-brand-700 hover:underline">
              {t("View all")}
            </Link>
          }
          state={insights}
          isEmpty={(data) => data.insights.length === 0}
          height={320}
        >
          {(data) => (
            <div className="space-y-3">
              {highlightInsights(data.insights).map((insight) => (
                <InsightCard key={insight.id} insight={insight} />
              ))}
            </div>
          )}
        </DataCard>
      </div>
    </>
  );
}
