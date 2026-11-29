import { useCallback, useEffect, useState } from "react";
import { useApiGuard, safeErrorMessage } from "./useApiGuard.js";

export function useApiResource(loader) {
  const guard = useApiGuard();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [reloadKey, setReloadKey] = useState(0);

  const retry = useCallback(() => {
    setReloadKey((current) => current + 1);
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const payload = await loader();
        if (!cancelled) {
          setData(payload);
        }
      } catch (caught) {
        if (!cancelled && !guard(caught)) {
          setError(safeErrorMessage(caught));
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, [guard, loader, reloadKey]);

  return { data, error, loading, retry, setData };
}
