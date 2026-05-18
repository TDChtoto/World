from __future__ import annotations

from html import escape

from database.models import UserProfile
from keyboards.audience import audience_label
from keyboards.content import content_label
from keyboards.status import status_label

REQUEST_LABELS = {
    "promo": "📢 взаимопиар",
    "activity": "❤️ взаимная активность",
    "collab": "🤝 коллаборация",
}


def format_subscribers(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def format_supporter_badge(profile: UserProfile) -> str:
    if profile.donation_total <= 0:
        return ""
    return "<b>✦</b> Поддерживает Makondo Search\n"


def format_reputation(stats: tuple[int, int] | None) -> str:
    if stats is None:
        return ""
    likes, dislikes = stats
    total = likes + dislikes
    if total == 0:
        return "<b>⭐ Репутация:</b> пока нет оценок\n"
    return f"<b>⭐ Репутация:</b> 👍 {likes} / 👎 {dislikes}\n"


def format_profile(
    profile: UserProfile,
    title: str = "🪪 Анкета",
    *,
    show_private: bool = False,
    reputation: tuple[int, int] | None = None,
) -> str:
    """Format a profile.

    `show_private=False` deliberately hides the Telegram username/personal contact
    until both sides mutually agree to collaborate.
    """
    username_line = ""
    if show_private:
        username = f"@{escape(profile.username)}" if profile.username else "не указан"
        username_line = f"<b>👤 Контакт:</b> {username}\n"

    return (
        f"<b>{title}</b>\n\n"
        f"<b>🎨 Канал:</b> {escape(profile.channel_name)}\n"
        f"<b>🔗 Ссылка на канал:</b> {escape(profile.channel_link)}\n"
        f"{username_line}"
        f"<b>🌊 Аудитория:</b> {escape(audience_label(profile.audience_range, profile.subscribers))}\n"
        f"<b>🌓 Контент:</b> {escape(content_label(profile.content_tags))}\n"
        f"<b>🎯 Статус:</b> {escape(status_label(profile.status))}\n"
        f"{format_supporter_badge(profile)}"
        f"{format_reputation(reputation)}"
        f"<b>🏷 Теги:</b> {escape(profile.tags)}\n\n"
        f"<b>Описание</b>\n{escape(profile.description)}\n\n"
        f"<b>🖼 Примеры артов</b>\n{escape(profile.art_examples)}"
    )


def format_match_card(profile: UserProfile, index: int, total: int, reputation: tuple[int, int] | None = None) -> str:
    return format_profile(profile, title=f"🔎 Найдено: {index}/{total}", reputation=reputation)


def contact_line(profile: UserProfile) -> str:
    username = f"@{escape(profile.username)}" if profile.username else "username не указан"
    return f"{escape(profile.channel_name)} — {username}\n{escape(profile.channel_link)}"
