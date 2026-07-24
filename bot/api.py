import json
from pathlib import Path

from aiogram import Bot
from aiohttp import web

from . import storage
from .admin import order_done_keyboard
from .config import ADMIN_IDS
from .security import parse_init_data

WEBAPP_DIR = Path(__file__).parent.parent / "webapp"

BOT_KEY: web.AppKey[Bot] = web.AppKey("bot", Bot)

routes = web.RouteTableDef()


@routes.get("/api/products")
async def get_products(request: web.Request) -> web.Response:
    return web.json_response(await storage.list_products())


@routes.post("/api/order")
async def create_order(request: web.Request) -> web.Response:
    payload = await request.json()
    cart = payload.get("items", [])

    try:
        init_data = parse_init_data(payload.get("init_data", ""))
    except ValueError:
        return web.json_response({"error": "invalid init data"}, status=401)

    if not init_data.user or not cart:
        return web.json_response({"error": "empty cart"}, status=400)

    requested_ids = [int(entry["product_id"]) for entry in cart]
    products = await storage.get_products_by_ids(requested_ids)

    order_items = []
    total = 0
    for entry in cart:
        product_id = int(entry["product_id"])
        qty = max(1, int(entry.get("qty", 1)))
        product = products.get(product_id)
        if not product:
            return web.json_response({"error": f"product {product_id} not found"}, status=400)
        order_items.append({"title": product["title"], "price": product["price"], "qty": qty})
        total += product["price"] * qty

    order_id = await storage.save_order(init_data.user.id, init_data.user.username, order_items, total)

    bot = request.app[BOT_KEY]
    lines = "\n".join(f"{item['qty']} × {item['title']} — {item['price'] / 100:.0f} ₽" for item in order_items)
    buyer = f"@{init_data.user.username}" if init_data.user.username else str(init_data.user.id)
    for admin_id in ADMIN_IDS:
        await bot.send_message(
            admin_id,
            f"Новый заказ №{order_id} от {buyer}\n{lines}\nИтого: {total / 100:.0f} ₽",
            reply_markup=order_done_keyboard(order_id),
        )

    return web.json_response({"order_id": order_id, "total": total})


@routes.get("/api/orders/mine")
async def get_my_orders(request: web.Request) -> web.Response:
    try:
        init_data = parse_init_data(request.query.get("init_data", ""))
    except ValueError:
        return web.json_response({"error": "invalid init data"}, status=401)

    if not init_data.user:
        return web.json_response({"error": "no user"}, status=400)

    orders = await storage.get_user_orders(init_data.user.id)
    return web.json_response(
        [
            {
                "id": order["id"],
                "items": json.loads(order["items"]),
                "total": order["total"],
                "status": order["status"],
                "created_at": order["created_at"],
            }
            for order in orders
        ]
    )


def setup_static_routes(app: web.Application) -> None:
    app.router.add_static("/static/", WEBAPP_DIR, name="static")
    app.router.add_get("/", lambda request: web.FileResponse(WEBAPP_DIR / "index.html"))
