import json
from pathlib import Path

import aiosqlite

from .config import PRODUCT_SEED

DB_PATH = Path(__file__).parent.parent / "shop.sqlite3"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    price INTEGER NOT NULL,
    emoji TEXT NOT NULL DEFAULT '🛍',
    category TEXT NOT NULL DEFAULT 'Другое',
    is_active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    username TEXT,
    items TEXT NOT NULL,
    total INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
"""

ORDER_STATUS_LABELS = {
    "new": "🆕 новый",
    "done": "🏁 выполнен",
}


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(_SCHEMA)
        await db.commit()

        async with db.execute("SELECT COUNT(*) FROM products") as cursor:
            (count,) = await cursor.fetchone()
        if count == 0:
            await db.executemany(
                "INSERT INTO products (title, description, price, emoji, category) VALUES (?, ?, ?, ?, ?)",
                [
                    (p["title"], p["description"], p["price"], p["emoji"], p["category"])
                    for p in PRODUCT_SEED
                ],
            )
            await db.commit()


async def list_products() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM products WHERE is_active = 1 ORDER BY id") as cursor:
            rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_products_by_ids(product_ids: list[int]) -> dict[int, dict]:
    if not product_ids:
        return {}

    placeholders = ",".join("?" for _ in product_ids)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            f"SELECT * FROM products WHERE id IN ({placeholders}) AND is_active = 1", product_ids
        ) as cursor:
            rows = await cursor.fetchall()
    return {row["id"]: dict(row) for row in rows}


async def save_order(user_id: int, username: str | None, items: list[dict], total: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO orders (user_id, username, items, total) VALUES (?, ?, ?, ?)",
            (user_id, username or "", json.dumps(items, ensure_ascii=False), total),
        )
        await db.commit()
        return cursor.lastrowid


async def get_order(order_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)) as cursor:
            row = await cursor.fetchone()
    return dict(row) if row else None


async def get_user_orders(user_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user_id,)
        ) as cursor:
            rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_orders_by_status(status: str) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM orders WHERE status = ? ORDER BY id DESC", (status,)
        ) as cursor:
            rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def get_all_orders() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM orders ORDER BY id DESC") as cursor:
            rows = await cursor.fetchall()
    return [dict(row) for row in rows]


async def set_order_status(order_id: int, status: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
        await db.commit()


async def get_stats() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT COUNT(*) FROM orders") as cursor:
            (orders_total,) = await cursor.fetchone()
        async with db.execute("SELECT COALESCE(SUM(total), 0) FROM orders") as cursor:
            (revenue,) = await cursor.fetchone()
        async with db.execute("SELECT status, COUNT(*) FROM orders GROUP BY status") as cursor:
            by_status = dict(await cursor.fetchall())
    return {"orders_total": orders_total, "revenue": revenue, "orders_by_status": by_status}
