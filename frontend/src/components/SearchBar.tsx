import { Search, X } from "lucide-react";
import { useEffect, useState } from "react";

interface SearchBarProps {
  onSearch: (query: string) => void;
}

export function SearchBar({ onSearch }: SearchBarProps) {
  const [query, setQuery] = useState("");

  useEffect(() => {
    const timeoutId = window.setTimeout(() => onSearch(query), 400);
    return () => window.clearTimeout(timeoutId);
  }, [query, onSearch]);

  return (
    <div className="search-bar">
      <Search aria-hidden="true" size={20} />
      <input
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder="Buscar aceite, leche, arroz..."
        aria-label="Buscar productos"
      />
      {query ? (
        <button className="icon-button" type="button" title="Limpiar busqueda" onClick={() => setQuery("")}>
          <X size={18} />
        </button>
      ) : null}
    </div>
  );
}
