from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from database.db import Database
from keyboards.main import main_menu_keyboard

router = Router(name="common")


async def send_main_menu(message: Message, db: Database) -> None:
    profile = await db.get_user(message.from_user.id)
    await message.answer(
        "<b>Makondo Search</b> — уютный поиск арт-партнёров в Telegram.\n\n"
        "Здесь можно найти каналы для взаимопиара, взаимной активности и коллабораций.\n"
        "Выберите действие ниже ✦",
        reply_markup=main_menu_keyboard(has_profile=profile is not None),
    )


@router.message(CommandStart())
async def start(message: Message, db: Database) -> None:
    await send_main_menu(message, db)


@router.message(Command("menu"))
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
        "Выберите, что хочется сделать сегодня: найти арт-союзников или обновить анкету ✦",
        reply_markup=main_menu_keyboard(has_profile=profile is not None),
    )
    await callback.answer()
