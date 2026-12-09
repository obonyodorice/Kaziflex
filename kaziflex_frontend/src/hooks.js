import { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";

// Loads data from Django and reloads when the path or params change.  Pass path = null to wait.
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
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  useEffect(() => { load(); }, [load]);
  return { ...state, reload: load };
}

// The page <title> (the {% block title %} of each template).
export function useTitle(title) {
  useEffect(() => { document.title = title; }, [title]);
}
