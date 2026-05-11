from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_keyboard(has_profile: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🪪 Моя анкета", callback_data="profile:show")
    builder.button(text="🔎 Найти людей", callback_data="search:start")
    builder.button(text="💛 Поддержать проект", callback_data="donation:open")
    builder.button(text="✨ Создать анкету" if not has_profile else "✏️ Редактировать анкету", callback_data="profile:edit")
    builder.adjust(1)
    return builder.as_markup()


def profile_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✏️ Редактировать", callback_data="profile:edit")
    builder.button(text="🔄 Изменить статус", callback_data="profile:status")
    builder.button(text="🗑 Удалить анкету", callback_data="profile:delete")
    builder.button(text="⬅️ Назад", callback_data="menu:main")
    builder.adjust(1)
    return builder.as_markup()


def delete_profile_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ Да, удалить", callback_data="profile:delete:confirm")
    builder.button(text="❌ Отмена", callback_data="profile:show")
    builder.adjust(1)
    return builder.as_markup()


def content_type_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🌿 SFW", callback_data="form:content:SFW")
    builder.button(text="🌙 NSFW", callback_data="form:content:NSFW")
    builder.button(text="⬅️ Назад", callback_data="form:back")
    builder.adjust(2, 1)
    return builder.as_markup()


def back_cancel_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад", callback_data="form:back")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="form:cancel")],
        ]
    )
