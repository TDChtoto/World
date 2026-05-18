from __future__ import annotations

import re

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from database.db import Database
from database.models import UserProfile
from handlers.texts import format_profile
from keyboards.main import back_cancel_keyboard, delete_profile_keyboard, form_navigation_keyboard, profile_keyboard
from keyboards.audience import AUDIENCE_RANGES, audience_key_for_number, audience_keyboard, audience_label
from keyboards.content import CONTENT_TAGS, content_label, content_tags_keyboard, content_type_for_tag
from keyboards.reply import CREATE_PROFILE_BUTTON, EDIT_PROFILE_BUTTON, PROFILE_BUTTON, main_reply_keyboard
from keyboards.status import DEFAULT_STATUS, STATUS_OPTIONS, status_keyboard, status_label
from states.profile import ProfileForm

router = Router(name="profile")

STATE_ORDER = [
    ProfileForm.channel_name,
    ProfileForm.channel_link,
    ProfileForm.description,
    ProfileForm.subscribers,
    ProfileForm.tags,
    ProfileForm.content_type,
    ProfileForm.status,
    ProfileForm.art_examples,
]

PROMPTS = {
    ProfileForm.channel_name.state: "Как называется ваш арт-канал?",
    ProfileForm.channel_link.state: "Отправьте ссылку на канал: @username или https://t.me/username",
    ProfileForm.description.state: "Коротко опишите стиль, тематику и формат канала.",
    ProfileForm.subscribers.state: "Выберите диапазон аудитории или отправьте примерное число подписчиков.",
    ProfileForm.tags.state: "Добавьте теги через запятую: портреты, adopt, фэнтези, анимация",
    ProfileForm.content_type.state: "Выберите основной content-тег анкеты:",
    ProfileForm.status.state: "Выберите основной статус анкеты — что вы сейчас ищете в Makondo?",
    ProfileForm.art_examples.state: "Пришлите ссылки на примеры артов или постов. Можно несколько ссылок одним сообщением.",
}

FIELD_LABELS = {
    "channel_name": "название канала",
    "channel_link": "ссылка",
    "description": "описание",
    "audience_range": "аудитория",
    "tags": "теги",
    "content_tags": "content-тег",
    "status": "статус",
    "art_examples": "примеры артов",
}

STATE_TO_FIELD = {
    ProfileForm.channel_name.state: "channel_name",
    ProfileForm.channel_link.state: "channel_link",
    ProfileForm.description.state: "description",
    ProfileForm.subscribers.state: "audience_range",
    ProfileForm.tags.state: "tags",
    ProfileForm.content_type.state: "content_tags",
    ProfileForm.status.state: "status",
    ProfileForm.art_examples.state: "art_examples",
}


@router.message(Command("profile"))
@router.message(F.text == PROFILE_BUTTON)
async def show_profile_message(message: Message, db: Database) -> None:
    await _send_profile(message, message.from_user.id, db)


@router.callback_query(F.data == "profile:show")
async def show_profile(callback: CallbackQuery, db: Database) -> None:
    profile = await db.get_user(callback.from_user.id)
    if not profile:
        await callback.message.edit_text("Пока анкеты нет. Давайте создадим её — это займёт пару минут ✨")
        await callback.answer()
        return
    reputation = await db.get_reputation(profile.telegram_id)
    await callback.message.edit_text(
        format_profile(profile, "🪪 Моя анкета", show_private=True, reputation=reputation),
        reply_markup=profile_keyboard(),
    )
    await callback.answer()


@router.message(F.text.in_({CREATE_PROFILE_BUTTON, EDIT_PROFILE_BUTTON}))
async def start_profile_form_message(message: Message, state: FSMContext, db: Database) -> None:
    await _start_profile_form_from_message(message, state, db)


