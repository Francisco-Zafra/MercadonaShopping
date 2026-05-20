import { ListChecks, Minus, Plus, Trash2, X } from "lucide-react";
import type { ShoppingItem } from "../types";

interface ShoppingListProps {
  items: ShoppingItem[];
  total: number;
  loading: boolean;
  error: string | null;
  onRemove: (itemId: number) => Promise<void>;
  onUpdateQuantity: (itemId: number, quantity: number) => Promise<void>;
  onClear: () => Promise<void>;
}

function formatPrice(value: number | null | undefined) {
  if (!value) {
    return "Precio no disponible";
  }
  return new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" }).format(value);
}

export function ShoppingList({ items, total, loading, error, onRemove, onUpdateQuantity, onClear }: ShoppingListProps) {
  return (
    <aside className="shopping-list">
      <header className="panel-header">
        <div>
          <p className="eyebrow">Lista</p>
          <h2>Compra actual</h2>
        </div>
        <ListChecks aria-hidden="true" size={22} />
      </header>

      {error ? <p className="notice error">{error}</p> : null}
      {loading ? <p className="notice">Actualizando lista...</p> : null}

      <div className="list-items">
        {items.length === 0 && !loading ? <p className="empty">Todavia no hay productos.</p> : null}
        {items.map((item) => (
          <div className="list-row" key={item.id}>
            {item.thumbnail ? <img src={item.thumbnail} alt="" loading="lazy" /> : <div className="list-thumb-empty" />}
            <div>
              <strong>{item.product_name}</strong>
              <span>{formatPrice(item.unit_price)}</span>
            </div>
            <div className="quantity-stepper" aria-label={`Cantidad ${item.quantity}`}>
              <button
                className="stepper-button"
                type="button"
                title="Restar cantidad"
                onClick={() => onUpdateQuantity(item.id, item.quantity - 1)}
              >
                <Minus size={15} />
              </button>
              <span>{item.quantity}</span>
              <button
                className="stepper-button"
                type="button"
                title="Sumar cantidad"
                onClick={() => onUpdateQuantity(item.id, item.quantity + 1)}
              >
                <Plus size={15} />
              </button>
            </div>
            <button className="icon-button" type="button" title="Eliminar producto" onClick={() => onRemove(item.id)}>
              <X size={18} />
            </button>
          </div>
        ))}
      </div>

      <footer className="list-footer">
        <div>
          <span>Total estimado</span>
          <strong>{formatPrice(total)}</strong>
        </div>
        <button className="clear-button" type="button" disabled={items.length === 0} onClick={onClear}>
          <Trash2 size={18} />
          <span>Vaciar</span>
        </button>
      </footer>
    </aside>
  );
}
