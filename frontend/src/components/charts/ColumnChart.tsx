import { Bar, BarChart, CartesianGrid, Cell, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { ChartLegend } from "./ChartLegend";
import { useMediaQuery } from "../../hooks/useMediaQuery";
import { ChartTooltip, type ChartTooltipProps } from "./ChartTooltip";
import { axisTick, chartColors, chartMargin, valueAxisWidth } from "./chartTheme";

export interface ColumnSeries {
  key: string;
  name: string;
  color?: string;
}

interface ColumnChartProps<T extends object> {
  data: T[];
  xKey: keyof T & string;
  series: ColumnSeries[];
  formatValue: (value: number) => string;
  formatAxis?: (value: number) => string;
  tooltipTitle?: ChartTooltipProps["title"];
  tooltipFooter?: ChartTooltipProps["footer"];
  /** Write the value above each bar. Only sensible for a handful of bars. */
  showLabels?: boolean;
  height?: number;
  /** Rotate x labels when categories are long (e.g. order-value bands). */
  angledLabels?: boolean;
  yDomain?: [number, number | "auto"];
  /** Rows where this key is true are drawn faded (incomplete periods). */
  partialKey?: keyof T & string;
}

/** Vertical bars for comparing separate categories (months, hours, bands). */
export function ColumnChart<T extends object>({
  data,
  xKey,
  series,
  formatValue,
  formatAxis = formatValue,
  tooltipTitle,
  tooltipFooter,
  showLabels = false,
  height = 280,
  angledLabels: alwaysAngled = false,
  yDomain = [0, "auto"],
  partialKey,
}: ColumnChartProps<T>) {
  // On a phone, five to eight category names no longer fit side by side.
  const compact = useMediaQuery("(max-width: 639px)");
  const angledLabels = alwaysAngled || (compact && data.length > 4 && data.length <= 8);

  return (
    <div>
      {series.length > 1 && (
        <ChartLegend
          items={series.map((item) => ({ name: item.name, color: item.color ?? chartColors.primary, shape: "square" }))}
        />
      )}
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={data} margin={{ ...chartMargin, top: showLabels ? 20 : 8, left: angledLabels ? 16 : 0 }} barGap={2} barCategoryGap="22%">
          <CartesianGrid stroke={chartColors.grid} vertical={false} />
          <XAxis
            dataKey={xKey as string}
            tick={axisTick}
            tickLine={false}
            axisLine={{ stroke: chartColors.axis }}
            tickMargin={8}
            interval={angledLabels || data.length <= 8 ? 0 : "preserveStartEnd"}
            angle={angledLabels ? -35 : 0}
            textAnchor={angledLabels ? "end" : "middle"}
            height={angledLabels ? 76 : 30}
            minTickGap={angledLabels ? 0 : 12}
          />
          <YAxis
            tick={axisTick}
            tickLine={false}
            axisLine={false}
            tickFormatter={formatAxis}
            width={valueAxisWidth}
            domain={yDomain}
          />
          <Tooltip
            cursor={{ fill: "rgb(17 24 39 / 0.04)" }}
            content={(props) => (
              <ChartTooltip
                {...(props as unknown as ChartTooltipProps)}
                title={tooltipTitle}
                footer={tooltipFooter}
                formatValue={formatValue}
              />
            )}
          />
          {series.map((item) => (
            <Bar
              key={item.key}
              dataKey={item.key}
              name={item.name}
              fill={item.color ?? chartColors.primary}
              radius={[4, 4, 0, 0]}
              maxBarSize={44}
              isAnimationActive={false}
            >
              {partialKey &&
                data.map((row, index) => (
                  <Cell key={index} fillOpacity={(row as Record<string, unknown>)[partialKey] ? 0.4 : 1} />
                ))}
              {showLabels && (
                <LabelList
                  dataKey={item.key}
                  position="top"
                  formatter={(value: unknown) => (typeof value === "number" ? formatValue(value) : "")}
                  style={{ fill: chartColors.ink, fontSize: 11, fontWeight: 500 }}
                />
              )}
            </Bar>
          ))}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
