from datetime import datetime

from pydantic import BaseModel, Field


class Product(BaseModel):
    id: str
    display_name: str
    brand: str = ""
    packaging: str = ""
    thumbnail: str = ""
    share_url: str = ""
    unit_price: float = 0
    bulk_price: float = 0
    unit_size: float = 0
    size_format: str = ""
    reference_price: float = 0
    reference_format: str = ""
    category_name: str = ""


class ShoppingItemCreate(BaseModel):
    product_id: str | None = None
    product_name: str | None = None
    quantity: int = Field(default=1, ge=1)
    source: str = "web"


class ShoppingItemUpdate(BaseModel):
    quantity: int = Field(ge=0)


class ShoppingItemRead(BaseModel):
    id: int
    product_id: str | None
    product_name: str
    brand: str
    packaging: str
    thumbnail: str
    unit_price: float | None
    bulk_price: float | None
    quantity: int
    source: str
    created_at: datetime

    class Config:
        from_attributes = True


class ShoppingListRead(BaseModel):
    items: list[ShoppingItemRead]
    total: float


class SearchStatus(BaseModel):
    index_ready: bool
    products_indexed: int
    building: bool
    last_built_at: datetime | None = None
    error: str | None = None
