from __future__ import annotations

from html import escape

from database.models import UserProfile


def format_subscribers(value: int) -> str:
    return f"{value:,}".replace(",", " ")

REQUEST_LABELS = {
    "promo": "📢 взаимопиар",
    "activity": "❤️ взаимная активность",
}


def format_profile(profile: UserProfile, title: str = "🪪 Анкета") -> str:
    username = f"@{escape(profile.username)}" if profile.username else "не указан"
    return (
        f"<b>{title}</b>\n\n"
        f"<b>🎨 Канал:</b> {escape(profile.channel_name)}\n"
        f"<b>🔗 Ссылка:</b> {escape(profile.channel_link)}\n"
        f"<b>👤 Автор:</b> {username}\n"
        f"<b>🌊 Аудитория:</b> {format_subscribers(profile.subscribers)} подписчиков\n"
        f"<b>🌓 Контент:</b> {escape(profile.content_type)}\n"
        f"<b>🏷 Теги:</b> {escape(profile.tags)}\n\n"
        f"<b>Описание</b>\n{escape(profile.description)}\n\n"
        f"<b>🖼 Примеры артов</b>\n{escape(profile.art_examples)}"
    )


def format_match_card(profile: UserProfile, index: int, total: int) -> str:
    return format_profile(profile, title=f"🔎 Найдено: {index}/{total}")


def contact_line(profile: UserProfile) -> str:
    username = f"@{escape(profile.username)}" if profile.username else "username не указан"
    return f"{escape(profile.channel_name)} — {username}\n{escape(profile.channel_link)}"
