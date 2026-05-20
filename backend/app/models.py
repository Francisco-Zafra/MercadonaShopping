from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ShoppingItem(Base):
    __tablename__ = "shopping_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    brand: Mapped[str] = mapped_column(String(120), default="")
    packaging: Mapped[str] = mapped_column(String(120), default="")
    thumbnail: Mapped[str] = mapped_column(Text, default="")
    unit_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    bulk_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    source: Mapped[str] = mapped_column(String(40), default="web")
    alexa_user_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ProductCache(Base):
    __tablename__ = "product_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    normalized_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class CategoryCache(Base):
    __tablename__ = "category_cache"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    category_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    raw_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)


class SearchIndex(Base):
    __tablename__ = "search_index"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    product_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    brand: Mapped[str] = mapped_column(String(120), default="", index=True)
    slug: Mapped[str] = mapped_column(String(255), default="")
    packaging: Mapped[str] = mapped_column(String(120), default="")
    category_name: Mapped[str] = mapped_column(String(160), default="", index=True)
    searchable_text: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    thumbnail: Mapped[str] = mapped_column(Text, default="")
    share_url: Mapped[str] = mapped_column(Text, default="")
    unit_price: Mapped[float] = mapped_column(Float, default=0)
    bulk_price: Mapped[float] = mapped_column(Float, default=0)
    unit_size: Mapped[float] = mapped_column(Float, default=0)
    size_format: Mapped[str] = mapped_column(String(40), default="")
    reference_price: Mapped[float] = mapped_column(Float, default=0)
    reference_format: Mapped[str] = mapped_column(String(40), default="")
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
