import { Area, AreaChart, CartesianGrid, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import type { ContributionPoint } from "../../types/api";
import { t } from "../../i18n";
import { formatPercent } from "../../utils/format";
import { ChartTooltip, type ChartTooltipProps } from "./ChartTooltip";
import { axisTick, chartColors, chartMargin } from "./chartTheme";

/**
 * Cumulative revenue curve: products ranked from best to worst on the x-axis,
 * running share of revenue on the y-axis. The steeper the start, the more
 * revenue depends on a few products.
 */
export function ContributionCurve({ points, height = 280 }: { points: ContributionPoint[]; height?: number }) {
  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={points} margin={chartMargin}>
        <CartesianGrid stroke={chartColors.grid} vertical={false} />
        <XAxis
          type="number"
          dataKey="product_pct"
          domain={[0, 100]}
          ticks={[0, 20, 40, 60, 80, 100]}
          tick={axisTick}
          tickLine={false}
          axisLine={{ stroke: chartColors.axis }}
          tickFormatter={(value: number) => `${value}%`}
          tickMargin={8}
        />
        <YAxis
          domain={[0, 100]}
          ticks={[0, 20, 40, 60, 80, 100]}
          tick={axisTick}
          tickLine={false}
          axisLine={false}
          width={48}
          tickFormatter={(value: number) => `${value}%`}
        />
        <ReferenceLine x={20} stroke={chartColors.axis} />
        <ReferenceLine y={80} stroke={chartColors.axis} />
        <Tooltip
          cursor={{ stroke: chartColors.axis, strokeWidth: 1 }}
          content={(props) => (
            <ChartTooltip
              {...(props as unknown as ChartTooltipProps)}
              title={(label) => t("Top {percent} of products", { percent: formatPercent(Number(label)) })}
              formatValue={(value) => formatPercent(value)}
            />
          )}
        />
        <Area
          type="monotone"
          dataKey="revenue_pct"
          name={t("Cumulative revenue")}
          stroke={chartColors.primary}
          strokeWidth={2}
          fill={chartColors.primary}
          fillOpacity={0.1}
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
