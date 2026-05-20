import asyncio

from sqlalchemy.orm import Session

from app.services.search_index import search_products
from app.services.shopping_list_service import add_item, clear_list, list_items


def build_response(text: str, end_session: bool = True) -> dict:
    return {
        "version": "1.0",
        "response": {
            "outputSpeech": {"type": "PlainText", "text": text},
            "shouldEndSession": end_session,
        },
    }


def get_intent(body: dict) -> str | None:
    return body.get("request", {}).get("intent", {}).get("name")


def get_slot(body: dict, slot_name: str) -> str | None:
    slots = body.get("request", {}).get("intent", {}).get("slots", {})
    return slots.get(slot_name, {}).get("value")


def get_user_id(body: dict) -> str:
    return body.get("session", {}).get("user", {}).get("userId", "anonymous")


async def handle_add_product(body: dict, db: Session) -> dict:
    producto = get_slot(body, "producto")
    user_id = get_user_id(body)

    if not producto:
        return build_response("No he entendido que producto quieres anadir.")

    try:
        results = await asyncio.wait_for(search_products(producto, limit=1), timeout=2.5)
    except asyncio.TimeoutError:
        results = []

    if results:
        item = results[0]
        await add_item(
            db=db,
            product_id=item["id"],
            product_name=item["display_name"],
            quantity=1,
            source="alexa",
            alexa_user_id=user_id,
        )
        return build_response(f"He anadido {item['display_name']} a tu lista.")

    await add_item(
        db=db,
        product_id=None,
        product_name=producto,
        quantity=1,
        source="alexa",
        alexa_user_id=user_id,
    )
    return build_response(f"No encontre ese producto en Mercadona, pero he anadido {producto} como producto manual.")


def handle_list_products(body: dict, db: Session) -> dict:
    user_id = get_user_id(body)
    shopping_list = list_items(db, alexa_user_id=user_id)
    items = shopping_list["items"]
    if not items:
        return build_response("Tu lista esta vacia.")
    names = [f"{item.quantity} de {item.product_name}" for item in items[:10]]
    return build_response("En tu lista tienes " + ", ".join(names) + ".")


def handle_clear_list(body: dict, db: Session) -> dict:
    user_id = get_user_id(body)
    clear_list(db, alexa_user_id=user_id)
    return build_response("He vaciado tu lista de la compra.")


async def handle_alexa_request(body: dict, db: Session) -> dict:
    request_type = body.get("request", {}).get("type")
    if request_type == "LaunchRequest":
        return build_response("Bienvenido a MercaList. Puedes decir, anade leche a la lista.", end_session=False)

    intent = get_intent(body)
    if intent == "AddProductIntent":
        return await handle_add_product(body, db)
    if intent == "ListProductsIntent":
        return handle_list_products(body, db)
    if intent == "ClearListIntent":
        return handle_clear_list(body, db)
    if intent == "AMAZON.HelpIntent":
        return build_response("Puedes anadir productos, escuchar tu lista o vaciarla.", end_session=False)
    if intent in {"AMAZON.CancelIntent", "AMAZON.StopIntent"}:
        return build_response("Hasta luego.")
    return build_response("No he entendido la peticion.")
