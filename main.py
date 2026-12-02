import asyncio
import os
import sys
from dotenv import load_dotenv

# UTF-8 кодировка для консолей Windows
if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Загрузка переменных окружения
load_dotenv()

# Добавление корневой директории в sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage

from database.sqlite import (
    init_db, active_sessions, save_active_sessions, load_active_sessions,
    load_messages, load_selected_groups, load_available_groups, load_settings
)
from core.bot import register_handlers
from utils.config import SESSION_DIR, DATABASE_PATH, BOT_TOKEN
from utils.logger import logger

async def sync_sessions_with_db():
    """Безопасная синхронизация .session файлов с базой данных."""
    try:
        if not os.path.exists(SESSION_DIR):
            os.makedirs(SESSION_DIR, exist_ok=True)
            return

        db_phones = load_active_sessions()
        for phone in db_phones:
            if phone not in active_sessions:
                active_sessions.append(phone)

        save_active_sessions()
    except Exception as e:
        logger.error(f"Ошибка при синхронизации сессий: {e}")

async def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не найден в .env файле! Пожалуйста, добавьте BOT_TOKEN в .env")

    # Инициализация бота с безопасным парсингом HTML
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)

    # Регистрация обработчиков
    register_handlers(dp, bot)
    logger.info("Обработчики бота успешно зарегистрированы")

    # Инициализация базы данных
    init_db()

    # Загрузка сессий и настроек
    await sync_sessions_with_db()
    load_settings()

    for phone in list(active_sessions):
        load_available_groups(phone)
        load_selected_groups(phone)
        load_messages(phone)

    # Проверка прав доступа к директориям
    for directory in [SESSION_DIR, os.path.dirname(DATABASE_PATH)]:
        try:
            os.makedirs(directory, exist_ok=True)
        except Exception as e:
            logger.error(f"Ошибка создания директории {directory}: {e}")

    try:
        bot_info = await bot.get_me()
        logger.info(f"Бот успешно авторизован: @{bot_info.username}")
        logger.info("Запуск polling бота...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"Ошибка в работе бота: {e}")
        raise
    finally:
        try:
            await bot.session.close()
        except Exception:
            pass
        logger.info("Сессия бота закрыта")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"Аварийная остановка бота: {e}")
    finally:
        logger.info("Работа бота завершена")