from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def result_card_keyboard(target_id: int, index: int, total: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📢 Взаимопиар", callback_data=f"request:promo:{target_id}")
    builder.button(text="❤️ Активность", callback_data=f"request:activity:{target_id}")
    builder.button(text="🤝 Коллаб", callback_data=f"request:collab:{target_id}")
    if total > 1:
        builder.button(text="⬅️ Назад", callback_data=f"search:card:{max(index - 1, 0)}")
        builder.button(text="➡️ Далее", callback_data=f"search:card:{min(index + 1, total - 1)}")
    builder.button(text="🏠 Главное меню", callback_data="menu:main")
    builder.adjust(1, 2, 1)
    return builder.as_markup()


def request_decision_keyboard(request_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Принять", callback_data=f"request:accept:{request_id}")
    builder.button(text="❌ Отклонить", callback_data=f"request:decline:{request_id}")
    builder.adjust(2)
    return builder.as_markup()


def reputation_keyboard(request_id: int, target_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="👍 Всё прошло отлично", callback_data=f"reputation:like:{request_id}:{target_id}")
    builder.button(text="👎 Был неприятный опыт", callback_data=f"reputation:dislike:{request_id}:{target_id}")
    builder.adjust(1)
    return builder.as_markup()
