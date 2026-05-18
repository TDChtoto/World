from __future__ import annotations

import logging
from html import escape

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message

from database.db import Database
from handlers.texts import REQUEST_LABELS, contact_line, format_match_card, format_profile
from keyboards.reply import CONTINUE_SEARCH_BUTTON, SEARCH_BUTTON, main_reply_keyboard
from keyboards.search import reputation_keyboard, request_decision_keyboard, result_card_keyboard
from matchmaking.service import find_matches

router = Router(name="search")
logger = logging.getLogger(__name__)


@router.message(Command("search"))
@router.message(F.text == SEARCH_BUTTON)
async def start_search_message(message: Message, db: Database) -> None:
    await _render_search_card(message, db, message.from_user.id, 0, edit=False)


@router.message(F.text == CONTINUE_SEARCH_BUTTON)
async def continue_search_message(message: Message, db: Database) -> None:
    profile = await db.get_user(message.from_user.id)
    await _render_search_card(message, db, message.from_user.id, profile.browsing_position if profile else 0, edit=False)


@router.callback_query(F.data == "search:start")
async def start_search(callback: CallbackQuery, db: Database) -> None:
    await _render_search_card(callback.message, db, callback.from_user.id, 0, edit=True)
    await callback.answer()


@router.callback_query(F.data.startswith("search:card:"))
async def paginate_search(callback: CallbackQuery, db: Database) -> None:
    index = int(callback.data.split(":")[-1])
    await _render_search_card(callback.message, db, callback.from_user.id, index, edit=True)
    await callback.answer()


@router.callback_query(F.data.startswith("request:promo:") | F.data.startswith("request:activity:") | F.data.startswith("request:collab:"))
async def create_collaboration_request(callback: CallbackQuery, db: Database) -> None:
    _, request_type, receiver_raw = callback.data.split(":")
    sender = await db.get_user(callback.from_user.id)
    receiver = await db.get_user(int(receiver_raw))

    if not sender or not receiver:
        await callback.answer("Анкета не найдена. Попробуйте обновить поиск.", show_alert=True)
        return

    db_request_type = "activity" if request_type == "collab" else request_type
    request_id = await db.create_request(sender.telegram_id, receiver.telegram_id, db_request_type)
    label = REQUEST_LABELS.get(request_type, "🤝 коллаборация")
    await callback.answer(
        f"Запрос на {label} отправлен. Продолжайте просмотр с этой карточки ✨",
        show_alert=False,
    )

    try:
        reputation = await db.get_reputation(sender.telegram_id)
        await callback.bot.send_message(
            receiver.telegram_id,
            "<b>Новый запрос в Makondo Search</b>\n\n"
            f"Канал <b>{escape(sender.channel_name)}</b> хочет предложить: {label}.\n"
            "Личные контакты отправителя скрыты до вашего согласия.\n\n"
            f"{format_profile(sender, 'Кто отправил запрос', reputation=reputation)}",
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
        await callback.bot.send_message(sender.telegram_id, f"Канал <b>{escape(receiver.channel_name)}</b> отклонил ваш запрос.")
        await callback.answer()
        return

    await db.update_request_status(request.id, "accepted")
    label = REQUEST_LABELS[request.request_type]
    receiver_contacts = contact_line(receiver)
    sender_contacts = contact_line(sender)

    await callback.message.edit_text(
        f"Вы приняли запрос на {label}. Теперь личные контакты раскрыты обеим сторонам ✨\n\n{sender_contacts}"
    )
    await callback.bot.send_message(
        sender.telegram_id,
        f"Ваш запрос на {label} принят!\n\n<b>Контакты партнёра:</b>\n{receiver_contacts}",
    )
    await callback.bot.send_message(
        receiver.telegram_id,
        f"<b>Ваши контакты для связи:</b>\n{sender_contacts}",
    )
    await callback.bot.send_message(
        sender.telegram_id,
        "После коллаборации оцените опыт — это формирует репутацию в Makondo Search.",
        reply_markup=reputation_keyboard(request.id, receiver.telegram_id),
    )
    await callback.bot.send_message(
        receiver.telegram_id,
        "После коллаборации оцените опыт — это формирует репутацию в Makondo Search.",
        reply_markup=reputation_keyboard(request.id, sender.telegram_id),
    )
    await callback.answer("Готово")


@router.callback_query(F.data.startswith("reputation:like:") | F.data.startswith("reputation:dislike:"))
async def vote_reputation(callback: CallbackQuery, db: Database) -> None:
    _, action, request_raw, target_raw = callback.data.split(":")
    value = 1 if action == "like" else -1
    ok = await db.add_reputation_vote(
        request_id=int(request_raw),
        voter_id=callback.from_user.id,
        target_id=int(target_raw),
        value=value,
    )
    if not ok:
        await callback.answer("Оценку можно оставить только по принятой коллаборации.", show_alert=True)
        return

    target = await db.get_user(int(target_raw))
    stats = await db.get_reputation(int(target_raw))
    label = "лайк" if value == 1 else "дизлайк"
    await callback.message.edit_text(
        f"Спасибо! Вы поставили {label} каналу <b>{escape(target.channel_name) if target else 'партнёра'}</b>.\n"
        f"Текущая репутация: 👍 {stats[0]} / 👎 {stats[1]}"
    )
    await callback.answer("Репутация обновлена")


async def _render_search_card(message: Message, db: Database, user_id: int, index: int, *, edit: bool) -> None:
    profile = await db.get_user(user_id)
    if not profile:
        await _send_or_edit(
            message,
            "Чтобы найти людей, сначала нужна ваша анкета. Нажмите «Создать анкету» на нижней панели ✨",
            edit=edit,
            reply_markup=None,
        )
        return

    matches = find_matches(profile, await db.list_users_except(user_id))
    if not matches:
        await _send_or_edit(
            message,
            "Пока не нашлось подходящих анкет. Загляните позже — Makondo будет расти 🌱",
            edit=edit,
            reply_markup=None,
        )
        return

    index = max(0, min(index, len(matches) - 1))
    await db.update_browsing_position(user_id, index)
    match = matches[index]
    reputation = await db.get_reputation(match.telegram_id)
    text = (
        "<b>🔎 Поиск анкет</b>\n"
        "Личные контакты скрыты до взаимного согласия.\n\n"
        + format_match_card(match, index + 1, len(matches), reputation=reputation)
    )
    await _send_or_edit(
        message,
        text,
        edit=edit,
        reply_markup=result_card_keyboard(match.telegram_id, index, len(matches)),
    )


async def _send_or_edit(message: Message, text: str, *, edit: bool, reply_markup=None) -> None:
    if edit:
        try:
            await message.edit_text(text, reply_markup=reply_markup)
            return
        except TelegramBadRequest:
            pass
    await message.answer(text, reply_markup=reply_markup)
