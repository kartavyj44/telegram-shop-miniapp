from urllib.parse import quote

import pytest
from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from helpers import TOKEN, build_init_data

from bot import storage
from bot.api import BOT_KEY, routes


class FakeBot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text))


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.sqlite3")
    application = web.Application()
    application[BOT_KEY] = FakeBot()
    application.add_routes(routes)
    return application


@pytest.mark.asyncio
async def test_get_products_returns_seeded_catalog(app):
    await storage.init_db()
    async with TestClient(TestServer(app)) as client:
        resp = await client.get("/api/products")
        assert resp.status == 200
        assert len(await resp.json()) > 0


@pytest.mark.asyncio
async def test_create_order_computes_total_server_side(app):
    await storage.init_db()
    product = (await storage.list_products())[0]

    async with TestClient(TestServer(app)) as client:
        resp = await client.post(
            "/api/order",
            json={"init_data": build_init_data(TOKEN), "items": [{"product_id": product["id"], "qty": 2}]},
        )
        assert resp.status == 200
        body = await resp.json()
        assert body["total"] == product["price"] * 2

    # оба админа из ADMIN_IDS=111,222 (см. tests/conftest.py) получили уведомление
    assert len(app[BOT_KEY].sent) == 2


@pytest.mark.asyncio
async def test_create_order_rejects_invalid_init_data(app):
    await storage.init_db()
    async with TestClient(TestServer(app)) as client:
        resp = await client.post(
            "/api/order", json={"init_data": "garbage", "items": [{"product_id": 1, "qty": 1}]}
        )
        assert resp.status == 401


@pytest.mark.asyncio
async def test_create_order_rejects_unknown_product(app):
    await storage.init_db()
    async with TestClient(TestServer(app)) as client:
        resp = await client.post(
            "/api/order",
            json={"init_data": build_init_data(TOKEN), "items": [{"product_id": 999999, "qty": 1}]},
        )
        assert resp.status == 400


@pytest.mark.asyncio
async def test_my_orders_returns_only_the_caller_orders(app):
    await storage.init_db()
    product = (await storage.list_products())[0]

    async with TestClient(TestServer(app)) as client:
        await client.post(
            "/api/order",
            json={
                "init_data": build_init_data(TOKEN, user_id=1, username="alice"),
                "items": [{"product_id": product["id"], "qty": 1}],
            },
        )
        await client.post(
            "/api/order",
            json={
                "init_data": build_init_data(TOKEN, user_id=2, username="bob"),
                "items": [{"product_id": product["id"], "qty": 1}],
            },
        )

        resp = await client.get(f"/api/orders/mine?init_data={quote(build_init_data(TOKEN, user_id=1))}")
        assert resp.status == 200
        orders = await resp.json()
        assert len(orders) == 1
        assert orders[0]["items"][0]["title"] == product["title"]


@pytest.mark.asyncio
async def test_my_orders_rejects_invalid_init_data(app):
    await storage.init_db()
    async with TestClient(TestServer(app)) as client:
        resp = await client.get("/api/orders/mine?init_data=garbage")
        assert resp.status == 401
