import { useEffect, useState, type DependencyList } from "react";

/** Charge une donnée et suit son état. `load` vaut null tant qu'il n'y a rien à demander. */
export function useAsync<T>(load: (() => Promise<T>) | null, deps: DependencyList) {
  const [result, setResult] = useState<{ data: T | null; error: string | null }>({ data: null, error: null });

  useEffect(() => {
    let cancelled = false;
    setResult({ data: null, error: null });
    load?.().then(
      (data) => !cancelled && setResult({ data, error: null }),
      (error: Error) => !cancelled && setResult({ data: null, error: error.message }),
    );
    return () => {
      cancelled = true;
    };
  }, deps);

  return result;
}
