import { CartesianGrid, ResponsiveContainer, Scatter, ScatterChart, Tooltip, XAxis, YAxis } from "recharts";

import type { ProductRow } from "../../types/api";
import { t } from "../../i18n";
import { formatCompact, formatCurrency, formatCurrencyCompact, formatNumber } from "../../utils/format";
import { axisTick, chartColors, valueAxisWidth } from "./chartTheme";

interface ScatterTooltipProps {
  active?: boolean;
  payload?: readonly { payload?: ProductRow }[];
}

function ScatterTooltip({ active, payload }: ScatterTooltipProps) {
  const product = payload?.[0]?.payload;
  if (!active || !product) return null;
  return (
    <div className="max-w-64 rounded-lg border border-line bg-surface px-3 py-2 shadow-lg">
      <p className="text-xs font-semibold text-ink">{product.product}</p>
      <p className="text-xs text-ink-faint">{product.category}</p>
      <dl className="mt-1.5 space-y-1 text-xs">
        <div className="flex justify-between gap-4">
          <dt className="text-ink-soft">{t("Net units")}</dt>
          <dd className="tabular font-semibold text-ink">{formatNumber(product.net_units)}</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-ink-soft">{t("Net revenue")}</dt>
          <dd className="tabular font-semibold text-ink">{formatCurrency(product.net_revenue)}</dd>
        </div>
        <div className="flex justify-between gap-4">
          <dt className="text-ink-soft">{t("Average unit price")}</dt>
          <dd className="tabular font-semibold text-ink">{formatCurrency(product.avg_unit_price, { decimals: true })}</dd>
        </div>
      </dl>
    </div>
  );
}

const LOG_STEPS = [1, 2, 5];

/** Round tick values (1, 2, 5, 10, 20, 50 ...) that fall inside the data range. */
function logTicks(values: number[]): number[] | undefined {
  if (!values.length) return undefined;
  const low = Math.min(...values);
  const high = Math.max(...values);
  const ticks: number[] = [];
  for (let power = Math.floor(Math.log10(low)); power <= Math.ceil(Math.log10(high)); power += 1) {
    for (const step of LOG_STEPS) {
      const tick = step * 10 ** power;
      if (tick >= low && tick <= high) ticks.push(tick);
    }
  }
  return ticks.length >= 2 ? ticks : undefined;
}

/**
 * Units sold against revenue, one dot per product, on logarithmic axes
 * (both measures span several orders of magnitude). Products far to the
 * right but low down sell many units for little money.
 */
export function ProductScatterChart({ products, height = 340 }: { products: ProductRow[]; height?: number }) {
  // A log scale cannot show zero or negative values.
  const plottable = products.filter((product) => product.net_units > 0 && product.net_revenue > 0);
  const quantities = plottable.map((product) => product.net_units);
  const revenues = plottable.map((product) => product.net_revenue);

  return (
    <ResponsiveContainer width="100%" height={height}>
      <ScatterChart margin={{ top: 8, right: 16, bottom: 20, left: 4 }}>
        <CartesianGrid stroke={chartColors.grid} />
        <XAxis
          type="number"
          dataKey="net_units"
          name={t("Net units")}
          scale="log"
          domain={["dataMin", "dataMax"]}
          ticks={logTicks(quantities)}
          tick={axisTick}
          tickLine={false}
          axisLine={{ stroke: chartColors.axis }}
          tickFormatter={(value: number) => formatCompact(value)}
          label={{ value: t("Net units sold (log scale)"), position: "insideBottom", offset: -12, fill: chartColors.inkSoft, fontSize: 12 }}
        />
        <YAxis
          type="number"
          dataKey="net_revenue"
          name={t("Net revenue")}
          scale="log"
          domain={["dataMin", "dataMax"]}
          ticks={logTicks(revenues)}
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          width={valueAxisWidth}
          tickFormatter={(value: number) => formatCurrencyCompact(value)}
        />
        <Tooltip cursor={{ stroke: chartColors.axis }} content={(props) => <ScatterTooltip {...(props as ScatterTooltipProps)} />} />
        <Scatter
          data={plottable}
          fill={chartColors.primary}
          fillOpacity={0.55}
          stroke="#ffffff"
          strokeWidth={1}
          isAnimationActive={false}
        />
      </ScatterChart>
    </ResponsiveContainer>
  );
}
