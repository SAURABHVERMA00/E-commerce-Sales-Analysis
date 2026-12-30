import { Languages, Menu, UserRound } from "lucide-react";
import { useLocation } from "react-router-dom";

import { lang, LANGUAGES, setLanguage, t } from "../../i18n";
import { cn } from "../../utils/cn";
import { FilterBar } from "./FilterBar";
import { findNavItem, PAGES_WITHOUT_FILTERS } from "./navigation";

export function TopBar({ onOpenNavigation }: { onOpenNavigation: () => void }) {
  const { pathname } = useLocation();
  const page = findNavItem(pathname);

  return (
    <header className="sticky top-0 z-20 border-b border-line bg-surface/95 backdrop-blur">
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3 px-4 py-3 sm:px-6 lg:px-8">
        <div className="flex min-w-0 flex-1 items-center gap-3">
          <button
            type="button"
            onClick={onOpenNavigation}
            className="rounded-lg border border-line-strong p-2 text-ink-soft hover:bg-canvas lg:hidden"
            aria-label={t("Open navigation")}
          >
            <Menu className="size-5" aria-hidden />
          </button>
          <div>
            <h1 className="whitespace-nowrap text-lg font-semibold leading-6 text-ink">{page.title}</h1>
            <p className="hidden truncate text-[13px] text-ink-soft 2xl:block">{page.description}</p>
          </div>
          {/* Kept in the title row so it is in the same place on every page and every screen size. */}
          {/* Each language is named in its own script, so it can be found by someone who cannot read the other. */}
          <div
            role="group"
            aria-label="Language / भाषा"
            className="ml-auto flex h-9 shrink-0 items-center rounded-lg border border-line-strong bg-surface p-0.5"
          >
            <Languages className="mx-1.5 size-4 text-ink-faint" aria-hidden />
            {LANGUAGES.map((option) => (
              <button
                key={option.code}
                type="button"
                lang={option.code}
                onClick={() => setLanguage(option.code)}
                aria-pressed={lang === option.code}
                className={cn(
                  "h-full rounded-md px-2.5 text-sm font-medium transition-colors",
                  lang === option.code ? "bg-brand-600 text-white" : "text-ink-soft hover:bg-canvas",
                )}
              >
                {option.name}
              </button>
            ))}
          </div>
        </div>

        <div className="flex items-center gap-3">
          {/* Filters describe a view of the data, so they are hidden on the data and help pages. */}
          {!PAGES_WITHOUT_FILTERS.includes(page.path) && <FilterBar />}
          <span
            className="hidden size-9 shrink-0 items-center justify-center rounded-full border border-line bg-canvas text-ink-soft sm:flex"
            title={t("Signed-in user (placeholder)")}
          >
            <UserRound className="size-4.5" aria-hidden />
          </span>
        </div>
      </div>
    </header>
  );
}
