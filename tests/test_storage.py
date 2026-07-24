import pytest

from bot import storage


@pytest.fixture(autouse=True)
def temp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "test.sqlite3")


@pytest.mark.asyncio
async def test_init_db_seeds_products():
    await storage.init_db()
    products = await storage.list_products()
    assert len(products) > 0
    assert all(p["price"] > 0 for p in products)


@pytest.mark.asyncio
async def test_get_products_by_ids():
    await storage.init_db()
    all_products = await storage.list_products()
    target = all_products[0]

    found = await storage.get_products_by_ids([target["id"]])
    assert found[target["id"]]["title"] == target["title"]


@pytest.mark.asyncio
async def test_get_products_by_ids_empty_list():
    assert await storage.get_products_by_ids([]) == {}


@pytest.mark.asyncio
async def test_save_order_and_read_back():
    await storage.init_db()
    items = [{"title": "Товар 1", "price": 100000, "qty": 2}]

    order_id = await storage.save_order(42, "bob", items, total=200000)

    orders = await storage.get_all_orders()
    saved = next(o for o in orders if o["id"] == order_id)
    assert saved["user_id"] == 42
    assert saved["total"] == 200000
    assert saved["status"] == "new"


@pytest.mark.asyncio
async def test_get_user_orders_only_returns_that_user():
    await storage.init_db()
    items = [{"title": "Товар 1", "price": 100000, "qty": 1}]
    await storage.save_order(1, "alice", items, total=100000)
    await storage.save_order(2, "bob", items, total=100000)

    orders = await storage.get_user_orders(1)
    assert len(orders) == 1
    assert orders[0]["user_id"] == 1


@pytest.mark.asyncio
async def test_set_order_status_and_get_by_status():
    await storage.init_db()
    items = [{"title": "Товар 1", "price": 100000, "qty": 1}]
    order_id = await storage.save_order(1, "alice", items, total=100000)

    assert any(o["id"] == order_id for o in await storage.get_orders_by_status("new"))

    await storage.set_order_status(order_id, "done")

    assert (await storage.get_order(order_id))["status"] == "done"
    assert not any(o["id"] == order_id for o in await storage.get_orders_by_status("new"))
    assert any(o["id"] == order_id for o in await storage.get_orders_by_status("done"))


@pytest.mark.asyncio
async def test_get_stats():
    await storage.init_db()
    items = [{"title": "Товар 1", "price": 100000, "qty": 1}]
    order_id = await storage.save_order(1, "alice", items, total=100000)
    await storage.save_order(2, "bob", items, total=150000)
    await storage.set_order_status(order_id, "done")

    stats = await storage.get_stats()
    assert stats["orders_total"] == 2
    assert stats["revenue"] == 250000
    assert stats["orders_by_status"] == {"done": 1, "new": 1}
