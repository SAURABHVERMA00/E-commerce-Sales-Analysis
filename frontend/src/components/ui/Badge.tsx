import type { ReactNode } from "react";

import { cn } from "../../utils/cn";

type Tone = "neutral" | "brand" | "positive" | "warning" | "negative";

const tones: Record<Tone, string> = {
  neutral: "bg-canvas text-ink-soft border-line",
  brand: "bg-brand-50 text-brand-700 border-brand-100",
  positive: "bg-emerald-50 text-emerald-800 border-emerald-100",
  warning: "bg-amber-50 text-amber-800 border-amber-100",
  negative: "bg-rose-50 text-rose-800 border-rose-100",
};

export function Badge({ tone = "neutral", children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span className={cn("inline-flex items-center rounded-md border px-1.5 py-0.5 text-xs font-medium", tones[tone])}>
      {children}
    </span>
  );
}
