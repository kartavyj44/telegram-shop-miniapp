import asyncio
import logging
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import MenuButtonWebApp, WebAppInfo
from aiohttp import web

from .admin import router as admin_router
from .api import BOT_KEY, routes, setup_static_routes
from .config import BOT_TOKEN, HOST, PORT, WEBAPP_URL
from .handlers import router as customer_router
from .storage import init_db

LOG_DIR = Path(__file__).parent.parent / "logs"


def setup_logging() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(LOG_DIR / "bot.log", encoding="utf-8")],
    )


async def run_bot(bot: Bot) -> None:
    dp = Dispatcher()
    # admin_router первым: у него собственный фильтр по ADMIN_IDS, так что для админа его
    # /help перекрывает клиентский, а не-админам admin_router вообще не встанет на пути.
    dp.include_router(admin_router)
    dp.include_router(customer_router)
    await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text="Магазин", web_app=WebAppInfo(url=WEBAPP_URL)))
    await dp.start_polling(bot)


async def run_web(bot: Bot) -> None:
    app = web.Application()
    app[BOT_KEY] = bot
    app.add_routes(routes)
    setup_static_routes(app)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, HOST, PORT)
    await site.start()

    await asyncio.Event().wait()


async def main() -> None:
    setup_logging()
    await init_db()

    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await asyncio.gather(run_bot(bot), run_web(bot))


if __name__ == "__main__":
    asyncio.run(main())
