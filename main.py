"""
Точка входа в приложение
Запускает бота, инициализирует БД и планировщик
"""

import asyncio
import logging
import sys
from datetime import datetime
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from config import BOT_TOKEN
from database import Database
from handlers import router, db

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


async def main():
    """Главная точка входа"""
    logger.info("🚀 Запуск бота для управления задачами...")

    # Инициализация базы данных
    await db.init()
    logger.info("✅ База данных инициализирована")

    # Создание бота
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML")
    )

    # Создание диспетчера
    dp = Dispatcher()
    dp.include_router(router)

    # Запуск поллинга
    try:
        logger.info("🤖 Бот готов к работе!")
        await dp.start_polling(bot, skip_updates=True)
    finally:
        await db.close()
        await bot.session.close()
        logger.info("👋 Бот остановлен")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("👋 Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}")
        sys.exit(1)