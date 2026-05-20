import { Layers, RefreshCw, ShoppingCart } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { getSearchStatus } from "./api";
import { CategorySelector } from "./components/CategorySelector";
import { ProductCard } from "./components/ProductCard";
import { SearchBar } from "./components/SearchBar";
import { ShoppingList } from "./components/ShoppingList";
import { useSearch } from "./hooks/useSearch";
import { useShoppingList } from "./hooks/useShoppingList";
import type { Product, SearchStatus } from "./types";

function statusText(status: SearchStatus | null) {
  if (!status) {
    return "Conectando con el indice";
  }
  if (status.index_ready) {
    return `${status.products_indexed} productos indexados`;
  }
  if (status.building) {
    return "Indice preparandose";
  }
  return "Indice pendiente";
}

export default function App() {
  const { results, loading, error, search, setResults } = useSearch();
  const shoppingList = useShoppingList();
  const [status, setStatus] = useState<SearchStatus | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [resultLabel, setResultLabel] = useState("Busca productos de Mercadona");
  const [mobilePanel, setMobilePanel] = useState<"categories" | "cart" | null>(null);
  const cartQuantity = shoppingList.items.reduce((total, item) => total + item.quantity, 0);

  const refreshStatus = useCallback(async () => {
    try {
      setStatus(await getSearchStatus());
      setStatusError(null);
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : "Backend no disponible");
    }
  }, []);

  useEffect(() => {
    void refreshStatus();
    const intervalId = window.setInterval(refreshStatus, 10000);
    return () => window.clearInterval(intervalId);
  }, [refreshStatus]);

  const handleSearch = useCallback(
    (query: string) => {
      setResultLabel(query.trim().length >= 2 ? `Resultados para "${query.trim()}"` : "Busca productos de Mercadona");
      void search(query);
    },
    [search],
  );

  const handleCategoryProducts = (products: Product[], label: string) => {
    setResults(products);
    setResultLabel(label);
    setMobilePanel(null);
  };

  const addProduct = async (productId: string) => {
    await shoppingList.addItem(productId, 1);
  };

  return (
    <main className="app-shell">
      <section className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">MercaList</p>
            <h1>Lista de la compra</h1>
          </div>
          <button className="status-pill" type="button" onClick={refreshStatus} title="Actualizar estado del indice">
            <RefreshCw size={16} />
            <span>{statusError ?? statusText(status)}</span>
          </button>
        </header>

        {!status?.index_ready ? (
          <p className="notice">
            El indice local puede tardar unos minutos tras arrancar el backend. Las categorias y la lista siguen disponibles.
          </p>
        ) : null}

        <SearchBar onSearch={handleSearch} />
        {error ? <p className="notice error">{error}</p> : null}

        <div className="mobile-actions" aria-label="Paneles">
          <button
            className={mobilePanel === "categories" ? "mobile-action active" : "mobile-action"}
            type="button"
            onClick={() => setMobilePanel(mobilePanel === "categories" ? null : "categories")}
            aria-expanded={mobilePanel === "categories"}
          >
            <Layers size={18} />
            <span>Categorias</span>
          </button>
          <button
            className={mobilePanel === "cart" ? "mobile-action active" : "mobile-action"}
            type="button"
            onClick={() => setMobilePanel(mobilePanel === "cart" ? null : "cart")}
            aria-expanded={mobilePanel === "cart"}
          >
            <ShoppingCart size={18} />
            <span>Carro</span>
            {cartQuantity ? <strong>{cartQuantity}</strong> : null}
          </button>
        </div>

        <div className="content-grid">
          <div className={mobilePanel === "categories" ? "mobile-panel is-open" : "mobile-panel"}>
            <CategorySelector onProducts={handleCategoryProducts} />
          </div>

          <section className="results-section">
            <header className="section-title">
              <h2>{resultLabel}</h2>
              {loading ? <span>Buscando...</span> : <span>{results.length} productos</span>}
            </header>

            <div className="product-grid">
              {results.map((product) => (
                <ProductCard key={product.id} product={product} onAdd={addProduct} />
              ))}
            </div>

            {!loading && results.length === 0 ? (
              <p className="empty">Prueba con otro termino o abre una categoria.</p>
            ) : null}
          </section>

          <div className={mobilePanel === "cart" ? "mobile-panel is-open" : "mobile-panel"}>
            <ShoppingList
              items={shoppingList.items}
              total={shoppingList.total}
              loading={shoppingList.loading}
              error={shoppingList.error}
              onRemove={shoppingList.removeItem}
              onUpdateQuantity={shoppingList.updateQuantity}
              onClear={shoppingList.clearList}
            />
          </div>
        </div>
      </section>
    </main>
  );
}