@router.callback_query(F.data == "profile:edit")
async def start_profile_form(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await callback.message.answer(
        "На время заполнения анкеты убираю нижнюю панель, чтобы удобнее вводить текст.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await _prepare_profile_form(callback.from_user.id, callback.from_user.username, state, db)
    await _send_initial_form_prompt(callback.message, state)
    await callback.answer()


@router.callback_query(F.data == "profile:status")
async def change_status(callback: CallbackQuery, db: Database) -> None:
    profile = await db.get_user(callback.from_user.id)
    if not profile:
        await callback.answer("Сначала создайте анкету.", show_alert=True)
        return
    await callback.message.edit_text(
        "<b>🔄 Изменить статус</b>\n\n"
        "Выберите, что вы сейчас ищете. Статус будет виден в анкете и поможет поиску находить более близкие цели.",
        reply_markup=status_keyboard("profile:status:set"),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("profile:status:set:"))
async def set_profile_status(callback: CallbackQuery, db: Database) -> None:
    status = callback.data.split(":")[-1]
    if status not in STATUS_OPTIONS:
        await callback.answer("Не удалось выбрать статус. Попробуйте ещё раз.", show_alert=True)
        return
    await db.update_user_status(callback.from_user.id, status)
    await callback.message.edit_text(
        f"Статус обновлён ✨\n\n<b>🎯 Теперь в анкете:</b> {status_label(status)}",
        reply_markup=profile_keyboard(),
    )
    await callback.answer("Статус обновлён")


@router.callback_query(F.data == "profile:delete")
async def ask_delete_profile(callback: CallbackQuery, db: Database) -> None:
    profile = await db.get_user(callback.from_user.id)
    if not profile:
        await callback.answer("Анкета уже не найдена.", show_alert=True)
        return
    await callback.message.edit_text(
        "<b>Вы уверены, что хотите удалить анкету?</b>\n\n"
        "Это действие нельзя отменить. Анкета исчезнет из поиска, а связанные запросы будут удалены.",
        reply_markup=delete_profile_keyboard(),
    )
    await callback.answer()


@router.callback_query(F.data == "profile:delete:confirm")
async def confirm_delete_profile(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    await db.delete_user_profile(callback.from_user.id)
    await callback.message.edit_text("🗑 Ваша анкета была удалена")
    await callback.message.answer("Если захотите вернуться — создайте новую анкету через нижнюю панель.", reply_markup=main_reply_keyboard(False))
    await callback.answer("Анкета удалена")


@router.callback_query(F.data == "form:cancel")
async def cancel_form(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    profile = await db.get_user(callback.from_user.id)
    await callback.message.edit_text("Заполнение анкеты отменено. Возвращаю нижнюю панель меню.")
    await callback.message.answer("Главное меню доступно снизу.", reply_markup=main_reply_keyboard(has_profile=profile is not None))
    await callback.answer()


@router.callback_query(F.data == "form:keep")
async def keep_current_value(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await _go_to_next_state_from_keep(callback, state, db)


@router.callback_query(F.data == "form:back")
async def back_form(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    current = await state.get_state()
    states = [state_item.state for state_item in STATE_ORDER]
    if current not in states:
        await callback.answer("Некуда возвращаться", show_alert=False)
        return
    index = states.index(current)
    if index == 0:
        await state.clear()
        profile = await db.get_user(callback.from_user.id)
        await callback.message.edit_text("Заполнение анкеты закрыто. Возвращаю главное меню.")
        await callback.message.answer("Главное меню доступно снизу.", reply_markup=main_reply_keyboard(has_profile=profile is not None))
        await callback.answer()
        return
    previous_state = STATE_ORDER[index - 1]
    await state.set_state(previous_state)
    await _edit_form_prompt(callback, state, previous_state)
    await callback.answer()


@router.message(ProfileForm.channel_name)
async def process_channel_name(message: Message, state: FSMContext) -> None:
    text = _clean_text(message.text)
    if not text:
        await message.answer("Название не должно быть пустым. Например: «Makondo Art Lab».")
        return
    await state.update_data(channel_name=text[:120])
    await state.set_state(ProfileForm.channel_link)
    await _send_form_prompt(message, state, ProfileForm.channel_link)


@router.message(ProfileForm.channel_link)
async def process_channel_link(message: Message, state: FSMContext) -> None:
    text = _clean_text(message.text)
    if not text or not _is_valid_channel_link(text):
        await message.answer("Нужна корректная ссылка: @channel или https://t.me/channel.")
        return
    await state.update_data(channel_link=_normalize_channel_link(text))
    await state.set_state(ProfileForm.description)
    await _send_form_prompt(message, state, ProfileForm.description)


@router.message(ProfileForm.description)
async def process_description(message: Message, state: FSMContext) -> None:
    text = _clean_text(message.text)
    if not text or len(text) < 20:
        await message.answer("Добавьте чуть больше деталей: минимум 20 символов.")
        return
    await state.update_data(description=text[:900])
    await state.set_state(ProfileForm.subscribers)
    await _send_form_prompt(message, state, ProfileForm.subscribers)


@router.message(ProfileForm.subscribers)
async def process_subscribers(message: Message, state: FSMContext) -> None:
    text = _clean_text(message.text).replace(" ", "")
    if not text.isdigit():
        await message.answer("Отправьте количество подписчиков числом, например: 1200.")
        return
    subscribers = int(text)
    if subscribers > 100_000_000:
        await message.answer("Похоже, число слишком большое. Проверьте и отправьте ещё раз.")
        return
    await state.update_data(subscribers=subscribers, audience_range=audience_key_for_number(subscribers))
    await state.set_state(ProfileForm.tags)
    await _send_form_prompt(message, state, ProfileForm.tags)


@router.callback_query(ProfileForm.subscribers, F.data.startswith("form:audience:"))
async def process_audience_range(callback: CallbackQuery, state: FSMContext) -> None:
    audience_range = callback.data.split(":")[-1]
    if audience_range not in AUDIENCE_RANGES:
        await callback.answer("Не удалось выбрать диапазон. Попробуйте ещё раз.", show_alert=True)
        return
    await state.update_data(audience_range=audience_range, subscribers=AUDIENCE_RANGES[audience_range][1])
    await state.set_state(ProfileForm.tags)
    await _edit_form_prompt(callback, state, ProfileForm.tags)
    await callback.answer()


@router.message(ProfileForm.tags)
async def process_tags(message: Message, state: FSMContext) -> None:
    tags = Database.normalize_tags(_clean_text(message.text))
    if not tags:
        await message.answer("Нужен хотя бы один тег. Разделяйте теги запятыми.")
        return
    await state.update_data(tags=tags)
    await state.set_state(ProfileForm.content_type)
    await _send_form_prompt(message, state, ProfileForm.content_type)


@router.callback_query(ProfileForm.content_type, F.data.startswith("form:content:"))
async def process_content_type(callback: CallbackQuery, state: FSMContext) -> None:
    content_tag = callback.data.split(":")[-1]
    if content_tag not in CONTENT_TAGS:
        await callback.answer("Не удалось выбрать content-тег. Попробуйте ещё раз.", show_alert=True)
        return
    await state.update_data(content_tags=content_tag, content_type=content_type_for_tag(content_tag))
    await state.set_state(ProfileForm.status)
    await _edit_form_prompt(callback, state, ProfileForm.status)
    await callback.answer()


@router.message(ProfileForm.content_type)
async def content_type_text_fallback(message: Message, state: FSMContext) -> None:
    await message.answer("Пожалуйста, выберите content-тег кнопкой ниже.", reply_markup=_keyboard_for_state_with_data(ProfileForm.content_type.state, await state.get_data()))


@router.callback_query(ProfileForm.status, F.data.startswith("form:status:"))
async def process_status(callback: CallbackQuery, state: FSMContext) -> None:
    status = callback.data.split(":")[-1]
    if status not in STATUS_OPTIONS:
        await callback.answer("Не удалось выбрать статус. Попробуйте ещё раз.", show_alert=True)
        return
    await state.update_data(status=status)
    await state.set_state(ProfileForm.art_examples)
    await _edit_form_prompt(callback, state, ProfileForm.art_examples)
    await callback.answer()


@router.message(ProfileForm.status)
async def status_text_fallback(message: Message, state: FSMContext) -> None:
    await message.answer("Пожалуйста, выберите статус кнопкой ниже.", reply_markup=_keyboard_for_state_with_data(ProfileForm.status.state, await state.get_data()))


@router.message(ProfileForm.art_examples)
async def process_art_examples(message: Message, state: FSMContext, db: Database) -> None:
    text = _clean_text(message.text)
    if not text:
        await message.answer("Добавьте хотя бы одну ссылку на пример артов или постов.")
        return
    await state.update_data(art_examples=text[:1000])
    await _save_profile_from_state(message, message.from_user.id, message.from_user.username, state, db)


async def _send_profile(message: Message, telegram_id: int, db: Database) -> None:
    profile = await db.get_user(telegram_id)
    if not profile:
        await message.answer(
            "Пока анкеты нет. Нажмите «Создать анкету» на нижней панели — это займёт пару минут ✨",
            reply_markup=main_reply_keyboard(has_profile=False),
        )
        return
    reputation = await db.get_reputation(profile.telegram_id)
    await message.answer(format_profile(profile, "🪪 Моя анкета", show_private=True, reputation=reputation), reply_markup=profile_keyboard())


async def _start_profile_form_from_message(message: Message, state: FSMContext, db: Database) -> None:
    await message.answer("На время заполнения анкеты убираю нижнюю панель, чтобы удобнее вводить текст.", reply_markup=ReplyKeyboardRemove())
    await _prepare_profile_form(message.from_user.id, message.from_user.username, state, db)
    await _send_initial_form_prompt(message, state)


async def _prepare_profile_form(telegram_id: int, username: str | None, state: FSMContext, db: Database) -> None:
    profile = await db.get_user(telegram_id)
    if profile:
        await state.update_data(
            channel_name=profile.channel_name,
            channel_link=profile.channel_link,
            description=profile.description,
            subscribers=profile.subscribers,
            audience_range=profile.audience_range,
            tags=profile.tags,
            content_type=profile.content_type,
            content_tags=profile.content_tags,
            status=profile.status,
            art_examples=profile.art_examples,
            donation_total=profile.donation_total,
            edit_existing=True,
        )
    else:
        await state.update_data(edit_existing=False, donation_total=0)
    await state.update_data(username=username)
    await state.set_state(ProfileForm.channel_name)


async def _send_initial_form_prompt(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    sent = await message.answer(
        "<b>Создание анкеты Makondo</b>\n\n"
        "Можно в любой момент нажать «Назад» или написать /cancel.\n\n"
        + _prompt_text(ProfileForm.channel_name.state, data),
        reply_markup=_keyboard_for_state_with_data(ProfileForm.channel_name.state, data),
    )
    await state.update_data(prompt_message_id=sent.message_id)


def _has_current_value(data: dict, state_name: str) -> bool:
    field = STATE_TO_FIELD.get(state_name)
    return bool(field and data.get("edit_existing") and data.get(field) not in (None, ""))


def _display_value(field: str, value, data: dict | None = None) -> str:
    if field == "status":
        return status_label(value)
    if field == "audience_range":
        return audience_label(value, int(data.get("subscribers", 0)) if data else None)
    if field == "content_tags":
        return content_label(value)
    return str(value)


def _prompt_text(state_name: str, data: dict) -> str:
    field = STATE_TO_FIELD.get(state_name)
    if field and _has_current_value(data, state_name):
        return (
            f"<b>Текущее {FIELD_LABELS[field]}:</b>\n"
            f"{_display_value(field, data[field], data)}\n\n"
            f"{PROMPTS[state_name]}\n"
            "или нажмите «⏭ Оставить текущее»."
        )
    return PROMPTS[state_name]


def _keyboard_for_state_with_data(state_name: str, data: dict):
    allow_keep = _has_current_value(data, state_name)
    if state_name == ProfileForm.subscribers.state:
        return audience_keyboard(allow_keep=allow_keep)
    if state_name == ProfileForm.content_type.state:
        return content_tags_keyboard(allow_keep=allow_keep)
    if state_name == ProfileForm.status.state:
        return status_keyboard("form:status", allow_keep=allow_keep)
    return form_navigation_keyboard(allow_keep=allow_keep)


async def _send_form_prompt(message: Message, state: FSMContext, state_item) -> None:
    data = await state.get_data()
    previous_prompt_id = data.get("prompt_message_id")
    if previous_prompt_id:
        try:
            await message.bot.delete_message(message.chat.id, previous_prompt_id)
        except Exception:
            pass
    sent = await message.answer(_prompt_text(state_item.state, data), reply_markup=_keyboard_for_state_with_data(state_item.state, data))
    await state.update_data(prompt_message_id=sent.message_id)


async def _edit_form_prompt(callback: CallbackQuery, state: FSMContext, state_item) -> None:
    data = await state.get_data()
    await callback.message.edit_text(_prompt_text(state_item.state, data), reply_markup=_keyboard_for_state_with_data(state_item.state, data))
    await state.update_data(prompt_message_id=callback.message.message_id)


async def _go_to_next_state_from_keep(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    current = await state.get_state()
    states = [state_item.state for state_item in STATE_ORDER]
    if current not in states:
        await callback.answer("Сейчас нечего оставлять.", show_alert=True)
        return
    index = states.index(current)
    if index >= len(STATE_ORDER) - 1:
        await _save_profile_from_state(callback.message, callback.from_user.id, callback.from_user.username, state, db)
        await callback.answer("Оставлено текущее")
        return
    next_state = STATE_ORDER[index + 1]
    await state.set_state(next_state)
    await _edit_form_prompt(callback, state, next_state)
    await callback.answer("Оставлено текущее")


async def _save_profile_from_state(message: Message, telegram_id: int, username: str | None, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    profile = UserProfile(
        telegram_id=telegram_id,
        username=username,
        channel_name=data["channel_name"],
        channel_link=data["channel_link"],
        description=data["description"],
        subscribers=int(data["subscribers"]),
        audience_range=data.get("audience_range", audience_key_for_number(int(data["subscribers"]))),
        tags=data["tags"],
        content_type=data.get("content_type", content_type_for_tag(data.get("content_tags", "sfw"))),
        content_tags=data.get("content_tags", "sfw"),
        art_examples=data["art_examples"],
        status=data.get("status", DEFAULT_STATUS),
        donation_total=int(data.get("donation_total", 0)),
    )
    await db.upsert_user(profile)
    await state.clear()
    reputation = await db.get_reputation(profile.telegram_id)
    await message.answer("Готово! Анкета сохранена и уже участвует в поиске ✨\n\n" + format_profile(profile, "🪪 Моя анкета", show_private=True, reputation=reputation), reply_markup=profile_keyboard())
    await message.answer("Нижняя панель снова доступна.", reply_markup=main_reply_keyboard(has_profile=True))


def _clean_text(text: str | None) -> str:
    return (text or "").strip()


def _is_valid_channel_link(value: str) -> bool:
    return bool(re.match(r"^@?[a-zA-Z0-9_]{5,}$", value.replace("@", "", 1))) or value.startswith("https://t.me/")


def _normalize_channel_link(value: str) -> str:
    if value.startswith("@"):
        return f"https://t.me/{value[1:]}"
    if re.match(r"^[a-zA-Z0-9_]{5,}$", value):
        return f"https://t.me/{value}"
    return value
