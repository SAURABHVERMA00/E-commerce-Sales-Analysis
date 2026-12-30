import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { useSearchParams } from "react-router-dom";

import { api } from "../services/api";
import type { DatasetCapabilities, DatasetLabels, MetaResponse } from "../types/api";
import { setCurrency } from "../utils/format";
import type { FilterParams, FilterState } from "../types/filters";

interface FiltersContextValue {
  filters: FilterState;
  /** The filters in query-string form, memoised so it is a stable hook dependency. */
  params: FilterParams;
  setDateRange: (startDate: string | null, endDate: string | null) => void;
  setRegion: (region: string | null) => void;
  resetFilters: () => void;
  hasActiveFilters: boolean;

  meta: MetaResponse | null;
  metaError: string | null;

  /** Changes after every refresh; data hooks include it in their dependencies. */
  refreshToken: number;
  refreshing: boolean;
  refresh: () => Promise<void>;
  /** Fetch everything again without asking the server to reload (used after a dataset switch). */
  reloadData: () => void;
}

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

/** Read the filters from the address bar, ignoring anything malformed. */
function readFilters(search: URLSearchParams): FilterState {
  const date = (key: string) => {
    const value = search.get(key);
    return value && ISO_DATE.test(value) ? value : null;
  };
  return { startDate: date("start"), endDate: date("end"), region: search.get("region") || null };
}

const FiltersContext = createContext<FiltersContextValue | null>(null);

export function FiltersProvider({ children }: { children: ReactNode }) {
  // The URL is the single source of truth for filters, so a filtered view
  // can be bookmarked or shared, and survives a page reload.
  const [searchParams, setSearchParams] = useSearchParams();
  const startDate = searchParams.get("start");
  const endDate = searchParams.get("end");
  const region = searchParams.get("region");
  const filters = useMemo(
    () => readFilters(searchParams),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [startDate, endDate, region],
  );

  const updateFilters = useCallback(
    (changes: Partial<FilterState>) => {
      setSearchParams(
        (current) => {
          const next = { ...readFilters(current), ...changes };
          const params = new URLSearchParams();
          if (next.startDate) params.set("start", next.startDate);
          if (next.endDate) params.set("end", next.endDate);
          if (next.region) params.set("region", next.region);
          return params;
        },
        { replace: true },
      );
    },
    [setSearchParams],
  );
  const [meta, setMeta] = useState<MetaResponse | null>(null);
  const [metaError, setMetaError] = useState<string | null>(null);
  const [refreshToken, setRefreshToken] = useState(0);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    api
      .meta(controller.signal)
      .then((result) => {
        // Before the state update, so the render it triggers already formats money correctly.
        setCurrency(result.dataset.currency, result.dataset.currency_symbol);
        setMeta(result);
        setMetaError(null);
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setMetaError(error instanceof Error ? error.message : "Failed to load filters");
      });
    return () => controller.abort();
  }, [refreshToken]);

  // A region that is not in the dataset (a mistyped or stale link) would make
  // every request fail validation, so drop it once the valid list is known.
  // Dates entirely outside the data (left over from another dataset) go too.
  useEffect(() => {
    if (!meta) return;
    if (filters.region && !meta.regions.includes(filters.region)) updateFilters({ region: null });
    const outside =
      (filters.startDate && filters.startDate > meta.max_date) || (filters.endDate && filters.endDate < meta.min_date);
    if (outside) updateFilters({ startDate: null, endDate: null });
  }, [meta, filters.region, filters.startDate, filters.endDate, updateFilters]);

  const setDateRange = useCallback(
    (start: string | null, end: string | null) => updateFilters({ startDate: start, endDate: end }),
    [updateFilters],
  );
  const setRegion = useCallback((value: string | null) => updateFilters({ region: value }), [updateFilters]);
  const reloadData = useCallback(() => setRefreshToken((value) => value + 1), []);
  const resetFilters = useCallback(
    () => updateFilters({ startDate: null, endDate: null, region: null }),
    [updateFilters],
  );

  const refresh = useCallback(async () => {
    setRefreshing(true);
    try {
      // Ask the backend to reload its data and drop cached results...
      await api.refresh();
    } catch {
      // ...and refetch either way, so an API that is back online recovers.
    } finally {
      setRefreshToken((value) => value + 1);
      setRefreshing(false);
    }
  }, []);

  const params = useMemo<FilterParams>(() => {
    const result: FilterParams = {};
    if (filters.startDate) result.start_date = filters.startDate;
    if (filters.endDate) result.end_date = filters.endDate;
    if (filters.region) result.region = filters.region;
    return result;
  }, [filters]);

  const value = useMemo<FiltersContextValue>(
    () => ({
      filters,
      params,
      setDateRange,
      setRegion,
      resetFilters,
      hasActiveFilters: Boolean(filters.startDate || filters.endDate || filters.region),
      meta,
      metaError,
      refreshToken,
      refreshing,
      refresh,
      reloadData,
    }),
    [filters, params, setDateRange, setRegion, resetFilters, meta, metaError, refreshToken, refreshing, refresh, reloadData],
  );

  return <FiltersContext.Provider value={value}>{children}</FiltersContext.Provider>;
}

export function useFilters(): FiltersContextValue {
  const context = useContext(FiltersContext);
  if (!context) throw new Error("useFilters must be used inside <FiltersProvider>");
  return context;
}

const DEFAULT_LABELS: DatasetLabels = { region: "Region", channel: "Channel", variant: "Variant", product: "Product", city: "City" };
const EVERYTHING: DatasetCapabilities = {
  order_id: true, quantity: true, product: true, category: true, variant: true, region: true, city: true,
  channel: true, status: true, customer_type: true, returns: true, cancellations: true,
};

/**
 * What the active dataset is called and what it can support. Pages use it to
 * word their titles ("State" or "Country") and to hide charts whose column
 * the uploaded file does not have.
 */
export function useDataset() {
  const { meta } = useFilters();
  return {
    name: meta?.dataset.name ?? "",
    labels: meta?.dataset.labels ?? DEFAULT_LABELS,
    can: meta?.dataset.capabilities ?? EVERYTHING,
    silentChannels: meta?.dataset.channels_without_return_data ?? [],
    currency: meta?.dataset.currency ?? "",
  };
}
