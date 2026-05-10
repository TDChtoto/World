from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.types import CallbackQuery

from database.db import Database
from handlers.texts import REQUEST_LABELS, contact_line, format_match_card, format_profile
from keyboards.search import request_decision_keyboard, result_card_keyboard
from matchmaking.service import find_matches

router = Router(name="search")
logger = logging.getLogger(__name__)


@router.callback_query(F.data == "search:start")
async def start_search(callback: CallbackQuery, db: Database) -> None:
    profile = await db.get_user(callback.from_user.id)
    if not profile:
        await callback.message.edit_text(
            "Чтобы найти людей, сначала нужна ваша анкета. Нажмите «Создать анкету» в меню ✨"
        )
        await callback.answer()
        return

    candidates = await db.list_users_except(callback.from_user.id)
    matches = find_matches(profile, candidates)
    if not matches:
        await callback.message.edit_text(
            "Пока не нашлось подходящих анкет. Загляните позже — Makondo будет расти 🌱"
        )
        await callback.answer()
        return

    await callback.message.edit_text(
        f"Нашлось анкет: <b>{len(matches)}</b>. Показываю лучшие совпадения по тегам и размеру аудитории ✦"
    )
    for index, match in enumerate(matches, start=1):
        await callback.message.answer(
            format_match_card(match, index, len(matches)),
            reply_markup=result_card_keyboard(match.telegram_id),
        )
    await callback.answer(f"Нашлось анкет: {len(matches)}")


@router.callback_query(F.data == "search:skip")
async def skip_card(callback: CallbackQuery) -> None:
    await callback.answer("Карточка пропущена. Запустите поиск снова, чтобы увидеть другие анкеты.")


@router.callback_query(F.data.startswith("request:promo:") | F.data.startswith("request:activity:"))
async def create_collaboration_request(callback: CallbackQuery, db: Database) -> None:
    _, request_type, receiver_raw = callback.data.split(":")
    sender = await db.get_user(callback.from_user.id)
    receiver = await db.get_user(int(receiver_raw))

    if not sender or not receiver:
        await callback.answer("Анкета не найдена. Попробуйте обновить поиск.", show_alert=True)
        return

    request_id = await db.create_request(sender.telegram_id, receiver.telegram_id, request_type)
    label = REQUEST_LABELS[request_type]
    await callback.answer("Запрос отправлен ✨", show_alert=False)
    await callback.message.answer(
        f"Запрос на {label} отправлен каналу <b>{receiver.channel_name}</b>."
    )

    try:
        await callback.bot.send_message(
            receiver.telegram_id,
            "<b>Новый запрос в Makondo Search</b>\n\n"
            f"Канал <b>{sender.channel_name}</b> хочет предложить: {label}.\n\n"
            f"{format_profile(sender, 'Кто отправил запрос')}",
            reply_markup=request_decision_keyboard(request_id),
        )
    except (TelegramForbiddenError, TelegramBadRequest) as exc:
        logger.warning("Could not notify receiver %s: %s", receiver.telegram_id, exc)
        await callback.message.answer(
            "Не удалось доставить уведомление пользователю. Возможно, он не запускал бота или заблокировал его."
        )


@router.callback_query(F.data.startswith("request:accept:") | F.data.startswith("request:decline:"))
async def decide_request(callback: CallbackQuery, db: Database) -> None:
    _, action, request_raw = callback.data.split(":")
    request = await db.get_request(int(request_raw))
    if not request or request.receiver_id != callback.from_user.id:
        await callback.answer("Этот запрос недоступен.", show_alert=True)
        return
    if request.status != "pending":
        await callback.answer("Запрос уже обработан.", show_alert=True)
        return

    sender = await db.get_user(request.sender_id)
    receiver = await db.get_user(request.receiver_id)
    if not sender or not receiver:
        await callback.answer("Одна из анкет больше не доступна.", show_alert=True)
        return

    if action == "decline":
        await db.update_request_status(request.id, "declined")
        await callback.message.edit_text("Запрос отклонён. Спасибо, что ответили бережно.")
        await callback.bot.send_message(sender.telegram_id, f"Канал <b>{receiver.channel_name}</b> отклонил ваш запрос.")
        await callback.answer()
        return

    await db.update_request_status(request.id, "accepted")
    label = REQUEST_LABELS[request.request_type]
    receiver_contacts = contact_line(receiver)
    sender_contacts = contact_line(sender)

    await callback.message.edit_text(
        f"Вы приняли запрос на {label}. Контакты отправлены обеим сторонам ✨\n\n{sender_contacts}"
    )
    await callback.bot.send_message(
        sender.telegram_id,
        f"Ваш запрос на {label} принят!\n\n<b>Контакты партнёра:</b>\n{receiver_contacts}",
    )
    await callback.bot.send_message(
        receiver.telegram_id,
        f"<b>Ваши контакты для связи:</b>\n{sender_contacts}",
    )
    await callback.answer("Готово")
