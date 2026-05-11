from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from database.models import DEFAULT_STATUS

STATUS_OPTIONS: dict[str, str] = {
    "promo": "🎨 Ищу взаимопиар",
    "activity": "❤️ Ищу взаимную активность",
    "collaboration": "🤝 Ищу коллаборации",
    "friends": "👥 Ищу друзей-художников",
    "feedback": "📚 Ищу советы и фидбек",
    "inactive": "🚫 Сейчас не ищу сотрудничество",
}


def status_label(status: str | None) -> str:
    return STATUS_OPTIONS.get(status or DEFAULT_STATUS, STATUS_OPTIONS[DEFAULT_STATUS])


def status_keyboard(prefix: str) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, label in STATUS_OPTIONS.items():
        builder.button(text=label, callback_data=f"{prefix}:{key}")
    builder.button(text="⬅️ Назад", callback_data="form:back" if prefix == "form:status" else "profile:show")
    builder.adjust(1)
    return builder.as_markup()
