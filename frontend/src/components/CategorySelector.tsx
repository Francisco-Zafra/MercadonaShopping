import { ChevronDown, ChevronRight, Layers } from "lucide-react";
import { useEffect, useState } from "react";
import { getCategories, getCategory } from "../api";
import type { Category, Product } from "../types";

interface CategorySelectorProps {
  onProducts: (products: Product[], label: string) => void;
}

export function CategorySelector({ onProducts }: CategorySelectorProps) {
  const [categories, setCategories] = useState<Category[]>([]);
  const [openCategoryId, setOpenCategoryId] = useState<number | null>(null);
  const [selectedSubcategoryId, setSelectedSubcategoryId] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    getCategories()
      .then((data) => {
        setCategories(data);
        setOpenCategoryId(data[0]?.id ?? null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "No se pudieron cargar las categorias"))
      .finally(() => setLoading(false));
  }, []);

  const openSubcategory = async (subcategory: Category) => {
    setLoading(true);
    setError(null);
    setSelectedSubcategoryId(subcategory.id);
    try {
      const payload = await getCategory(subcategory.id);
      const products = payload.categories.flatMap((section) => section.products ?? []);
      onProducts(products, subcategory.name);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo abrir la categoria");
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="category-panel">
      <header className="section-title">
        <Layers aria-hidden="true" size={20} />
        <h2>Categorias</h2>
      </header>
      {error ? <p className="notice error">{error}</p> : null}
      {loading ? <p className="notice">Cargando categorias...</p> : null}
      <div className="category-accordion" aria-label="Categorias principales">
        {categories.map((category) => {
          const isOpen = openCategoryId === category.id;
          return (
            <div className="category-group" key={category.id}>
              <button
                className={isOpen ? "category-toggle active" : "category-toggle"}
                type="button"
                onClick={() => setOpenCategoryId(isOpen ? null : category.id)}
                aria-expanded={isOpen}
              >
                <span>{category.name}</span>
                {isOpen ? <ChevronDown size={18} /> : <ChevronRight size={18} />}
              </button>
              {isOpen ? (
                <div className="subcategory-list">
                  {(category.categories ?? []).map((subcategory) => (
                    <button
                      className={selectedSubcategoryId === subcategory.id ? "active" : ""}
                      key={subcategory.id}
                      type="button"
                      onClick={() => openSubcategory(subcategory)}
                    >
                      <span>{subcategory.name}</span>
                      <ChevronRight size={18} />
                    </button>
                  ))}
                </div>
              ) : null}
            </div>
          );
        })}
      </div>
    </section>
  );
}
