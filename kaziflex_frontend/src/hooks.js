import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

export function useApi(path, params) {
  const [state, setState] = useState({ data: null, error: null, loading: Boolean(path) });
  const key = path + "?" + JSON.stringify(params || {});

  const load = useCallback(() => {
    if (!path) return Promise.resolve();
    setState((s) => ({ ...s, loading: true, error: null }));
    return api(path, { params }).then(
      (data) => setState({ data, error: null, loading: false }),
      (error) => setState({ data: null, error, loading: false })
    );

  }, [key]);

  useEffect(() => { load(); }, [load]);
  return { ...state, reload: load };
}

export function useTitle(title) {
  useEffect(() => { document.title = title; }, [title]);
}
