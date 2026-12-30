import type { FilterParams } from "../types/filters";
import { useFilters } from "./FiltersContext";
import { useApi, type ApiState } from "./useApi";

/**
 * Fetches an analytics endpoint with the global filters applied. The request
 * is repeated when the filters change, when the user presses Refresh, or when
 * one of `extraDeps` (page-level options such as sort order) changes.
 */
export function useAnalytics<T>(
  fetcher: (filters: FilterParams, signal: AbortSignal) => Promise<T>,
  extraDeps: readonly unknown[] = [],
): ApiState<T> {
  const { params, refreshToken } = useFilters();
  return useApi((signal) => fetcher(params, signal), [params, refreshToken, ...extraDeps]);
}
