import type { ReactNode } from "react";

import { Card } from "../ui/Card";
import { Skeleton } from "../ui/States";

interface KpiCardProps {
  label: string;
  value: string | null;
  /** Secondary line under the value, e.g. "Median ₹641". */
  detail?: ReactNode;
  icon: ReactNode;
  loading?: boolean;
}

export function KpiCard({ label, value, detail, icon, loading = false }: KpiCardProps) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-[13px] font-medium text-ink-soft">{label}</p>
        <span className="flex size-8 items-center justify-center rounded-lg bg-brand-50 text-brand-700">{icon}</span>
      </div>
      {value === null ? (
        <>
          <Skeleton className="mt-3 h-8 w-28" />
          <Skeleton className="mt-2 h-4 w-36" />
        </>
      ) : (
        <div className={loading ? "opacity-50 transition-opacity" : "transition-opacity"}>
          <p className="tabular mt-2 text-[26px] font-semibold leading-9 tracking-tight text-ink">{value}</p>
          <p className="mt-1 min-h-5 text-[13px] leading-5 text-ink-soft">{detail}</p>
        </div>
      )}
    </Card>
  );
}

const KPI_GRIDS = {
  2: "grid grid-cols-1 gap-4 sm:grid-cols-2",
  3: "grid grid-cols-1 gap-4 sm:grid-cols-3",
  4: "grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4",
  5: "grid grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-5",
} as const;

export function KpiGrid({ children, columns = 5 }: { children: ReactNode; columns?: keyof typeof KPI_GRIDS }) {
  return (
    <div className={KPI_GRIDS[columns]}>
      {children}
    </div>
  );
}
