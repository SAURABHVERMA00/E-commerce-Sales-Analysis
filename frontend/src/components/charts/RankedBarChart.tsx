import { Bar, BarChart, CartesianGrid, LabelList, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { useMediaQuery } from "../../hooks/useMediaQuery";
import { truncate } from "../../utils/format";
import { ChartTooltip, type ChartTooltipProps } from "./ChartTooltip";
import { axisTick, chartColors, valueLabelRoom } from "./chartTheme";

interface RankedBarChartProps<T extends object> {
  data: T[];
  labelKey: keyof T & string;
  valueKey: keyof T & string;
  valueName: string;
  formatValue: (value: number) => string;
  formatAxis?: (value: number) => string;
  tooltipFooter?: ChartTooltipProps["footer"];
  labelWidth?: number;
  rowHeight?: number;
}

const ROW_HEIGHT = 34;

interface TickProps {
  x?: number | string;
  y?: number | string;
  payload?: { value?: unknown };
}

/**
 * Horizontal bars, largest first. Used for rankings because long names
 * (products, states) stay readable without rotating the text.
 */
export function RankedBarChart<T extends object>({
  data,
  labelKey,
  valueKey,
  valueName,
  formatValue,
  formatAxis = formatValue,
  tooltipFooter,
  labelWidth: wideLabelWidth = 190,
  rowHeight = ROW_HEIGHT,
}: RankedBarChartProps<T>) {
  // On a phone the label column would otherwise leave no room for the bars.
  const compact = useMediaQuery("(max-width: 639px)");
  const labelWidth = compact ? Math.min(wideLabelWidth, 118) : wideLabelWidth;
  // Roughly 6.9px per character at 12px text.
  const maxCharacters = Math.floor((labelWidth - 8) / 6.9);

  return (
    <ResponsiveContainer width="100%" height={data.length * rowHeight + 34}>
      <BarChart data={data} layout="vertical" margin={{ top: 0, right: valueLabelRoom, bottom: 0, left: 0 }} barCategoryGap="26%">
        <CartesianGrid stroke={chartColors.grid} horizontal={false} />
        <XAxis
          type="number"
          tick={axisTick}
          tickLine={false}
          axisLine={{ stroke: chartColors.axis }}
          tickFormatter={formatAxis}
          domain={[0, "auto"]}
          allowDecimals={false}
          tickCount={compact ? 3 : 5}
        />
        <YAxis
          type="category"
          dataKey={labelKey as string}
          tickLine={false}
          axisLine={false}
          width={labelWidth}
          interval={0}
          // A custom tick keeps each name on one line; the full name is in the tooltip.
          tick={(props: TickProps) => (
            <text x={Number(props.x)} y={Number(props.y)} dy={4} textAnchor="end" fill={axisTick.fill} fontSize={axisTick.fontSize}>
              <title>{String(props.payload?.value ?? "")}</title>
              {truncate(String(props.payload?.value ?? ""), maxCharacters)}
            </text>
          )}
        />
        <Tooltip
          cursor={{ fill: "rgb(17 24 39 / 0.04)" }}
          content={(props) => (
            <ChartTooltip {...(props as unknown as ChartTooltipProps)} footer={tooltipFooter} formatValue={formatValue} />
          )}
        />
        <Bar
          dataKey={valueKey as string}
          name={valueName}
          fill={chartColors.primary}
          radius={[0, 4, 4, 0]}
          maxBarSize={22}
          isAnimationActive={false}
        >
          <LabelList
            dataKey={valueKey as string}
            position="right"
            formatter={(value: unknown) => (typeof value === "number" ? formatValue(value) : "")}
            style={{ fill: chartColors.ink, fontSize: 12, fontWeight: 500 }}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
