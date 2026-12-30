import { ColumnChart } from "../components/charts/ColumnChart";
import { RankedBarChart } from "../components/charts/RankedBarChart";
import { TrendLineChart } from "../components/charts/TrendLineChart";
import { chartColors } from "../components/charts/chartTheme";
import { DataCard } from "../components/dashboard/DataCard";
import { SectionHeading } from "../components/dashboard/PageHeader";
import { StatList } from "../components/dashboard/StatList";
import { DataTable, type Column } from "../components/tables/DataTable";
import { ExportButton } from "../components/tables/ExportButton";
import { useDataset } from "../hooks/FiltersContext";
import { useAnalytics } from "../hooks/useAnalytics";
import { t } from "../i18n";
import { api } from "../services/api";
import type { DatasetCapabilities, DayTypePoint, MonthlyPoint, RegionRow } from "../types/api";
import { cn } from "../utils/cn";
import { downloadCsv } from "../utils/csv";
import {
  formatCompact,
  formatCurrency,
  formatCurrencyCompact,
  formatDate,
  formatNumber,
  formatPercent,
  formatSignedPercent,
  plural,
} from "../utils/format";
import { hasPartialMonth, partialMonthNote } from "../utils/monthly";

function monthColumns(can: DatasetCapabilities): Column<MonthlyPoint>[] {
  const columns: Column<MonthlyPoint>[] = [
    {
      id: "month",
      header: t("Month"),
      render: (row) => (
        <span className="font-medium">
          {row.label}
          {row.is_partial && <span className="ml-1.5 text-xs font-normal text-ink-faint">{t("partial")}</span>}
        </span>
      ),
    },
    { id: "net", header: t("Net revenue"), align: "right", render: (row) => formatCurrency(row.net_revenue) },
    { id: "growth", header: t("Change"), align: "right", render: (row) => formatSignedPercent(row.net_revenue_growth_pct) },
    { id: "perDay", header: t("Revenue per day"), align: "right", render: (row) => formatCurrency(row.revenue_per_day) },
    { id: "orders", header: t("Orders"), align: "right", render: (row) => formatNumber(row.orders) },
    { id: "aov", header: t("Avg order value"), align: "right", render: (row) => formatCurrency(row.average_order_value) },
    { id: "median", header: t("Median order"), align: "right", render: (row) => formatCurrency(row.median_order_value) },
  ];
  if (can.cancellations) {
    columns.push({ id: "cancelled", header: t("Cancellation rate"), align: "right", render: (row) => formatPercent(row.cancellation_rate_pct) });
  }
  columns.push({ id: "days", header: t("Trading days"), align: "right", render: (row) => row.trading_days });
  return columns;
}

function regionColumns(can: DatasetCapabilities, regionLabel: string): Column<RegionRow>[] {
  const columns: Column<RegionRow>[] = [
    { id: "region", header: t(regionLabel), render: (row) => <span className="font-medium">{row.region}</span> },
    { id: "net", header: t("Net revenue"), align: "right", render: (row) => formatCurrency(row.net_revenue) },
    { id: "share", header: t("Share"), align: "right", render: (row) => formatPercent(row.revenue_share_pct) },
    { id: "orders", header: t("Orders"), align: "right", render: (row) => formatNumber(row.orders) },
    { id: "aov", header: t("Avg order value"), align: "right", render: (row) => formatCurrency(row.average_order_value) },
  ];
  if (can.city) columns.push({ id: "cities", header: t("Cities"), align: "right", render: (row) => formatNumber(row.cities) });
  if (can.cancellations) {
    columns.push({ id: "cancelled", header: t("Cancellation rate"), align: "right", render: (row) => formatPercent(row.cancellation_rate_pct) });
  }
  return columns;
}

function dayTypeItems(row: DayTypePoint) {
  return [
    { label: t("Share of revenue"), value: formatPercent(row.revenue_share_pct) },
    { label: t("Revenue per trading day"), value: formatCurrency(row.revenue_per_trading_day) },
    { label: t("Orders per trading day"), value: formatNumber(Math.round(row.orders_per_trading_day)) },
    { label: t("Average order value"), value: formatCurrency(row.average_order_value) },
    { label: t("Trading days"), value: formatNumber(row.trading_days) },
  ];
}

