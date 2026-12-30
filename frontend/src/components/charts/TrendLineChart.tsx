import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { ChartLegend } from "./ChartLegend";
import { ChartTooltip, type ChartTooltipProps } from "./ChartTooltip";
import { axisTick, chartColors, chartMargin, valueAxisWidth } from "./chartTheme";

export interface LineSeries {
  key: string;
  name: string;
  color: string;
  /** Draw a marker on every point (use for short series such as months). */
  dots?: boolean;
  width?: number;
}

interface TrendLineChartProps<T extends object> {
  data: T[];
  xKey: keyof T & string;
  series: LineSeries[];
  formatValue: (value: number) => string;
  formatAxis?: (value: number) => string;
  formatX?: (value: string) => string;
  tooltipTitle?: ChartTooltipProps["title"];
  tooltipFooter?: ChartTooltipProps["footer"];
  /** Rows where this key is true get a hollow marker (incomplete periods). */
  partialKey?: keyof T & string;
  height?: number;
  minTickGap?: number;
}

interface DotProps {
  cx?: number;
  cy?: number;
  index?: number;
  payload?: Record<string, unknown>;
}

export function TrendLineChart<T extends object>({
  data,
  xKey,
  series,
  formatValue,
  formatAxis = formatValue,
  formatX,
  tooltipTitle,
  tooltipFooter,
  partialKey,
  height = 280,
  minTickGap = 24,
}: TrendLineChartProps<T>) {
  const renderDot = (color: string) => (props: DotProps) => {
    const { cx, cy, index, payload } = props;
    if (cx === undefined || cy === undefined) return <g key={index} />;
    const isPartial = partialKey ? Boolean(payload?.[partialKey]) : false;
    return (
      <circle
        key={index}
        cx={cx}
        cy={cy}
        r={4}
        fill={isPartial ? "#ffffff" : color}
        stroke={isPartial ? color : "#ffffff"}
        strokeWidth={2}
      />
    );
  };

  return (
    <div>
      {series.length > 1 && <ChartLegend items={series.map((item) => ({ name: item.name, color: item.color }))} />}
      <ResponsiveContainer width="100%" height={height}>
        <LineChart data={data} margin={chartMargin}>
          <CartesianGrid stroke={chartColors.grid} vertical={false} />
          <XAxis
            dataKey={xKey as string}
            tick={axisTick}
            tickLine={false}
            axisLine={{ stroke: chartColors.axis }}
            tickFormatter={formatX}
            minTickGap={minTickGap}
            tickMargin={8}
          />
          <YAxis
            tick={axisTick}
            tickLine={false}
            axisLine={false}
            tickFormatter={formatAxis}
            width={valueAxisWidth}
            domain={[0, "auto"]}
          />
          <Tooltip
            cursor={{ stroke: chartColors.axis, strokeWidth: 1 }}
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
            <Line
              key={item.key}
              type="linear"
              dataKey={item.key}
              name={item.name}
              stroke={item.color}
              strokeWidth={item.width ?? 2}
              dot={item.dots ? renderDot(item.color) : false}
              activeDot={{ r: 5, strokeWidth: 2, stroke: "#ffffff" }}
              isAnimationActive={false}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
