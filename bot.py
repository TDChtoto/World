from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config.settings import load_settings
from database.db import Database
from handlers import common, donations, profile, search
from middlewares.basic import BasicChecksMiddleware


def setup_logging(level: str) -> None:
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


async def main() -> None:
    settings = load_settings()
    setup_logging(settings.log_level)

    db = Database(settings.database_path)
    await db.init()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )
    dp = Dispatcher(storage=MemoryStorage())
    middleware = BasicChecksMiddleware(db)
    dp.message.middleware(middleware)
    dp.callback_query.middleware(middleware)

    dp.include_router(common.router)
    dp.include_router(profile.router)
    dp.include_router(search.router)
    dp.include_router(donations.router)

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Открыть Makondo Search"),
            BotCommand(command="menu", description="Главное меню"),
            BotCommand(command="profile", description="Моя анкета"),
            BotCommand(command="search", description="Найти людей"),
            BotCommand(command="support", description="Поддержать проект"),
            BotCommand(command="cancel", description="Отменить заполнение анкеты"),
        ]
    )

    logging.getLogger(__name__).info("Makondo Search bot started")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
