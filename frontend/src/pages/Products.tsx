import { useEffect, useState } from "react";

import { Boxes, Layers, Percent, Search, Tag } from "lucide-react";

import { ColumnChart } from "../components/charts/ColumnChart";
import { ContributionCurve } from "../components/charts/ContributionCurve";
import { ProductScatterChart } from "../components/charts/ProductScatterChart";
import { RankedBarChart } from "../components/charts/RankedBarChart";
import { chartColors } from "../components/charts/chartTheme";
import { DataCard } from "../components/dashboard/DataCard";
import { KpiCard, KpiGrid } from "../components/dashboard/KpiCard";
import { SectionHeading } from "../components/dashboard/PageHeader";
import { DataTable, type Column, type SortState } from "../components/tables/DataTable";
import { ExportButton } from "../components/tables/ExportButton";
import { Select } from "../components/ui/Select";
import { useDataset, useFilters } from "../hooks/FiltersContext";
import { useAnalytics } from "../hooks/useAnalytics";
import { useDebouncedValue } from "../hooks/useDebouncedValue";
import { t } from "../i18n";
import { api } from "../services/api";
import type { DatasetCapabilities, ProductRow, ProductSort } from "../types/api";
import { cn } from "../utils/cn";
import { downloadCsv, type CsvColumn } from "../utils/csv";
import {
  formatCompact,
  formatCurrency,
  formatCurrencyCompact,
  formatNumber,
  formatPercent,
  plural,
} from "../utils/format";

const SCATTER_LIMIT = 500;
const EXPORT_LIMIT = 5000;

function tableColumns(can: DatasetCapabilities, variantLabel: string): Column<ProductRow>[] {
  const columns: Column<ProductRow>[] = [
    { id: "rank", header: t("Rank"), render: (row) => <span className="text-ink-faint">{row.rank}</span> },
    {
      id: "product",
      header: t("Product"),
      sortKey: "product",
      render: (row) => (
        <div className="max-w-80">
          <p className="truncate font-medium">{row.product}</p>
          {row.product !== row.product_code && !row.product.endsWith(row.product_code) && (
            <p className="text-xs text-ink-faint">{row.product_code}</p>
          )}
        </div>
      ),
    },
  ];
  if (can.category) columns.push({ id: "category", header: t("Category"), sortKey: "category", render: (row) => row.category });
  columns.push(
    { id: "units", header: t("Net units"), align: "right", sortKey: "quantity", render: (row) => formatNumber(row.net_units) },
    { id: "revenue", header: t("Net revenue"), align: "right", sortKey: "revenue", render: (row) => formatCurrency(row.net_revenue) },
    { id: "share", header: t("Revenue share"), align: "right", render: (row) => formatPercent(row.revenue_share_pct, 2) },
  );
  if (can.returns) {
    columns.push({ id: "returns", header: t("Returns"), align: "right", sortKey: "returns", render: (row) => formatCurrency(row.returns_value) });
  }
  columns.push(
    { id: "price", header: t("Avg unit price"), align: "right", sortKey: "avg_unit_price", render: (row) => formatCurrency(row.avg_unit_price, { decimals: true }) },
    { id: "orders", header: t("Orders"), align: "right", sortKey: "orders", render: (row) => formatNumber(row.orders) },
  );
  if (can.variant) columns.push({ id: "variants", header: plural(variantLabel).replace(/^./, (c) => c.toUpperCase()), align: "right", render: (row) => row.sizes });
  return columns;
}

function csvColumns(currency: string, variantLabel: string): CsvColumn<ProductRow>[] {
  return [
    { header: t("Rank by net revenue"), value: (row) => row.rank },
    { header: t("Product code"), value: (row) => row.product_code },
    { header: t("Product"), value: (row) => row.product },
    { header: t("Category"), value: (row) => row.category },
    { header: t("Units sold"), value: (row) => row.units_sold },
    { header: t("Units returned"), value: (row) => row.units_returned },
    { header: t("Net units"), value: (row) => row.net_units },
    { header: t("Gross revenue ({currency})", { currency }), value: (row) => row.gross_revenue.toFixed(2) },
    { header: t("Returns ({currency})", { currency }), value: (row) => row.returns_value.toFixed(2) },
    { header: t("Net revenue ({currency})", { currency }), value: (row) => row.net_revenue.toFixed(2) },
    { header: t("Revenue share (%)"), value: (row) => row.revenue_share_pct.toFixed(4) },
    { header: t("Average unit price ({currency})", { currency }), value: (row) => row.avg_unit_price?.toFixed(2) ?? "" },
    { header: t("{variants} sold", { variants: plural(variantLabel) }), value: (row) => row.sizes },
    { header: t("Orders"), value: (row) => row.orders },
  ];
}

