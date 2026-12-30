import { BarChart3, Upload, X } from "lucide-react";
import { Link, NavLink, useLocation } from "react-router-dom";

import { t } from "../../i18n";
import { useFilters } from "../../hooks/FiltersContext";
import { cn } from "../../utils/cn";
import { formatDate, formatNumber, plural } from "../../utils/format";
import { DATA_PAGE, HELP_PAGE, NAV_ITEMS, type NavItem } from "./navigation";

interface SidebarProps {
  open: boolean;
  onClose: () => void;
}

export function Sidebar({ open, onClose }: SidebarProps) {
  const { meta } = useFilters();
  const { search } = useLocation();

  const navLink = (item: NavItem) => (
    <li key={item.path}>
      <NavLink
        // Keep the query string so filters carry over between pages.
        to={{ pathname: item.path, search }}
        end={item.path === "/"}
        onClick={onClose}
        className={({ isActive }) =>
          cn(
            "group flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
            isActive ? "bg-navy-800 text-white" : "text-navy-300 hover:bg-navy-900 hover:text-white",
          )
        }
      >
        {({ isActive }) => (
          <>
            <item.icon className={cn("size-4.5 shrink-0", isActive ? "text-brand-500" : "")} aria-hidden />
            {item.label}
          </>
        )}
      </NavLink>
    </li>
  );

  return (
    <>
      {/* Dimmed backdrop behind the drawer on small screens. */}
      <div
        className={cn(
          "fixed inset-0 z-30 bg-navy-950/50 transition-opacity lg:hidden",
          open ? "opacity-100" : "pointer-events-none opacity-0",
        )}
        onClick={onClose}
        aria-hidden
      />
      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-navy-950 text-white transition-transform duration-200",
          "lg:translate-x-0",
          open ? "translate-x-0" : "-translate-x-full",
        )}
        aria-label={t("Primary")}
      >
        <div className="flex h-16 items-center justify-between px-5">
          <div className="flex items-center gap-2.5">
            <span className="flex size-8 items-center justify-center rounded-lg bg-brand-600">
              <BarChart3 className="size-4.5" aria-hidden />
            </span>
            <div className="leading-tight">
              <p className="text-sm font-semibold">Retail Analytics</p>
              <p className="max-w-40 truncate text-xs text-navy-300" title={meta?.dataset.name}>
                {meta?.dataset.name ?? t("Sales dashboard")}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-md p-1.5 text-navy-300 hover:bg-navy-800 hover:text-white lg:hidden"
            aria-label={t("Close navigation")}
          >
            <X className="size-5" aria-hidden />
          </button>
        </div>

        <nav className="mt-4 flex-1 px-3">
          <p className="px-2 pb-2 text-[11px] font-medium uppercase tracking-wider text-navy-300">{t("Analytics")}</p>
          <ul className="space-y-1">{NAV_ITEMS.map(navLink)}</ul>
          <p className="px-2 pb-2 pt-6 text-[11px] font-medium uppercase tracking-wider text-navy-300">{t("Support")}</p>
          <ul className="space-y-1">{navLink(HELP_PAGE)}</ul>
        </nav>

        <div className="m-3 rounded-lg border border-navy-700 bg-navy-900 p-3 text-xs leading-5 text-navy-300">
          <p className="font-medium text-white">{t("Data coverage")}</p>
          {meta ? (
            <>
              <p className="mt-1">
                {formatDate(meta.min_date)} – {formatDate(meta.max_date)}
              </p>
              <p>
                {t("{count} order lines", { count: formatNumber(meta.sales_rows) })}
                {meta.dataset.capabilities.region && ` · ${meta.regions.length} ${plural(meta.dataset.labels.region)}`}
              </p>
            </>
          ) : (
            <p className="mt-1">{t("Loading…")}</p>
          )}
          <Link
            to={DATA_PAGE.path}
            onClick={onClose}
            className="mt-2.5 flex items-center justify-center gap-1.5 rounded-md border border-navy-700 px-2 py-1.5 font-medium text-white hover:bg-navy-800"
          >
            <Upload className="size-3.5" aria-hidden />
            {t("Use your own data")}
          </Link>
        </div>
      </aside>
    </>
  );
}
