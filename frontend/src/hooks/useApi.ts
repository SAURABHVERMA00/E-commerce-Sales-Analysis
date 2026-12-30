import { useCallback, useEffect, useRef, useState } from "react";

import axios from "axios";

export interface ApiState<T> {
  /** Last successful result. Kept on screen while a newer request is loading. */
  data: T | null;
  /** True while any request is in flight. */
  loading: boolean;
  error: string | null;
  reload: () => void;
}

/**
 * Runs `fetcher` whenever `deps` change and tracks loading / error state.
 * A request that is no longer needed is aborted, so a slow response can never
 * overwrite a newer one.
 */
export function useApi<T>(fetcher: (signal: AbortSignal) => Promise<T>, deps: readonly unknown[]): ApiState<T> {
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  // Always call the latest fetcher without making it a dependency.
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);

    fetcherRef
      .current(controller.signal)
      .then((result) => {
        setData(result);
        setLoading(false);
      })
      .catch((reason: unknown) => {
        if (controller.signal.aborted || axios.isCancel(reason)) return;
        setError(reason instanceof Error ? reason.message : "Something went wrong");
        setLoading(false);
      });

    return () => controller.abort();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, attempt]);

  const reload = useCallback(() => setAttempt((value) => value + 1), []);
  return { data, loading, error, reload };
}