export function Sales() {
  const monthly = useAnalytics(api.monthlySales);
  const trends = useAnalytics(api.salesTrends);
  const regions = useAnalytics(api.regionSales);
  const { labels, can, currency } = useDataset();
  const regionWord = labels.region.toLowerCase();

  const partial = Boolean(monthly.data && hasPartialMonth(monthly.data.months));

  return (
    <>
      <DataCard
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

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <DataCard
          title={t("Monthly revenue")}
          subtitle={
            partial
              ? t("Gross sales and net revenue after returned orders. Hollow markers are partial months.")
              : t("Gross sales and net revenue after returned orders.")
          }
          state={monthly}
          isEmpty={(data) => data.months.length === 0}
        >
          {(data) => (
            <TrendLineChart
              data={data.months}
              xKey="label"
              series={[
                { key: "gross_revenue", name: t("Gross revenue"), color: chartColors.muted, dots: true },
                { key: "net_revenue", name: t("Net revenue"), color: chartColors.primary, dots: true },
              ]}
              formatValue={(value) => formatCurrency(value)}
              formatAxis={formatCurrencyCompact}
              tooltipFooter={partialMonthNote}
              partialKey="is_partial"
            />
          )}
        </DataCard>

        <DataCard
          title={t("Monthly order count")}
          subtitle={partial ? t("Distinct orders placed each month. Faded bars are partial months.") : t("Distinct orders placed each month.")}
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
              height={302}
            />
          )}
        </DataCard>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <DataCard
          title={t("Monthly average order value")}
          subtitle={t("Mean and median order value. A wide gap means a few large orders lift the mean.")}
          state={monthly}
          isEmpty={(data) => data.months.length === 0}
        >
          {(data) => (
            <TrendLineChart
              data={data.months}
              xKey="label"
              series={[
                { key: "average_order_value", name: t("Mean order value"), color: chartColors.primary, dots: true },
                { key: "median_order_value", name: t("Median order value"), color: chartColors.secondary, dots: true },
              ]}
              formatValue={(value) => formatCurrency(value)}
              formatAxis={formatCurrencyCompact}
              tooltipFooter={partialMonthNote}
              partialKey="is_partial"
            />
          )}
        </DataCard>

        <DataCard
          title={t("Revenue by day of the week")}
          subtitle={t("Average gross revenue per trading day")}
          state={trends}
          isEmpty={(data) => data.weekday.every((row) => row.trading_days === 0)}
        >
          {(data) => (
            <ColumnChart
              data={data.weekday.filter((row) => row.trading_days > 0).map((row) => ({ ...row, day: t(row.day) }))}
              xKey="day"
              series={[{ key: "revenue_per_trading_day", name: t("Revenue per trading day") }]}
              formatValue={formatCurrencyCompact}
              formatAxis={formatCurrencyCompact}
              showLabels
              tooltipFooter={(row) => (row ? t("{days} trading days · {count} orders", { days: formatNumber(Number(row.trading_days)), count: formatNumber(Number(row.orders)) }) : null)}
            />
          )}
        </DataCard>
      </div>

      <DataCard
        title={t("Weekday versus weekend")}
        subtitle={t("Compared per trading day, because there are more weekdays than weekend days")}
        state={trends}
        isEmpty={(data) => data.day_type.length === 0}
        height={200}
      >
        {(data) => (
          <div className="grid grid-cols-1 gap-x-10 gap-y-6 md:grid-cols-2">
            {data.day_type.map((row) => (
              <div key={row.day_type}>
                <p className="mb-2 text-sm font-semibold text-ink">
                  {t(row.day_type)} <span className="font-normal text-ink-soft">{t("· {amount} gross", { amount: formatCurrency(row.gross_revenue) })}</span>
                </p>
                <StatList items={dayTypeItems(row)} />
              </div>
            ))}
            {data.day_type.length === 1 && (
              <p className="self-center text-[13px] text-ink-soft">{t("There are no orders on the other day type in this selection.")}</p>
            )}
          </div>
        )}
      </DataCard>

      {can.region && (
        <SectionHeading
          title={t("Where orders come from")}
          description={can.city ? t("Revenue by {region} and city.", { region: regionWord }) : t("Revenue by {region}.", { region: regionWord })}
        />
      )}

      {can.region && (
      <div className={cn("grid grid-cols-1 gap-6", can.city && "xl:grid-cols-2")}>
        <DataCard
          title={t("Revenue by {region}", { region: regionWord })}
          subtitle={t("Top 12 {regions} by net revenue", { regions: plural(labels.region) })}
          state={regions}
          isEmpty={(data) => data.regions.length === 0}
          height={440}
        >
          {(data) => (
            <RankedBarChart
              data={data.regions.slice(0, 12)}
              labelKey="region"
              valueKey="net_revenue"
              valueName={t("Net revenue")}
              formatValue={formatCurrencyCompact}
              labelWidth={130}
              tooltipFooter={(row) => (row ? t("{percent} of net revenue · {count} orders", { percent: formatPercent(Number(row.revenue_share_pct)), count: formatNumber(Number(row.orders)) }) : null)}
            />
          )}
        </DataCard>

        {can.city && (
        <DataCard
          title={t("Top cities")}
          subtitle={t("Top 12 cities by net revenue. City names are typed by buyers, so spellings vary.")}
          state={regions}
          isEmpty={(data) => data.cities.length === 0}
          height={440}
        >
          {(data) => (
            <RankedBarChart
              data={data.cities.slice(0, 12).map((row) => ({ ...row, label: `${row.city}, ${row.region}` }))}
              labelKey="label"
              valueKey="net_revenue"
              valueName={t("Net revenue")}
              formatValue={formatCurrencyCompact}
              tooltipFooter={(row) => (row ? t("{percent} of net revenue · {count} orders", { percent: formatPercent(Number(row.revenue_share_pct)), count: formatNumber(Number(row.orders)) }) : null)}
            />
          )}
        </DataCard>
        )}
      </div>
      )}

      <SectionHeading title={t("Detail tables")} description={t("The figures behind the charts, with CSV export.")} />

      <DataCard
        title={t("Monthly performance")}
        subtitle={t("Change is blank next to a partial month, because the periods are not comparable")}
        flush
        actions={
          <ExportButton
            disabled={!monthly.data?.months.length}
            onExport={() =>
              downloadCsv("monthly-sales.csv", monthly.data?.months ?? [], [
                { header: t("Month"), value: (row) => row.month },
                { header: t("Gross revenue ({currency})", { currency }), value: (row) => row.gross_revenue.toFixed(2) },
                { header: t("Returns ({currency})", { currency }), value: (row) => row.returns_value.toFixed(2) },
                { header: t("Net revenue ({currency})", { currency }), value: (row) => row.net_revenue.toFixed(2) },
                { header: t("Net revenue per day ({currency})", { currency }), value: (row) => row.revenue_per_day.toFixed(2) },
                { header: t("Orders"), value: (row) => row.orders },
                { header: t("Average order value ({currency})", { currency }), value: (row) => row.average_order_value.toFixed(2) },
                { header: t("Median order value ({currency})", { currency }), value: (row) => row.median_order_value.toFixed(2) },
                { header: t("Cancellation rate (%)"), value: (row) => row.cancellation_rate_pct?.toFixed(2) ?? "" },
                { header: t("Trading days"), value: (row) => row.trading_days },
              ])
            }
          />
        }
        state={monthly}
        isEmpty={(data) => data.months.length === 0}
      >
        {(data) => <DataTable caption={t("Monthly performance")} columns={monthColumns(can)} rows={data.months} rowKey={(row) => row.month} />}
      </DataCard>

      {can.region && (
      <DataCard
        title={t("Performance by {region}", { region: regionWord })}
        subtitle={regions.data ? t("{count} {regions}", { count: regions.data.regions.length, regions: plural(labels.region) }) : undefined}
        flush
        actions={
          <ExportButton
            disabled={!regions.data?.regions.length}
            onExport={() =>
              downloadCsv("sales-by-region.csv", regions.data?.regions ?? [], [
                { header: t(labels.region), value: (row) => row.region },
                { header: t("Gross revenue ({currency})", { currency }), value: (row) => row.gross_revenue.toFixed(2) },
                { header: t("Net revenue ({currency})", { currency }), value: (row) => row.net_revenue.toFixed(2) },
                { header: t("Revenue share (%)"), value: (row) => row.revenue_share_pct.toFixed(2) },
                { header: t("Orders"), value: (row) => row.orders },
                { header: t("Average order value ({currency})", { currency }), value: (row) => row.average_order_value.toFixed(2) },
                { header: t("Cities"), value: (row) => row.cities },
                { header: t("Cancellation rate (%)"), value: (row) => row.cancellation_rate_pct?.toFixed(2) ?? "" },
              ])
            }
          />
        }
        state={regions}
        isEmpty={(data) => data.regions.length === 0}
      >
        {(data) => (
          <div className="max-h-[420px] overflow-y-auto">
            <DataTable caption={t("Sales by {region}", { region: regionWord })} columns={regionColumns(can, labels.region)} rows={data.regions} rowKey={(row) => row.region} />
          </div>
        )}
      </DataCard>
      )}
    </>
  );
}
