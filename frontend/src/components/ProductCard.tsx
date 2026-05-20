import { Plus } from "lucide-react";
import type { Product } from "../types";

interface ProductCardProps {
  product: Product;
  onAdd: (productId: string) => Promise<void>;
}

function formatPrice(value: number | null | undefined) {
  if (!value) {
    return "Precio no disponible";
  }
  return new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" }).format(value);
}

export function ProductCard({ product, onAdd }: ProductCardProps) {
  return (
    <article className="product-card">
      <div className="product-image-wrap">
        {product.thumbnail ? <img src={product.thumbnail} alt="" loading="lazy" /> : <div className="product-image-empty" />}
      </div>
      <div className="product-body">
        <p className="eyebrow">{product.brand || product.category_name || "Mercadona"}</p>
        <h3>{product.display_name}</h3>
        <p className="muted">{product.packaging || product.size_format || "Formato no indicado"}</p>
        <div className="product-footer">
          <div>
            <strong>{formatPrice(product.unit_price)}</strong>
            {product.bulk_price ? <span>{formatPrice(product.bulk_price)} / {product.reference_format || product.size_format}</span> : null}
          </div>
          <button type="button" className="add-button" title="Anadir producto" onClick={() => onAdd(product.id)}>
            <Plus size={18} />
            <span>Anadir</span>
          </button>
        </div>
      </div>
    </article>
  );
}
