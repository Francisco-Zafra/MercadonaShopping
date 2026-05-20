import asyncio
import json
from datetime import datetime, timedelta
from typing import Any

import httpx

from app.config import settings
from app.database import SessionLocal
from app.models import CategoryCache, ProductCache

HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
    "Accept-Language": "es-ES,es;q=0.9",
}


def _to_float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _repair_text(value: str) -> str:
    if "Ã" not in value and "Â" not in value:
        return value
    try:
        return value.encode("latin1").decode("utf-8")
    except UnicodeError:
        return value


def _repair_payload(value: Any) -> Any:
    if isinstance(value, str):
        return _repair_text(value)
    if isinstance(value, list):
        return [_repair_payload(item) for item in value]
    if isinstance(value, dict):
        return {key: _repair_payload(item) for key, item in value.items()}
    return value


def _fresh(updated_at: datetime, ttl: int) -> bool:
    return datetime.utcnow() - updated_at < timedelta(seconds=ttl)


def _normalize_product(raw: dict, category_name: str = "") -> dict:
    price = raw.get("price_instructions") or {}
    photo = next(iter(raw.get("photos") or []), {})
    return {
        "id": str(raw.get("id", "")),
        "display_name": raw.get("display_name") or "",
        "brand": raw.get("brand") or raw.get("details", {}).get("brand") or "",
        "packaging": raw.get("packaging") or "",
        "thumbnail": raw.get("thumbnail") or photo.get("thumbnail", ""),
        "share_url": raw.get("share_url") or "",
        "unit_price": _to_float(price.get("unit_price")),
        "bulk_price": _to_float(price.get("bulk_price")),
        "unit_size": _to_float(price.get("unit_size")),
        "size_format": price.get("size_format") or "",
        "reference_price": _to_float(price.get("reference_price")),
        "reference_format": price.get("reference_format") or "",
        "category_name": category_name,
    }


async def _request_json(url: str) -> dict:
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            async with httpx.AsyncClient(headers=HEADERS, timeout=10) as client:
                response = await client.get(url)
                response.raise_for_status()
                return _repair_payload(json.loads(response.content.decode("utf-8")))
        except (httpx.HTTPError, ValueError) as exc:
            last_error = exc
            if attempt < 2:
                await asyncio.sleep(0.35 * (attempt + 1))
    raise RuntimeError(f"Mercadona API request failed for {url}: {last_error}")


async def _fetch_with_cache(url: str, cache_key: str, ttl: int) -> dict:
    is_product = cache_key.startswith("product:")
    model = ProductCache if is_product else CategoryCache
    key_value = cache_key.split(":", 1)[1]

    with SessionLocal() as db:
        column = model.product_id if is_product else model.category_id
        cached = db.query(model).filter(column == key_value).one_or_none()
        if cached and _fresh(cached.updated_at, ttl):
            payload = cached.normalized_json if is_product else cached.raw_json
            return _repair_payload(json.loads(payload))

    data = _repair_payload(await _request_json(url))

    with SessionLocal() as db:
        column = model.product_id if is_product else model.category_id
        cached = db.query(model).filter(column == key_value).one_or_none()
        if cached is None:
            if is_product:
                cached = ProductCache(product_id=key_value, normalized_json=json.dumps(data))
            else:
                cached = CategoryCache(category_id=key_value, raw_json=json.dumps(data))
            db.add(cached)
        else:
            if is_product:
                cached.normalized_json = json.dumps(data)
            else:
                cached.raw_json = json.dumps(data)
            cached.updated_at = datetime.utcnow()
        db.commit()

    return data


async def get_categories() -> list[dict]:
    url = f"{settings.mercadona_base_url.rstrip('/')}/categories/"
    data = await _fetch_with_cache(url, "category:all", settings.cache_ttl_categories)
    return data.get("results", data if isinstance(data, list) else [])


async def get_category(category_id: int) -> dict:
    url = f"{settings.mercadona_base_url.rstrip('/')}/categories/{category_id}"
    return await _fetch_with_cache(url, f"category:{category_id}", settings.cache_ttl_categories)


async def get_product(product_id: str) -> dict:
    url = f"{settings.mercadona_base_url.rstrip('/')}/products/{product_id}"
    raw = await _fetch_with_cache(url, f"product:{product_id}", settings.cache_ttl_products)
    if "price_instructions" not in raw and "unit_price" in raw:
        return raw

    category_name = ""
    try:
        category_name = raw.get("categories", [{}])[0].get("name", "")
    except (AttributeError, IndexError):
        category_name = ""
    normalized = _normalize_product(raw, category_name)

    with SessionLocal() as db:
        cached = db.query(ProductCache).filter(ProductCache.product_id == str(product_id)).one_or_none()
        if cached:
            cached.normalized_json = json.dumps(normalized)
            cached.updated_at = datetime.utcnow()
            db.commit()

    return normalized
