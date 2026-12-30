import type { ReactNode } from "react";

import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, ChevronsUpDown } from "lucide-react";

import type { SortOrder } from "../../types/api";
import { t } from "../../i18n";
import { cn } from "../../utils/cn";
import { formatNumber } from "../../utils/format";
import { Button } from "../ui/Button";

export interface Column<T> {
  id: string;
  header: string;
  align?: "left" | "right";
  render: (row: T) => ReactNode;
  /** When set, the header becomes a sort button that reports this key. */
  sortKey?: string;
  className?: string;
}

export interface SortState {
  key: string;
  order: SortOrder;
}

export interface Pagination {
  total: number;
  limit: number;
  offset: number;
  onChange: (offset: number) => void;
}

interface DataTableProps<T> {
  caption: string;
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string | number;
  sort?: SortState;
  onSortChange?: (sort: SortState) => void;
  pagination?: Pagination;
  emptyMessage?: string;
}

function SortIcon({ active, order }: { active: boolean; order?: SortOrder }) {
  if (!active) return <ChevronsUpDown className="size-3.5 text-ink-faint" aria-hidden />;
  return order === "asc" ? <ArrowUp className="size-3.5" aria-hidden /> : <ArrowDown className="size-3.5" aria-hidden />;
}

/** A table with optional server-driven sorting and pagination. */
export function DataTable<T>({
  caption,
  columns,
  rows,
  rowKey,
  sort,
  onSortChange,
  pagination,
  emptyMessage = t("No rows to show."),
}: DataTableProps<T>) {
  const toggleSort = (key: string) => {
    if (!onSortChange) return;
    // First click sorts descending (largest first); a second click reverses it.
    const order: SortOrder = sort?.key === key && sort.order === "desc" ? "asc" : "desc";
    onSortChange({ key, order });
  };

  const firstRow = pagination ? pagination.offset + 1 : 1;
  const lastRow = pagination ? Math.min(pagination.offset + pagination.limit, pagination.total) : rows.length;

  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-max text-left text-[13px]">
          <caption className="sr-only">{caption}</caption>
          <thead>
            <tr className="border-y border-line bg-canvas/60">
              {columns.map((column) => {
                const isSorted = sort?.key === column.sortKey;
                return (
                  <th
                    key={column.id}
                    scope="col"
                    aria-sort={isSorted ? (sort?.order === "asc" ? "ascending" : "descending") : undefined}
                    className={cn(
                      "whitespace-nowrap px-4 py-2.5 text-xs font-medium text-ink-soft first:pl-5 last:pr-5",
                      column.align === "right" && "text-right",
                    )}
                  >
                    {column.sortKey && onSortChange ? (
                      <button
                        type="button"
                        onClick={() => toggleSort(column.sortKey!)}
                        className={cn(
                          "inline-flex items-center gap-1 rounded transition-colors hover:text-ink",
                          column.align === "right" && "flex-row-reverse",
                          isSorted && "text-ink",
                        )}
                      >
                        {column.header}
                        <SortIcon active={isSorted} order={sort?.order} />
                      </button>
                    ) : (
                      column.header
                    )}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rows.map((row) => (
              <tr key={rowKey(row)} className="transition-colors hover:bg-canvas/60">
                {columns.map((column) => (
                  <td
                    key={column.id}
                    className={cn(
                      "px-4 py-2.5 text-ink first:pl-5 last:pr-5",
                      column.align === "right" && "tabular whitespace-nowrap text-right",
                      column.className,
                    )}
                  >
                    {column.render(row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {rows.length === 0 && <p className="px-5 py-8 text-center text-[13px] text-ink-soft">{emptyMessage}</p>}

      {pagination && pagination.total > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line px-5 py-3">
          <p className="tabular text-[13px] text-ink-soft">
            {t("{first}–{last} of {total}", { first: formatNumber(firstRow), last: formatNumber(lastRow), total: formatNumber(pagination.total) })}
          </p>
          <div className="flex items-center gap-2">
            <Button
              size="sm"
              disabled={pagination.offset === 0}
              onClick={() => pagination.onChange(Math.max(0, pagination.offset - pagination.limit))}
              icon={<ChevronLeft className="size-4" aria-hidden />}
            >
              {t("Previous")}
            </Button>
            <Button
              size="sm"
              disabled={lastRow >= pagination.total}
              onClick={() => pagination.onChange(pagination.offset + pagination.limit)}
            >
              {t("Next")}
              <ChevronRight className="size-4" aria-hidden />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
