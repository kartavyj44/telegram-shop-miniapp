from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from .config import ADMIN_IDS
from .storage import ORDER_STATUS_LABELS, get_order, get_orders_by_status, get_stats, set_order_status

router = Router()
router.message.filter(F.from_user.id.in_(ADMIN_IDS))
router.callback_query.filter(F.from_user.id.in_(ADMIN_IDS))


def order_done_keyboard(order_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✅ Выполнено", callback_data=f"order:done:{order_id}")]]
    )


def _format_order(order: dict) -> str:
    status = ORDER_STATUS_LABELS.get(order["status"], order["status"])
    return f"Заказ №{order['id']} — {order['total'] / 100:.0f} ₽ — {status}"


@router.message(Command("help"))
async def admin_help(message: Message) -> None:
    await message.answer("/orders — новые заказы\n/stats — статистика и выручка")


@router.message(Command("orders"))
async def list_new_orders(message: Message) -> None:
    orders = await get_orders_by_status("new")
    if not orders:
        await message.answer("Новых заказов нет.")
        return
    for order in orders:
        await message.answer(_format_order(order), reply_markup=order_done_keyboard(order["id"]))


@router.message(Command("stats"))
async def show_stats(message: Message) -> None:
    data = await get_stats()
    lines = [f"Заказов всего: {data['orders_total']}", f"Выручка: {data['revenue'] / 100:.0f} ₽"]
    for status, count in data["orders_by_status"].items():
        lines.append(f"  {ORDER_STATUS_LABELS.get(status, status)}: {count}")
    await message.answer("\n".join(lines))


@router.callback_query(F.data.startswith("order:done:"))
async def mark_done(callback: CallbackQuery) -> None:
    order_id = int(callback.data.split(":")[-1])
    order = await get_order(order_id)
    if not order:
        await callback.answer("Заказ не найден", show_alert=True)
        return
    if order["status"] == "done":
        await callback.answer("Уже отмечен выполненным", show_alert=True)
        return

    await set_order_status(order_id, "done")
    order["status"] = "done"
    await callback.message.edit_text(_format_order(order))
    await callback.answer("Готово")
