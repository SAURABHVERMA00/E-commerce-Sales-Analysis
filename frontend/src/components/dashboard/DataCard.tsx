import type { ReactNode } from "react";

import type { ApiState } from "../../hooks/useApi";
import { t } from "../../i18n";
import { cn } from "../../utils/cn";
import { Card, CardHeader } from "../ui/Card";
import { ChartSkeleton, EmptyState, ErrorState } from "../ui/States";

interface DataCardProps<T> {
  title: string;
  subtitle?: ReactNode;
  actions?: ReactNode;
  state: ApiState<T>;
  /** Return true when the response holds nothing to show. */
  isEmpty?: (data: T) => boolean;
  emptyTitle?: string;
  emptyMessage?: ReactNode;
  /** Height reserved while loading, so the page does not jump. */
  height?: number;
  /** Remove the body padding, e.g. for a table that runs edge to edge. */
  flush?: boolean;
  className?: string;
  children: (data: T) => ReactNode;
}

/**
 * A card that owns the loading, error and empty states for one API request,
 * so pages only describe what to render once data has arrived.
 */
export function DataCard<T>({
  title,
  subtitle,
  actions,
  state,
  isEmpty,
  emptyTitle = t("No data for this selection"),
  emptyMessage = t("Try a wider date range or remove a filter."),
  height = 280,
  flush = false,
  className,
  children,
}: DataCardProps<T>) {
  const { data, loading, error, reload } = state;

  let body: ReactNode;
  if (error && !data) {
    body = <ErrorState title={t("Could not load this data")} message={error} minHeight={height} onRetry={reload} />;
  } else if (!data) {
    body = (
      <div className="px-5 pb-5">
        <ChartSkeleton height={height} />
      </div>
    );
  } else if (isEmpty?.(data)) {
    body = <EmptyState title={emptyTitle} message={emptyMessage} minHeight={height} />;
  } else {
    body = (
      // Previous data stays visible, slightly dimmed, while new data loads.
      <div className={cn("transition-opacity duration-200", !flush && "px-5 pb-5", loading && "opacity-50")}>
        {children(data)}
      </div>
    );
  }

  return (
    <Card className={cn("flex flex-col", className)} aria-busy={loading}>
      <CardHeader title={title} subtitle={subtitle} actions={actions} />
      <div className="mt-4 flex-1">{body}</div>
    </Card>
  );
}
