import os

from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Переменная окружения {name} не задана — проверь файл .env")
    return value


BOT_TOKEN = _require("BOT_TOKEN")
WEBAPP_URL = _require("WEBAPP_URL")

ADMIN_IDS = {int(part.strip()) for part in _require("ADMIN_IDS").split(",") if part.strip()}

SHOP_NAME = os.environ.get("SHOP_NAME", "Наш магазин")

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "8080"))

# Цены в копейках — сумма заказа всегда считается на сервере, клиенту доверять нельзя.
PRODUCT_SEED = [
    {
        "title": "Классический набор",
        "description": "Базовый вариант, подходит для начала",
        "price": 129000,
        "emoji": "📦",
        "category": "Наборы",
    },
    {
        "title": "Расширенный набор",
        "description": "Больше позиций, выгоднее по цене за единицу",
        "price": 249000,
        "emoji": "🎁",
        "category": "Наборы",
    },
    {
        "title": "Premium набор",
        "description": "Максимальная комплектация",
        "price": 399000,
        "emoji": "💎",
        "category": "Наборы",
    },
    {
        "title": "Консультация",
        "description": "30 минут созвона, разбор вашей задачи",
        "price": 150000,
        "emoji": "💬",
        "category": "Услуги",
    },
    {
        "title": "Экспресс-доработка",
        "description": "Срочная правка в течение суток",
        "price": 200000,
        "emoji": "⚡",
        "category": "Услуги",
    },
    {
        "title": "Подарочный сертификат",
        "description": "Можно передать другому человеку",
        "price": 100000,
        "emoji": "🎟",
        "category": "Другое",
    },
]
