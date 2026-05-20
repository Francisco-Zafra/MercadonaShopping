import type { Category, Product, SearchStatus, ShoppingItem, ShoppingListResponse } from "./types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers ?? {}),
    },
    ...options,
  });

  if (!response.ok) {
    const message = await response.text();
    throw new Error(message || `HTTP ${response.status}`);
  }

  return response.json() as Promise<T>;
}

export function getSearchStatus() {
  return request<SearchStatus>("/api/search/status");
}

export function searchProducts(query: string) {
  return request<Product[]>(`/api/products/search?q=${encodeURIComponent(query)}`);
}

export function getCategories() {
  return request<Category[]>("/api/categories");
}

export function getCategory(categoryId: number) {
  return request<{ categories: Category[] }>(`/api/categories/${categoryId}`);
}

export function getShoppingList() {
  return request<ShoppingListResponse>("/api/shopping-list");
}

export function addShoppingItem(productId: string, quantity = 1) {
  return request<ShoppingItem>("/api/shopping-list/items", {
    method: "POST",
    body: JSON.stringify({ product_id: productId, quantity }),
  });
}

export function removeShoppingItem(itemId: number) {
  return request<{ deleted: boolean }>(`/api/shopping-list/items/${itemId}`, {
    method: "DELETE",
  });
}

export function updateShoppingItemQuantity(itemId: number, quantity: number) {
  return request<ShoppingItem | null>(`/api/shopping-list/items/${itemId}`, {
    method: "PATCH",
    body: JSON.stringify({ quantity }),
  });
}

export function clearShoppingList() {
  return request<{ deleted: number }>("/api/shopping-list", {
    method: "DELETE",
  });
}
