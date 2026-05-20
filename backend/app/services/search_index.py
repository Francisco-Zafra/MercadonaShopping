import asyncio
import unicodedata
from datetime import datetime

from sqlalchemy import func, or_

from app.config import settings
from app.database import SessionLocal
from app.models import SearchIndex
from app.services.mercadona_service import _normalize_product, get_categories, get_category

_index_ready = False
_building = False
_last_built_at: datetime | None = None
_last_error: str | None = None


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).lower()


def _row_to_product(row: SearchIndex) -> dict:
    return {
        "id": row.product_id,
        "display_name": row.display_name,
        "brand": row.brand,
        "packaging": row.packaging,
        "thumbnail": row.thumbnail,
        "share_url": row.share_url,
        "unit_price": row.unit_price,
        "bulk_price": row.bulk_price,
        "unit_size": row.unit_size,
        "size_format": row.size_format,
        "reference_price": row.reference_price,
        "reference_format": row.reference_format,
        "category_name": row.category_name,
    }


async def upsert_search_index(products: list[dict], category_name: str) -> None:
    with SessionLocal() as db:
        for raw in products:
            product = _normalize_product(raw, category_name)
            if not product["id"] or not product["display_name"]:
                continue
            searchable = _fold(
                " ".join(
                    [
                        product["display_name"],
                        product["brand"],
                        product["packaging"],
                        product["category_name"],
                        raw.get("slug", ""),
                    ]
                )
            )
            row = db.query(SearchIndex).filter(SearchIndex.product_id == product["id"]).one_or_none()
            if row is None:
                row = SearchIndex(product_id=product["id"], searchable_text=searchable, display_name=product["display_name"])
                db.add(row)

            row.display_name = product["display_name"]
            row.brand = product["brand"]
            row.slug = raw.get("slug", "")
            row.packaging = product["packaging"]
            row.category_name = product["category_name"]
            row.searchable_text = searchable
            row.thumbnail = product["thumbnail"]
            row.share_url = product["share_url"]
            row.unit_price = product["unit_price"]
            row.bulk_price = product["bulk_price"]
            row.unit_size = product["unit_size"]
            row.size_format = product["size_format"]
            row.reference_price = product["reference_price"]
            row.reference_format = product["reference_format"]
            row.updated_at = datetime.utcnow()
        db.commit()


async def build_index() -> None:
    global _building, _index_ready, _last_built_at, _last_error
    if _building:
        return

    _building = True
    _last_error = None
    try:
        categories = await get_categories()
        for category in categories:
            for subcategory in category.get("categories", []):
                if not subcategory.get("published", True):
                    continue
                category_payload = await get_category(int(subcategory["id"]))
                for section in category_payload.get("categories", []):
                    await upsert_search_index(section.get("products", []), section.get("name") or subcategory.get("name", ""))
        _index_ready = True
        _last_built_at = datetime.utcnow()
    except Exception as exc:  # noqa: BLE001
        _last_error = str(exc)
    finally:
        _building = False


async def index_refresh_loop() -> None:
    while True:
        await build_index()
        await asyncio.sleep(settings.cache_ttl_categories)


async def search_products(query: str, limit: int = 20) -> list[dict]:
    folded = _fold(query).strip()
    if not folded:
        return []

    terms = [term for term in folded.split() if term]
    with SessionLocal() as db:
        lookup = db.query(SearchIndex)
        for term in terms:
            pattern = f"%{term}%"
            lookup = lookup.filter(
                or_(
                    func.lower(SearchIndex.searchable_text).like(pattern),
                    func.lower(SearchIndex.display_name).like(pattern),
                    func.lower(SearchIndex.brand).like(pattern),
                )
            )
        rows = lookup.order_by(SearchIndex.display_name.asc()).limit(limit).all()
        return [_row_to_product(row) for row in rows]


def get_search_status() -> dict:
    with SessionLocal() as db:
        total = db.query(SearchIndex).count()
    return {
        "index_ready": _index_ready or total > 0,
        "products_indexed": total,
        "building": _building,
        "last_built_at": _last_built_at,
        "error": _last_error,
    }
