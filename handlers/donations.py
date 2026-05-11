from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, LabeledPrice, Message, PreCheckoutQuery, ReplyKeyboardRemove

from database.db import Database
from keyboards.donations import donations_keyboard
from keyboards.reply import SUPPORT_BUTTON, main_reply_keyboard
from states.donations import DonationForm

router = Router(name="donations")
logger = logging.getLogger(__name__)

STARS_CURRENCY = "XTR"
DONATION_AMOUNTS = {50, 100, 250}
MIN_CUSTOM_AMOUNT = 1
MAX_CUSTOM_AMOUNT = 2500


@router.message(Command("support"))
@router.message(F.text == SUPPORT_BUTTON)
async def support_message(message: Message, db: Database) -> None:
    await _send_support_intro(message, db)


@router.callback_query(F.data == "donation:open")
async def support_callback(callback: CallbackQuery, db: Database) -> None:
    await _send_support_intro(callback.message, db)
    await callback.answer()


@router.callback_query(F.data.startswith("donation:amount:"))
async def donation_amount(callback: CallbackQuery) -> None:
    amount = int(callback.data.split(":")[-1])
    if amount not in DONATION_AMOUNTS:
        await callback.answer("Не удалось выбрать сумму. Попробуйте ещё раз.", show_alert=True)
        return
    await _send_donation_invoice(callback.message, callback.from_user.id, amount)
    await callback.answer()


@router.callback_query(F.data == "donation:custom")
async def custom_donation(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(DonationForm.custom_amount)
    await callback.message.answer(
        "Напишите сумму доната в Stars числом ✨\n\n"
        f"Можно отправить от {MIN_CUSTOM_AMOUNT} до {MAX_CUSTOM_AMOUNT} Stars.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await callback.answer()


@router.message(DonationForm.custom_amount)
async def process_custom_amount(message: Message, state: FSMContext, db: Database) -> None:
    text = (message.text or "").strip().replace(" ", "")
    if not text.isdigit():
        await message.answer("Пожалуйста, отправьте сумму числом, например: 150.")
        return

    amount = int(text)
    if amount < MIN_CUSTOM_AMOUNT or amount > MAX_CUSTOM_AMOUNT:
        await message.answer(f"Выберите сумму от {MIN_CUSTOM_AMOUNT} до {MAX_CUSTOM_AMOUNT} Stars.")
        return

    await state.clear()
    await _send_donation_invoice(message, message.from_user.id, amount)
    await message.answer(
        "Нижняя панель снова доступна. Донат можно оплатить в invoice выше, когда вам удобно.",
        reply_markup=main_reply_keyboard(has_profile=await db.get_user(message.from_user.id) is not None),
    )


@router.pre_checkout_query()
async def pre_checkout_query(pre_checkout: PreCheckoutQuery) -> None:
    # Telegram requires answering every pre-checkout query within 10 seconds.
    if not pre_checkout.invoice_payload.startswith("donation:"):
        await pre_checkout.answer(ok=False, error_message="Платёж не распознан. Попробуйте открыть поддержку заново.")
        return
    await pre_checkout.answer(ok=True)


@router.message(F.successful_payment)
async def successful_payment(message: Message, db: Database) -> None:
    payment = message.successful_payment
    await db.create_donation(
        user_id=message.from_user.id,
        amount=payment.total_amount,
        currency=payment.currency,
    )
    supporters_count = await db.get_donation_supporters_count()
    logger.info(
        "Donation received: user_id=%s amount=%s currency=%s payload=%s",
        message.from_user.id,
        payment.total_amount,
        payment.currency,
        payment.invoice_payload,
    )
    await message.answer(
        "💛 Спасибо за поддержку Makondo Search!\n\n"
        "Ваш донат помогает развивать уютный поиск для художников, улучшать рекомендации и бережно поддерживать сервис.\n\n"
        f"Проект поддержали <b>{supporters_count}</b> человек.",
        reply_markup=main_reply_keyboard(has_profile=await db.get_user(message.from_user.id) is not None),
    )


async def _send_support_intro(message: Message, db: Database) -> None:
    supporters_count = await db.get_donation_supporters_count()
    await message.answer(
        "Makondo Search развивается благодаря поддержке художников ❤️\n\n"
        "Если бот оказался полезным, можно отправить добровольный донат в Telegram Stars. "
        "Это не обязательно — просто тёплый способ сказать проекту «спасибо».\n\n"
        f"Проект поддержали <b>{supporters_count}</b> человек.",
        reply_markup=donations_keyboard(),
    )


async def _send_donation_invoice(message: Message, user_id: int, amount: int) -> None:
    await message.answer_invoice(
        title="Поддержать Makondo Search",
        description="Добровольный донат на развитие сервиса для художников 💛",
        payload=f"donation:{user_id}:{amount}",
        provider_token="",
        currency=STARS_CURRENCY,
        prices=[LabeledPrice(label=f"Поддержка Makondo Search — {amount} Stars", amount=amount)],
    )
