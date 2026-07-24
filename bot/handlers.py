from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, Message, WebAppInfo

from .config import SHOP_NAME, WEBAPP_URL

router = Router()


def open_shop_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Открыть магазин", web_app=WebAppInfo(url=WEBAPP_URL))]]
    )


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        f"«{SHOP_NAME}» — каталог открывается прямо в Telegram.", reply_markup=open_shop_keyboard()
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "Открой магазин кнопкой ниже — каталог, корзина и история заказов внутри.",
        reply_markup=open_shop_keyboard(),
    )
