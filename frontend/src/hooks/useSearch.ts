import { useCallback, useState } from "react";
import { searchProducts } from "../api";
import type { Product } from "../types";

export function useSearch() {
  const [results, setResults] = useState<Product[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const search = useCallback(async (query: string) => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setResults([]);
      setError(null);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      setResults(await searchProducts(trimmed));
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo buscar");
      setResults([]);
    } finally {
      setLoading(false);
    }
  }, []);

  return { results, loading, error, search, setResults };
}
