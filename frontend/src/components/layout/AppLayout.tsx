import { useEffect, useState } from "react";

import { Outlet, useLocation } from "react-router-dom";

import { useFilters } from "../../hooks/FiltersContext";
import { ErrorState } from "../ui/States";
import { DATA_PAGE } from "./navigation";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";
import { t } from "../../i18n";

export function AppLayout() {
  const [navigationOpen, setNavigationOpen] = useState(false);
  const { pathname } = useLocation();
  const { metaError, meta, refresh } = useFilters();

  // Start every page at the top.
  useEffect(() => {
    window.scrollTo({ top: 0 });
  }, [pathname]);

  return (
    <div className="min-h-screen">
      <Sidebar open={navigationOpen} onClose={() => setNavigationOpen(false)} />
      <div className="lg:pl-64">
        <TopBar onOpenNavigation={() => setNavigationOpen(true)} />
        <main className="mx-auto max-w-[1600px] px-4 py-6 sm:px-6 lg:px-8">
          {metaError && !meta ? (
            <div className="rounded-xl border border-line bg-surface">
              <ErrorState
                title={t("The analytics API is not available")}
                message={metaError}
                minHeight={320}
                onRetry={() => void refresh()}
              />
            </div>
          ) : (
            // Remount an analytics page when the dataset changes, so nothing from the old one
            // lingers. The data page is left alone: it has to keep showing what was just done.
            <div
              key={pathname === DATA_PAGE.path ? pathname : `${pathname}:${meta?.dataset.created_at ?? ""}`}
              className="animate-fade-in space-y-6"
            >
              <Outlet />
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
