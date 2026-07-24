from aiogram.utils.web_app import WebAppInitData, safe_parse_webapp_init_data

from .config import BOT_TOKEN


def parse_init_data(init_data: str) -> WebAppInitData:
    """Validate and parse Telegram Web App initData. Raises ValueError if the signature is invalid."""
    return safe_parse_webapp_init_data(BOT_TOKEN, init_data)
