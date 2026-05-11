from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def donations_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="⭐ 50 Stars", callback_data="donation:amount:50")
    builder.button(text="⭐ 100 Stars", callback_data="donation:amount:100")
    builder.button(text="⭐ 250 Stars", callback_data="donation:amount:250")
    builder.button(text="⭐ Своя сумма", callback_data="donation:custom")
    builder.button(text="⬅️ В меню", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()
