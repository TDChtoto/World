from aiogram.types import KeyboardButton, ReplyKeyboardMarkup


PROFILE_BUTTON = "🪪 Моя анкета"
SEARCH_BUTTON = "🔎 Найти людей"
SUPPORT_BUTTON = "💛 Поддержать проект"
CREATE_PROFILE_BUTTON = "✨ Создать анкету"
EDIT_PROFILE_BUTTON = "✏️ Редактировать анкету"
BACK_TO_MENU_BUTTON = "⬅️ В главное меню"
CONTINUE_SEARCH_BUTTON = "▶️ Продолжить просмотр"


def main_reply_keyboard(has_profile: bool = False, include_back: bool = False, can_continue: bool = False) -> ReplyKeyboardMarkup:
    """Persistent bottom navigation keyboard for regular bot actions."""
    profile_action = EDIT_PROFILE_BUTTON if has_profile else CREATE_PROFILE_BUTTON
    keyboard = [
        [KeyboardButton(text=PROFILE_BUTTON), KeyboardButton(text=SEARCH_BUTTON)],
    ]
    if can_continue:
        keyboard.append([KeyboardButton(text=CONTINUE_SEARCH_BUTTON)])
    keyboard.extend([
        [KeyboardButton(text=SUPPORT_BUTTON)],
        [KeyboardButton(text=profile_action)],
    ])
    if include_back:
        keyboard.append([KeyboardButton(text=BACK_TO_MENU_BUTTON)])
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        input_field_placeholder="Выберите действие в Makondo Search",
        is_persistent=True,
    )
