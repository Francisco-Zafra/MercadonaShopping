from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import ShoppingItem
from app.services.mercadona_service import get_product


def _total(items: list[ShoppingItem]) -> float:
    return round(sum((item.unit_price or 0) * item.quantity for item in items), 2)


def list_items(db: Session, alexa_user_id: str | None = None) -> dict:
    query = db.query(ShoppingItem)
    if alexa_user_id:
        query = query.filter(ShoppingItem.alexa_user_id == alexa_user_id)
    items = query.order_by(ShoppingItem.created_at.desc()).all()
    return {"items": items, "total": _total(items)}


async def add_item(
    db: Session,
    product_id: str | None = None,
    product_name: str | None = None,
    quantity: int = 1,
    source: str = "web",
    alexa_user_id: str | None = None,
) -> ShoppingItem:
    product = None
    if product_id:
        product = await get_product(product_id)

    query = db.query(ShoppingItem)
    if alexa_user_id:
        query = query.filter(ShoppingItem.alexa_user_id == alexa_user_id)
    else:
        query = query.filter(ShoppingItem.alexa_user_id.is_(None))

    if product_id:
        existing = query.filter(ShoppingItem.product_id == product_id).one_or_none()
    else:
        normalized_name = (product_name or "").strip().lower()
        existing = query.filter(
            ShoppingItem.product_id.is_(None),
            func.lower(ShoppingItem.product_name) == normalized_name,
        ).one_or_none()

    if existing:
        existing.quantity += quantity
        if product:
            existing.product_name = product.get("display_name") or existing.product_name
            existing.brand = product.get("brand", existing.brand)
            existing.packaging = product.get("packaging", existing.packaging)
            existing.thumbnail = product.get("thumbnail", existing.thumbnail)
            existing.unit_price = product.get("unit_price", existing.unit_price)
            existing.bulk_price = product.get("bulk_price", existing.bulk_price)
        db.commit()
        db.refresh(existing)
        return existing

    item = ShoppingItem(
        product_id=product_id,
        product_name=(product or {}).get("display_name") or product_name or "Producto sin nombre",
        brand=(product or {}).get("brand", ""),
        packaging=(product or {}).get("packaging", ""),
        thumbnail=(product or {}).get("thumbnail", ""),
        unit_price=(product or {}).get("unit_price"),
        bulk_price=(product or {}).get("bulk_price"),
        quantity=quantity,
        source=source,
        alexa_user_id=alexa_user_id,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


def remove_item(db: Session, item_id: int) -> bool:
    item = db.get(ShoppingItem, item_id)
    if item is None:
        return False
    db.delete(item)
    db.commit()
    return True


def update_item_quantity(db: Session, item_id: int, quantity: int) -> ShoppingItem | None:
    item = db.get(ShoppingItem, item_id)
    if item is None:
        return None
    if quantity <= 0:
        db.delete(item)
        db.commit()
        return None

    item.quantity = quantity
    db.commit()
    db.refresh(item)
    return item


def clear_list(db: Session, alexa_user_id: str | None = None) -> int:
    query = db.query(ShoppingItem)
    if alexa_user_id:
        query = query.filter(ShoppingItem.alexa_user_id == alexa_user_id)
    count = query.count()
    query.delete(synchronize_session=False)
    db.commit()
    return count
