from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.db import Database
from keyboards.reply import BACK_TO_MENU_BUTTON, main_reply_keyboard

router = Router(name="common")


async def send_main_menu(message: Message, db: Database) -> None:
    profile = await db.get_user(message.from_user.id)
    await message.answer(
        "<b>Makondo Search</b> — уютный поиск арт-партнёров в Telegram.\n\n"
        "Нижняя панель всегда под рукой: можно открыть анкету, запустить поиск или вернуться в меню.\n"
        "А список главных команд доступен через кнопку команд рядом с полем ввода ✦",
        reply_markup=main_reply_keyboard(has_profile=profile is not None, can_continue=bool(profile and profile.browsing_position)),
    )


@router.message(CommandStart())
async def start(message: Message, db: Database) -> None:
    await send_main_menu(message, db)


@router.message(Command("menu"))
@router.message(F.text == BACK_TO_MENU_BUTTON)
async def menu(message: Message, db: Database) -> None:
    await send_main_menu(message, db)


@router.message(Command("cancel"))
async def cancel(message: Message, state: FSMContext, db: Database) -> None:
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("Сейчас нет активного заполнения анкеты.")
    else:
        await state.clear()
        await message.answer("Заполнение анкеты отменено. Возвращаю в главное меню.")
    await send_main_menu(message, db)


@router.callback_query(lambda c: c.data == "menu:main")
async def menu_callback(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    profile = await db.get_user(callback.from_user.id)
    await callback.message.edit_text(
        "<b>Makondo Search</b>\n\n"
        "Выберите, что хочется сделать сегодня: найти арт-союзников или обновить анкету ✦"
    )
    await callback.message.answer("Нижняя панель обновлена.", reply_markup=main_reply_keyboard(has_profile=profile is not None, can_continue=bool(profile and profile.browsing_position)))
    await callback.answer()
