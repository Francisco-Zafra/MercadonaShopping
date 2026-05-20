import asyncio

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.alexa import handle_alexa_request
from app.config import settings
from app.database import get_db, init_db
from app.schemas import ShoppingItemCreate, ShoppingItemRead, ShoppingItemUpdate, ShoppingListRead
from app.services.mercadona_service import _normalize_product, get_categories, get_category, get_product
from app.services.search_index import get_search_status, index_refresh_loop, search_products
from app.services.shopping_list_service import add_item, clear_list, list_items, remove_item, update_item_quantity

app = FastAPI(title="MercaList API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup() -> None:
    init_db()
    asyncio.create_task(index_refresh_loop())


@app.get("/")
async def root() -> dict:
    return {"name": "MercaList", "status": "ok"}


@app.get("/health")
async def health() -> dict:
    status = get_search_status()
    return {
        "status": "ok",
        "index_ready": status["index_ready"],
        "products_indexed": status["products_indexed"],
    }


@app.get("/api/categories")
async def api_categories() -> list[dict]:
    return await get_categories()


@app.get("/api/categories/{category_id}")
async def api_category(category_id: int) -> dict:
    payload = await get_category(category_id)
    normalized_sections = []
    for section in payload.get("categories", []):
        normalized_section = dict(section)
        normalized_section["products"] = [
            _normalize_product(product, section.get("name", "")) for product in section.get("products", [])
        ]
        normalized_sections.append(normalized_section)
    return {**payload, "categories": normalized_sections}


@app.get("/api/products/search")
async def api_search_products(q: str = Query(min_length=2), limit: int = Query(default=20, ge=1, le=50)) -> list[dict]:
    return await search_products(q, limit=limit)


@app.get("/api/products/{product_id}")
async def api_product(product_id: str) -> dict:
    return await get_product(product_id)


@app.get("/api/search/status")
async def api_search_status() -> dict:
    return get_search_status()


@app.get("/api/shopping-list", response_model=ShoppingListRead)
async def api_shopping_list(db: Session = Depends(get_db)) -> dict:
    return list_items(db)


@app.post("/api/shopping-list/items", response_model=ShoppingItemRead, status_code=201)
async def api_add_item(payload: ShoppingItemCreate, db: Session = Depends(get_db)):
    if not payload.product_id and not payload.product_name:
        raise HTTPException(status_code=422, detail="product_id or product_name is required")
    return await add_item(
        db=db,
        product_id=payload.product_id,
        product_name=payload.product_name,
        quantity=payload.quantity,
        source=payload.source,
    )


@app.delete("/api/shopping-list/items/{item_id}")
async def api_remove_item(item_id: int, db: Session = Depends(get_db)) -> dict:
    if not remove_item(db, item_id):
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return {"deleted": True}


@app.patch("/api/shopping-list/items/{item_id}", response_model=ShoppingItemRead | None)
async def api_update_item(item_id: int, payload: ShoppingItemUpdate, db: Session = Depends(get_db)):
    item = update_item_quantity(db, item_id, payload.quantity)
    if item is None and payload.quantity > 0:
        raise HTTPException(status_code=404, detail="Shopping item not found")
    return item


@app.delete("/api/shopping-list")
async def api_clear_list(db: Session = Depends(get_db)) -> dict:
    deleted = clear_list(db)
    return {"deleted": deleted}


@app.post("/alexa")
async def alexa(body: dict, db: Session = Depends(get_db)) -> dict:
    return await handle_alexa_request(body, db)
