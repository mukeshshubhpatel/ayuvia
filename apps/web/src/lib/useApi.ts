"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "./api";

type Query = Record<string, string | number | boolean | null | undefined>;

interface State<T> {
  key: string | null;
  nonce: number;
  data?: T;
  error?: string;
}

/**
 * GET an API resource and re-fetch whenever the path or query changes.
 * State is only set from the request's callbacks, and "loading" is derived by
 * comparing the settled request with the current one, so stale responses never show.
 */
export function useApi<T>(path: string | null, query?: Query) {
  const key = path === null ? null : JSON.stringify([path, query ?? {}]);
  const [nonce, setNonce] = useState(0);
  const [state, setState] = useState<State<T>>({ key: null, nonce: -1 });

  useEffect(() => {
    if (key === null) return;
    const [p, q] = JSON.parse(key) as [string, Query];
    let live = true;
    api<T>(p, { query: q }).then(
      (data) => live && setState({ key, nonce, data }),
      (e: Error) => live && setState({ key, nonce, error: e.message }),
    );
    return () => {
      live = false;
    };
  }, [key, nonce]);

  const settled = state.key === key && state.nonce === nonce;
  const reload = useCallback(() => setNonce((n) => n + 1), []);
  return {
    data: settled ? state.data : undefined,
    error: settled ? state.error : undefined,
    loading: key !== null && !settled,
    reload,
  };
}
