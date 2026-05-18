from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

AUDIENCE_RANGES: dict[str, tuple[str, int]] = {
    "lt_50": ("🌱 до 50", 25),
    "50_100": ("🎨 50–100", 75),
    "100_300": ("📈 100–300", 200),
    "300_1000": ("🚀 300–1000", 650),
    "1k_5k": ("🔥 1k–5k", 3000),
    "5k_plus": ("⭐ 5k+", 5000),
}


def audience_label(key: str | None, approximate: int | None = None) -> str:
    if key in AUDIENCE_RANGES:
        return AUDIENCE_RANGES[key][0]
    if approximate is not None:
        return f"≈ {approximate:,}".replace(",", " ")
    return "не указан"


def audience_key_for_number(value: int) -> str:
    if value < 50:
        return "lt_50"
    if value < 100:
        return "50_100"
    if value < 300:
        return "100_300"
    if value < 1000:
        return "300_1000"
    if value < 5000:
        return "1k_5k"
    return "5k_plus"


def audience_keyboard(allow_keep: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, (label, _) in AUDIENCE_RANGES.items():
        builder.button(text=label, callback_data=f"form:audience:{key}")
    if allow_keep:
        builder.button(text="⏭ Оставить текущее", callback_data="form:keep")
    builder.button(text="⬅️ Назад", callback_data="form:back")
    builder.button(text="❌ Отменить", callback_data="form:cancel")
    builder.adjust(2, 2, 2, 1, 1)
    return builder.as_markup()
