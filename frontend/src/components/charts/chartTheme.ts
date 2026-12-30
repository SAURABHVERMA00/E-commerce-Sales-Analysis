import { lang } from "../../i18n";

/** Colours and shared settings for every chart. One colour per data series;
 *  a second colour appears only when there is a second series. */
export const chartColors = {
  primary: "#257de0",
  secondary: "#f47230",
  muted: "#b8bec9",
  grid: "#e9ebef",
  axis: "#c9ced6",
  ink: "#111827",
  inkSoft: "#5b6472",
} as const;

export const axisTick = { fill: chartColors.inkSoft, fontSize: 12 } as const;

/** Room for value labels. Hindi units are whole words ("करोड़", "हज़ार"), so they need more than "Cr" or "K". */
export const valueAxisWidth = lang === "hi" ? 80 : 56;
export const valueLabelRoom = lang === "hi" ? 88 : 56;

export const chartMargin = { top: 8, right: 12, bottom: 0, left: 0 } as const;

// One hue, light to dark, for magnitude (heatmaps).
const SEQUENTIAL_BLUES = ["#eef5fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#1b64be", "#0e3d7e"];

function hexToRgb(hex: string): [number, number, number] {
  const value = Number.parseInt(hex.slice(1), 16);
  return [(value >> 16) & 255, (value >> 8) & 255, value & 255];
}

/** Map a value between 0 and 1 onto the blue ramp. */
export function sequentialColor(ratio: number): string {
  const clamped = Math.min(1, Math.max(0, ratio));
  const position = clamped * (SEQUENTIAL_BLUES.length - 1);
  const lowerIndex = Math.floor(position);
  const upperIndex = Math.min(SEQUENTIAL_BLUES.length - 1, lowerIndex + 1);
  const mix = position - lowerIndex;
  const lower = hexToRgb(SEQUENTIAL_BLUES[lowerIndex]);
  const upper = hexToRgb(SEQUENTIAL_BLUES[upperIndex]);
  const [r, g, b] = lower.map((channel, index) => Math.round(channel + (upper[index] - channel) * mix));
  return `rgb(${r} ${g} ${b})`;
}

/** Dark cells need light text and the other way round. */
export function textColorOn(ratio: number): string {
  return ratio > 0.55 ? "#ffffff" : chartColors.ink;
}
