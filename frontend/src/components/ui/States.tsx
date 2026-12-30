import type { ReactNode } from "react";

import { CircleAlert, Inbox, RotateCw } from "lucide-react";

import { t } from "../../i18n";
import { cn } from "../../utils/cn";
import { Button } from "./Button";

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-md bg-slate-200/70", className)} aria-hidden />;
}

const SKELETON_BARS = [38, 62, 45, 78, 55, 90, 68, 48, 72, 58, 84, 64];

/** Placeholder with the same footprint as a chart, so the layout does not jump. */
export function ChartSkeleton({ height }: { height: number }) {
  return (
    <div className="flex items-end gap-2" style={{ height }} role="status" aria-label={t("Loading")}>
      {SKELETON_BARS.map((size, index) => (
        <div key={index} className="flex-1" style={{ height: `${size}%` }}>
          <Skeleton className="h-full w-full rounded-b-none" />
        </div>
      ))}
    </div>
  );
}

interface StateProps {
  title: string;
  message?: ReactNode;
  minHeight?: number;
}

export function EmptyState({ title, message, minHeight = 200 }: StateProps) {
  return (
    <div className="flex flex-col items-center justify-center px-6 text-center" style={{ minHeight }}>
      <div className="flex size-10 items-center justify-center rounded-full bg-canvas text-ink-faint">
        <Inbox className="size-5" aria-hidden />
      </div>
      <p className="mt-3 text-sm font-medium text-ink">{title}</p>
      {message && <p className="mt-1 max-w-sm text-[13px] leading-5 text-ink-soft">{message}</p>}
    </div>
  );
}

export function ErrorState({ title, message, minHeight = 200, onRetry }: StateProps & { onRetry?: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 text-center" style={{ minHeight }} role="alert">
      <div className="flex size-10 items-center justify-center rounded-full bg-rose-50 text-negative">
        <CircleAlert className="size-5" aria-hidden />
      </div>
      <p className="mt-3 text-sm font-medium text-ink">{title}</p>
      {message && <p className="mt-1 max-w-md text-[13px] leading-5 text-ink-soft">{message}</p>}
      {onRetry && (
        <Button size="sm" className="mt-3" onClick={onRetry} icon={<RotateCw className="size-3.5" aria-hidden />}>
          {t("Try again")}
        </Button>
      )}
    </div>
  );
}
