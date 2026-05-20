export interface Product {
  id: string;
  display_name: string;
  brand: string;
  packaging: string;
  thumbnail: string;
  share_url: string;
  unit_price: number;
  bulk_price: number;
  unit_size: number;
  size_format: string;
  reference_price: number;
  reference_format: string;
  category_name: string;
}

export interface ShoppingItem {
  id: number;
  product_id: string | null;
  product_name: string;
  brand: string;
  packaging: string;
  thumbnail: string;
  unit_price: number | null;
  bulk_price: number | null;
  quantity: number;
  source: string;
  created_at: string;
}

export interface ShoppingListResponse {
  items: ShoppingItem[];
  total: number;
}

export interface SearchStatus {
  index_ready: boolean;
  products_indexed: number;
  building: boolean;
  last_built_at: string | null;
  error: string | null;
}

export interface Category {
  id: number;
  name: string;
  order: number;
  categories?: Category[];
  products?: Product[];
  published?: boolean;
}
