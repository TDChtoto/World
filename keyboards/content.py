from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

CONTENT_TAGS: dict[str, tuple[str, str]] = {
    "sfw": ("🟢 Полностью SFW", "SFW"),
    "sometimes_nsfw": ("🌙 Иногда NSFW", "NSFW"),
    "frequent_nsfw": ("🔞 Частый NSFW контент", "NSFW"),
    "artistic_nudity": ("🎨 Artistic nudity", "NSFW"),
    "mature_themes": ("⚠️ Mature themes", "NSFW"),
}


def content_label(key: str | None) -> str:
    return CONTENT_TAGS.get(key or "sfw", CONTENT_TAGS["sfw"])[0]


def content_type_for_tag(key: str | None) -> str:
    return CONTENT_TAGS.get(key or "sfw", CONTENT_TAGS["sfw"])[1]


def content_tags_keyboard(allow_keep: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for key, (label, _) in CONTENT_TAGS.items():
        builder.button(text=label, callback_data=f"form:content:{key}")
    if allow_keep:
        builder.button(text="⏭ Оставить текущее", callback_data="form:keep")
    builder.button(text="⬅️ Назад", callback_data="form:back")
    builder.button(text="❌ Отменить", callback_data="form:cancel")
    builder.adjust(1)
    return builder.as_markup()