export function Products() {
  const { params, meta } = useFilters();
  const { labels, can, currency } = useDataset();
  const [sort, setSort] = useState<SortState>({ key: "revenue", order: "desc" });
  const [pageSize, setPageSize] = useState(25);
  const [offset, setOffset] = useState(0);
  const [category, setCategory] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const search = useDebouncedValue(searchInput.trim(), 300);

  // Any change to what is listed sends the table back to its first page.
  useEffect(() => setOffset(0), [params, sort, pageSize, search, category]);

  const overview = useAnalytics(api.overview);
  const topByQuantity = useAnalytics((filters, signal) => api.topProducts(filters, { sort_by: "quantity", limit: 10 }, signal));
  const topByRevenue = useAnalytics((filters, signal) => api.topProducts(filters, { sort_by: "revenue", limit: 10 }, signal));
  const breakdown = useAnalytics(api.categoryBreakdown);
  const scatter = useAnalytics((filters, signal) => api.productPerformance(filters, { limit: SCATTER_LIMIT }, signal));
  const table = useAnalytics(
    (filters, signal) =>
      api.productPerformance(
        filters,
        {
          sort_by: sort.key as ProductSort,
          order: sort.order,
          limit: pageSize,
          offset,
          search: search || undefined,
          category: category || undefined,
        },
        signal,
      ),
    [sort, pageSize, offset, search, category],
  );

  const summary = scatter.data?.summary ?? null;
  const summaryReady = Boolean(scatter.data);
  const totalUnits = overview.data?.net_units ?? 0;

  const exportTable = async () => {
    const all = await api.productPerformance(params, {
      sort_by: sort.key as ProductSort,
      order: sort.order,
      limit: EXPORT_LIMIT,
      search: search || undefined,
      category: category || undefined,
    });
    downloadCsv("product-performance.csv", all.products, csvColumns(currency, labels.variant));
  };

  return (
    <>
      <KpiGrid columns={4}>
        <KpiCard
          label={t("Products sold")}
          value={summaryReady ? formatNumber(summary?.total_products ?? 0) : null}
          detail={summary && t("{amount} net revenue", { amount: formatCurrencyCompact(summary.total_net_revenue) })}
          icon={<Boxes className="size-4" aria-hidden />}
          loading={scatter.loading}
        />
        <KpiCard
          label={t("Revenue from top 20% of products")}
          value={summaryReady ? formatPercent(summary?.top20_revenue_share_pct ?? 0) : null}
          detail={summary && t("{count} products", { count: formatNumber(summary.top20_count) })}
          icon={<Percent className="size-4" aria-hidden />}
          loading={scatter.loading}
        />
        <KpiCard
          label={t("Products behind 80% of revenue")}
          value={summaryReady ? formatNumber(summary?.products_for_80pct_revenue ?? 0) : null}
          detail={summary && t("{share} of the range", { share: formatPercent(summary.products_for_80pct_revenue_share_pct) })}
          icon={<Layers className="size-4" aria-hidden />}
          loading={scatter.loading}
        />
        <KpiCard
          label={t("Average selling price")}
          value={overview.data ? formatCurrency(overview.data.avg_selling_price) : null}
          detail={overview.data && t("Per unit, across {count} SKUs", { count: formatNumber(overview.data.total_skus) })}
          icon={<Tag className="size-4" aria-hidden />}
          loading={overview.loading}
        />
      </KpiGrid>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <DataCard
          title={t("Top 10 products by quantity sold")}
          subtitle={t("Net units per product (sold minus returned)")}
          state={topByQuantity}
          isEmpty={(data) => data.products.length === 0}
          height={370}
        >
          {(data) => (
            <RankedBarChart
              data={data.products}
              labelKey="product"
              valueKey="net_units"
              valueName={t("Net units")}
              formatValue={formatCompact}
              tooltipFooter={(row) => (row ? t("Net revenue {amount}", { amount: formatCurrency(Number(row.net_revenue)) }) : null)}
            />
          )}
        </DataCard>

        <DataCard
          title={t("Top 10 products by revenue")}
          subtitle={can.variant ? t("Net revenue per product (all {variants} combined)", { variants: plural(labels.variant) }) : t("Net revenue per product")}
          state={topByRevenue}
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
              tooltipFooter={(row) => (row ? t("{count} net units", { count: formatNumber(Number(row.net_units)) }) : null)}
            />
          )}
        </DataCard>
      </div>

      {(can.category || can.variant) && (
      <div className={cn("grid grid-cols-1 gap-6", can.category && can.variant && "xl:grid-cols-2")}>
        {can.category && (
        <DataCard
          title={t("Revenue by category")}
          subtitle={t("Net revenue for each product category")}
          state={breakdown}
          isEmpty={(data) => data.categories.length === 0}
          height={320}
        >
          {(data) => (
            <RankedBarChart
              data={data.categories}
              labelKey="category"
              valueKey="net_revenue"
              valueName={t("Net revenue")}
              formatValue={formatCurrencyCompact}
              labelWidth={120}
              tooltipFooter={(row) =>
                row
                  ? t("{share} of net revenue · {count} products · average price {price}", {
                      share: formatPercent(Number(row.revenue_share_pct)),
                      count: formatNumber(Number(row.products)),
                      price: formatCurrency(Number(row.avg_unit_price)),
                    })
                  : null
              }
            />
          )}
        </DataCard>
        )}

        {can.variant && (
        <DataCard
          title={t("Units sold by {variant}", { variant: t(labels.variant).toLowerCase() })}
          subtitle={t("Share of units for each {variant}", { variant: t(labels.variant).toLowerCase() })}
          state={breakdown}
          isEmpty={(data) => data.variants.length === 0}
          height={320}
        >
          {(data) => (
            <ColumnChart
              data={data.variants}
              xKey="variant"
              series={[{ key: "units_share_pct", name: t("Share of units") }]}
              formatValue={(value) => formatPercent(value)}
              formatAxis={(value) => `${value}%`}
              height={320}
              tooltipFooter={(row) => (row ? t("{count} units · {amount} net revenue", { count: formatNumber(Number(row.units_sold)), amount: formatCurrency(Number(row.net_revenue)) }) : null)}
            />
          )}
        </DataCard>
        )}
      </div>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <DataCard
          title={t("Product-wise revenue contribution")}
          subtitle={
            summary
              ? t("Products ranked from best to worst. The top 20% generate {share} of net revenue.", { share: formatPercent(summary.top20_revenue_share_pct) })
              : t("Cumulative share of net revenue as products are added, best first")
          }
          state={scatter}
          isEmpty={(data) => data.contribution_curve.length === 0}
          height={300}
        >
          {(data) => (
            <>
              <ContributionCurve points={data.contribution_curve} height={300} />
              <p className="mt-2 text-center text-xs text-ink-soft">{t("Share of products, ranked by net revenue")}</p>
            </>
          )}
        </DataCard>

        <DataCard
          title={t("Product performance comparison")}
          subtitle={t("Top 8 products: share of total revenue next to share of total units")}
          state={topByRevenue}
          isEmpty={(data) => data.products.length === 0 || totalUnits <= 0}
          height={300}
        >
          {(data) => (
            <ColumnChart
              data={data.products.slice(0, 8).map((product) => ({
                name: product.product,
                revenue_share: product.revenue_share_pct,
                unit_share: (product.net_units / totalUnits) * 100,
              }))}
              xKey="name"
              series={[
                { key: "revenue_share", name: t("Share of revenue"), color: chartColors.primary },
                { key: "unit_share", name: t("Share of units"), color: chartColors.secondary },
              ]}
              formatValue={(value) => formatPercent(value, 2)}
              formatAxis={(value) => `${value}%`}
              angledLabels
              height={320}
            />
          )}
        </DataCard>
      </div>

      <DataCard
        title={t("Product quantity versus revenue")}
        subtitle={t("One dot per product (top {count} by revenue). Dots high above the trend are higher-priced products.", { count: SCATTER_LIMIT })}
        state={scatter}
        isEmpty={(data) => data.products.length === 0}
        height={340}
      >
        {(data) => <ProductScatterChart products={data.products} />}
      </DataCard>

      <SectionHeading
        title={t("Product ranking")}
        description={t("Every product in the selection. Click a column heading to sort; search matches the product name or code.")}
      />
      <DataCard
        title={table.data ? t("{count} products", { count: formatNumber(table.data.total) }) : t("Products")}
        flush
        actions={
          <>
            <label className="relative">
              <span className="sr-only">{t("Search products")}</span>
              <Search className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-ink-faint" aria-hidden />
              <input
                type="search"
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
                placeholder={t("Search products")}
                maxLength={100}
                className="h-8 w-52 rounded-lg border border-line-strong bg-surface pl-8 pr-2 text-[13px] text-ink placeholder:text-ink-faint"
              />
            </label>
            {can.category && (
              <Select label={t("Category")} size="sm" value={category} onChange={(event) => setCategory(event.target.value)}>
                <option value="">{t("All categories")}</option>
                {meta?.categories.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </Select>
            )}
            <Select label={t("Rows per page")} size="sm" value={pageSize} onChange={(event) => setPageSize(Number(event.target.value))}>
              {[10, 25, 50, 100].map((size) => (
                <option key={size} value={size}>
                  {t("{count} rows", { count: size })}
                </option>
              ))}
            </Select>
            <ExportButton disabled={!table.data?.total} onExport={exportTable} />
          </>
        }
        state={table}
        isEmpty={(data) => data.total === 0}
        emptyTitle={search ? t('No products match "{search}"', { search }) : t("No data for this selection")}
        emptyMessage={search ? t("Check the spelling or clear the search.") : undefined}
        height={360}
      >
        {(data) => (
          <DataTable
            caption={t("Product performance")}
            columns={tableColumns(can, labels.variant)}
            rows={data.products}
            rowKey={(row) => row.product_code}
            sort={sort}
            onSortChange={setSort}
            pagination={{ total: data.total, limit: data.limit, offset: data.offset, onChange: setOffset }}
          />
        )}
      </DataCard>
    </>
  );
}
