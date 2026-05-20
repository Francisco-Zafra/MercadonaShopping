import { useEffect, useState } from "react";
import { addShoppingItem, clearShoppingList, getShoppingList, removeShoppingItem, updateShoppingItemQuantity } from "../api";
import type { ShoppingItem } from "../types";

function calculateTotal(items: ShoppingItem[]) {
  return Number(items.reduce((sum, item) => sum + (item.unit_price || 0) * item.quantity, 0).toFixed(2));
}

export function useShoppingList() {
  const [items, setItems] = useState<ShoppingItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const replaceItems = (nextItems: ShoppingItem[]) => {
    setItems(nextItems);
    setTotal(calculateTotal(nextItems));
  };

  const refresh = async (showLoading = true) => {
    if (showLoading) {
      setLoading(true);
    }
    setError(null);
    try {
      const list = await getShoppingList();
      setItems(list.items);
      setTotal(list.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "No se pudo cargar la lista");
    } finally {
      if (showLoading) {
        setLoading(false);
      }
    }
  };

  const addItem = async (productId: string, quantity: number) => {
    await addShoppingItem(productId, quantity);
    await refresh();
  };

  const removeItem = async (itemId: number) => {
    await removeShoppingItem(itemId);
    await refresh();
  };

  const updateQuantity = async (itemId: number, quantity: number) => {
    const previousItems = items;
    const nextItems =
      quantity <= 0
        ? items.filter((item) => item.id !== itemId)
        : items.map((item) => (item.id === itemId ? { ...item, quantity } : item));

    replaceItems(nextItems);
    setError(null);

    try {
      const updated = await updateShoppingItemQuantity(itemId, quantity);
      if (updated) {
        replaceItems(nextItems.map((item) => (item.id === updated.id ? updated : item)));
      }
    } catch (err) {
      replaceItems(previousItems);
      setError(err instanceof Error ? err.message : "No se pudo actualizar la cantidad");
      await refresh(false);
    }
  };

  const clearList = async () => {
    await clearShoppingList();
    await refresh();
  };

  useEffect(() => {
    void refresh();
  }, []);

  return { items, total, loading, error, addItem, removeItem, updateQuantity, clearList, refresh };
}
