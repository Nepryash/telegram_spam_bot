# core/bot.py
import asyncio
import os
import html
import random
import re
from datetime import datetime, timedelta
from aiogram import types, Dispatcher, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from telethon import TelegramClient
from telethon.errors import (
    SessionPasswordNeededError, PhoneCodeExpiredError,
    PhoneCodeInvalidError, PhoneCodeEmptyError, PhoneNumberInvalidError,
    PasswordHashInvalidError, FloodWaitError
)
from utils.config import SESSION_DIR, PHOTO_DIR, ADMIN_IDS
from utils.logger import logger
from utils.i18n import t, LANGUAGES
from database.sqlite import (
    active_sessions, available_groups, selected_groups, message_lists,
    sending_mode, sending_interval, current_language,
    load_messages, save_messages, load_selected_groups, save_selected_groups,
    load_available_groups, save_available_groups, update_account_username,
    save_active_sessions, load_reports, get_reports_count, clear_reports,
    save_settings, save_report, delete_account_data,
    get_bot_password, set_bot_password, add_authorized_user, remove_authorized_user, is_user_authorized_in_db,
    save_scheduler_settings, load_scheduler_settings, get_daily_sent_count
)
from core.client import create_telegram_client, send_message
from core.group_manager import (
    select_all_page_groups, deselect_all_page_groups,
    copy_selection_to_account, get_accounts_with_similar_groups,
    build_groups_keyboard, sync_telegram_dialogs, is_writable_entity
)
from utils.spintax import randomize_message

# Состояния FSM
class AuthStates(StatesGroup):
    WaitingPassword = State()
    SettingNewPassword = State()

class AddAccount(StatesGroup):
    WaitingPhone = State()
    WaitingCode = State()
    WaitingPassword = State()

class AddMessage(StatesGroup):
    WaitingText = State()

class StartSpamming(StatesGroup):
    SelectingAccounts = State()
    SelectingMode = State()
    SettingInterval = State()

class SchedulerStates(StatesGroup):
    WaitingCustomHours = State()
    WaitingCustomLimit = State()

# Глобальные переменные состояния рассылки
spamming_task = None
spamming_accounts = []
spam_mode = "simultaneous"
spam_interval = 60
is_spamming = False
clients = {}
active_login_clients: dict = {}

# Пагинация
GROUPS_PER_PAGE = 10

def is_admin(user_id: int) -> bool:
    """Проверка авторизации: через мастер-пароль или список ADMIN_IDS."""
    bot_pwd = get_bot_password()
    if bot_pwd:
        return is_user_authorized_in_db(user_id)
    if ADMIN_IDS:
        return user_id in ADMIN_IDS
    return True

def get_current_lang() -> str:
    """Получение текущего языка бота."""
    return current_language or "ru"

def check_schedule_window(start_time_str: str, end_time_str: str) -> tuple[bool, int]:
    """
    Проверяет, попадает ли текущее локальное время в интервал работы планировщика.
    Возвращает (is_inside: bool, seconds_to_wait: int).
    """
    try:
        now = datetime.now()
        start_h, start_m = map(int, start_time_str.split(":"))
        end_h, end_m = map(int, end_time_str.split(":"))
        
        start_dt = now.replace(hour=start_h, minute=start_m, second=0, microsecond=0)
        end_dt = now.replace(hour=end_h, minute=end_m, second=0, microsecond=0)

        # Обычный дневной интервал (например 09:00 - 22:00)
        if start_dt <= end_dt:
            if start_dt <= now <= end_dt:
                return True, 0
            elif now < start_dt:
                return False, max(1, int((start_dt - now).total_seconds()))
            else:
                tomorrow_start = start_dt + timedelta(days=1)
                return False, max(1, int((tomorrow_start - now).total_seconds()))
        else:
            # Ночной интервал (например 22:00 - 06:00)
            if now >= start_dt or now <= end_dt:
                return True, 0
            else:
                return False, max(1, int((start_dt - now).total_seconds()))
    except Exception as e:
        logger.error(f"Ошибка проверки расписания ({start_time_str} - {end_time_str}): {e}")
        return True, 0

async def get_main_inline_keyboard(lang: str = "ru") -> InlineKeyboardMarkup:
    """Главная клавиатура бота."""
    buttons = [
        [InlineKeyboardButton(text=t("btn_status", lang), callback_data="show_status")],
        [
            InlineKeyboardButton(text=t("btn_accounts", lang), callback_data="manage_accounts"),
            InlineKeyboardButton(text=t("btn_messages", lang), callback_data="manage_messages"),
        ],
        [
            InlineKeyboardButton(text=t("btn_groups", lang), callback_data="select_groups"),
            InlineKeyboardButton(text=t("btn_reports", lang), callback_data="show_report"),
        ],
        [
            InlineKeyboardButton(text=t("btn_scheduler", lang), callback_data="scheduler_menu"),
            InlineKeyboardButton(text=t("btn_settings", lang), callback_data="settings_menu"),
        ]
    ]

    can_start = (
        bool(active_sessions)
        and any(message_lists.get(p) for p in active_sessions)
        and any(selected_groups.get(p) for p in active_sessions)
    )

    if is_spamming:
        buttons.append([InlineKeyboardButton(text=t("btn_stop_spam", lang), callback_data="stop_spamming")])
    elif can_start:
        buttons.append([InlineKeyboardButton(text=t("btn_start_spam", lang), callback_data="start_spamming")])
    else:
        buttons.append([InlineKeyboardButton(text=t("btn_launch_unavailable", lang), callback_data="show_status")])

    return InlineKeyboardMarkup(inline_keyboard=buttons)

async def get_status_text(lang: str = "ru") -> str:
    """Генерация безопасного HTML-текста со статусом бота."""
    active_accounts = len(active_sessions)
    total_groups = sum(len(groups) for groups in selected_groups.values())
    total_messages = sum(len(messages) for messages in message_lists.values())
    total_sent = get_reports_count()
    
    status_str = t("status_running", lang) if is_spamming else t("status_stopped", lang)
    mode_text = t(f"mode_{spam_mode}", lang) if spam_mode else t("status_not_selected", lang)
    
    sched_cfg = load_scheduler_settings()
    sched_status = f"🟢 ({sched_cfg.get('start_time')} - {sched_cfg.get('end_time')})" if sched_cfg.get("enabled") else "🔴 Выкл"
    if lang == "uk":
        sched_status = f"🟢 ({sched_cfg.get('start_time')} - {sched_cfg.get('end_time')})" if sched_cfg.get("enabled") else "🔴 Вимк"
    elif lang == "en":
        sched_status = f"🟢 ({sched_cfg.get('start_time')} - {sched_cfg.get('end_time')})" if sched_cfg.get("enabled") else "🔴 Off"

    accounts_status = []
    for phone in active_sessions:
        session_path = os.path.join(SESSION_DIR, f"{phone}.session")
        authorized = os.path.exists(session_path)
        status_icon = t("status_authorized", lang) if authorized else t("status_unauthorized", lang)
        accounts_status.append(f"• <code>{html.escape(phone)}</code>: {status_icon}")
    
    accounts_text = "\n".join(accounts_status) if accounts_status else f"<i>{t('status_no_accounts', lang)}</i>"
    
    return (
        f"{t('status_title', lang)}\n\n"
        f"🔄 {t('status_mailing', lang)}: {status_str}\n"
        f"⏰ {t('status_scheduler', lang)}: <b>{sched_status}</b>\n"
        f"👥 {t('status_accounts', lang)}: <b>{active_accounts}</b>\n"
        f"📢 {t('status_groups', lang)}: <b>{total_groups}</b>\n"
        f"✉️ {t('status_messages', lang)}: <b>{total_messages}</b>\n"
        f"📬 {t('status_sent', lang)}: <b>{total_sent}</b>\n"
        f"📤 {t('status_mode', lang)}: <b>{mode_text}</b>\n"
        f"⏱ {t('status_interval', lang)}: <b>{spam_interval} сек</b> (с рандомизацией ±15%)\n\n"
        f"{t('status_accounts_list', lang)}\n{accounts_text}"
    )

async def setup_clients():
    """Инициализация клиентов Telethon для рассылки."""
    global clients
    for phone in spamming_accounts:
        if phone not in active_sessions or phone in clients:
            continue
        try:
            client = create_telegram_client(phone)
            await client.connect()
            if await client.is_user_authorized():
                clients[phone] = client
                logger.info(f"Клиент {phone} подключён и готов")
            else:
                logger.warning(f"Клиент {phone} не авторизован")
                await client.disconnect()
        except Exception as e:
            logger.error(f"Ошибка при подключении клиента {phone}: {e}")

async def disconnect_clients():
    """Централизованное отключение всех Telethon клиентов."""
    global clients
    for phone, client in list(clients.items()):
        try:
            if client.is_connected():
                await client.disconnect()
                logger.info(f"Клиент {phone} отключён")
        except Exception as e:
            logger.error(f"Ошибка при отключении {phone}: {e}")
    clients.clear()

async def start_spamming():
    """
    Основной цикл рассылки с интеллектуальной защитой от банов:
    - Планировщик рабочих часов (09:00 - 22:00)
    - Суточные лимиты сообщений на аккаунт
    - Джиттер задержки (случайное отклонение от интервала)
    - Автоматическая фильтрация закрытых/запрещенных групп
    - Обработка FloodWait с автоматическим сном
    - Пауза для аккаунтов при PeerFlood
    - Защитные задержки даже при сбоях
    """
    global is_spamming
    is_spamming = True
    paused_accounts = set()

    async def sleep_with_jitter(base_interval: int):
        # Рандомизация интервала на ±15% для имитации живого человека
        actual_delay = max(5, int(base_interval * random.uniform(0.85, 1.15)))
        for _ in range(actual_delay):
            if not is_spamming:
                break
            await asyncio.sleep(1)

    try:
        while is_spamming:
            if not is_spamming:
                break

            # 1. Проверка планировщика рабочих часов
            sched_cfg = load_scheduler_settings()
            if sched_cfg.get("enabled"):
                in_schedule, wait_secs = check_schedule_window(
                    sched_cfg.get("start_time", "09:00"),
                    sched_cfg.get("end_time", "22:00")
                )
                if not in_schedule:
                    logger.info(f"⏰ [Планировщик] Вне рабочих часов ({sched_cfg.get('start_time')} - {sched_cfg.get('end_time')}). Ожидание {wait_secs} сек...")
                    for _ in range(min(wait_secs, 30)):
                        if not is_spamming:
                            break
                        await asyncio.sleep(1)
                    continue

            # 2. Проверка дневных лимитов
            daily_limit = sched_cfg.get("daily_limit", 0) if sched_cfg.get("enabled") else 0

            for phone in list(spamming_accounts):
                if not is_spamming:
                    break
                if phone in paused_accounts:
                    continue

                if daily_limit > 0:
                    sent_today = get_daily_sent_count(phone)
                    if sent_today >= daily_limit:
                        if phone not in paused_accounts:
                            logger.info(f"📊 [Дневной лимит] Аккаунт {phone} достиг суточного лимита ({sent_today}/{daily_limit}). Пауза.")
                            paused_accounts.add(phone)
                        continue

                if phone not in active_sessions or phone not in message_lists or not message_lists[phone]:
                    continue
                if phone not in selected_groups or not selected_groups[phone]:
                    continue
                if phone not in clients:
                    continue

                client = clients[phone]
                msg = random.choice(message_lists[phone])
                text = msg.get("text") or ""
                photo_path = msg.get("photo")
                custom_emojis = msg.get("custom_emojis", [])
                entities = msg.get("entities", [])

                if spam_mode == "simultaneous":
                    groups_to_send = list(selected_groups[phone])
                elif spam_mode == "sequential":
                    groups_to_send = [random.choice(selected_groups[phone])]
                elif spam_mode == "random":
                    num_groups = max(1, len(selected_groups[phone]) // 2)
                    num_to_send = random.randint(1, num_groups)
                    groups_to_send = random.sample(selected_groups[phone], num_to_send)
                else:
                    groups_to_send = list(selected_groups[phone])

                for group in groups_to_send:
                    if not is_spamming or phone in paused_accounts:
                        break
                    
                    group_id = group["id"]
                    group_title = group["title"]
                    
                    # Рандомизация текста сообщения: Spintax, динамические приветствия и невидимый хэш-джиттер
                    msg_text_varied, msg_entities_varied = randomize_message(text, entities, lang=get_current_lang())
                    
                    success, has_photo, status, wait_seconds = await send_message(
                        phone, client, group_id, group_title, msg_text_varied, photo_path, custom_emojis, msg_entities_varied
                    )
                    
                    if success:
                        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        save_report(timestamp, phone, group_title, has_photo)
                        logger.info(f"Отчёт сохранён: {phone} -> {group_title}")
                        await sleep_with_jitter(spam_interval)
                    else:
                        if status == "flood_wait":
                            sleep_time = wait_seconds + random.randint(3, 7)
                            logger.warning(f"Сон на {sleep_time}с для {phone} из-за FloodWait")
                            for _ in range(sleep_time):
                                if not is_spamming:
                                    break
                                await asyncio.sleep(1)
                        elif status == "peer_flood":
                            logger.error(f"Аккаунт {phone} временно снят с рассылки из-за спам-фильтра Telegram")
                            paused_accounts.add(phone)
                            break
                        elif status == "slow_mode":
                            await asyncio.sleep(min(wait_seconds, 60))
                        elif status in ["forbidden", "invalid_channel"]:
                            # Автоматически убираем недоступную/read-only группу из списка выбранных
                            selected_groups[phone] = [g for g in selected_groups.get(phone, []) if g["id"] != group_id]
                            save_selected_groups(phone)
                            logger.warning(f"Группа {group_title} ({group_id}) недоступна для отправки. Автоматически исключена из списка выбранных для {phone}.")
                            await asyncio.sleep(random.uniform(2.0, 4.0))
                        else:
                            # Защитный кулдаун при ошибках/запретах (чтобы не было мгновенного спама)
                            await asyncio.sleep(random.uniform(4.0, 8.0))

            # Если все аккаунты попали под ограничения
            if len(paused_accounts) >= len(spamming_accounts) and spamming_accounts:
                logger.error("Все выбранные аккаунты получили ограничения или достигли лимита. Остановка рассылки.")
                break

            await asyncio.sleep(2)

    except asyncio.CancelledError:
        logger.info("Задача рассылки была корректно отменена")
    except Exception as e:
        logger.error(f"Неожиданная ошибка в start_spamming: {e}")
    finally:
        is_spamming = False
        await disconnect_clients()
        logger.info("Рассылка завершена и соединения закрыты")

def register_handlers(dp: Dispatcher, bot: Bot):
    """Регистрация обработчиков сообщений и коллбэков aiogram."""

    # Команда /start с поддержкой парольной защиты
    @dp.message(Command("start"))
    async def start_command(message: types.Message, state: FSMContext):
        lang = get_current_lang()
        bot_pwd = get_bot_password()

        if not is_admin(message.from_user.id):
            if bot_pwd:
                await state.set_state(AuthStates.WaitingPassword)
                await message.answer(t("enter_bot_password", lang), parse_mode="HTML")
                return
            else:
                await message.answer(t("unauthorized_access", lang), parse_mode="HTML")
                return

        await state.clear()
        status = await get_status_text(lang)
        await message.answer(
            f"{status}\n\n{t('main_menu_title', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    # Обработка ввода пароля для авторизации
    @dp.message(AuthStates.WaitingPassword)
    async def process_bot_password_input(message: types.Message, state: FSMContext):
        lang = get_current_lang()
        entered_pass = (message.text or "").strip()
        bot_pwd = get_bot_password()

        if entered_pass == bot_pwd:
            add_authorized_user(message.from_user.id)
            await state.clear()
            status = await get_status_text(lang)
            await message.answer(
                f"{t('password_correct', lang)}\n\n{status}\n\n{t('main_menu_title', lang)}",
                reply_markup=await get_main_inline_keyboard(lang),
                parse_mode="HTML"
            )
        else:
            await message.answer(t("password_incorrect", lang), parse_mode="HTML")

    # Главное меню / Назад
    @dp.callback_query(lambda c: c.data == "back_to_main")
    async def back_to_main(callback: types.CallbackQuery, state: FSMContext):
        lang = get_current_lang()
        if not is_admin(callback.from_user.id):
            bot_pwd = get_bot_password()
            if bot_pwd:
                await state.set_state(AuthStates.WaitingPassword)
                await callback.message.answer(t("enter_bot_password", lang), parse_mode="HTML")
                return
            await callback.answer(t("unauthorized_access", lang), show_alert=True)
            return

        await state.clear()
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('main_menu_title', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    # Статус
    @dp.callback_query(lambda c: c.data == "show_status")
    async def show_status(callback: types.CallbackQuery):
        lang = get_current_lang()
        if not is_admin(callback.from_user.id):
            await callback.answer(t("unauthorized_access", lang), show_alert=True)
            return

        status = await get_status_text(lang)
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")]
        ])
        await callback.message.edit_text(status, reply_markup=keyboard, parse_mode="HTML")

    # ================== ПЛАНИРОВЩИК И ЛИМИТЫ ==================
    @dp.callback_query(lambda c: c.data == "scheduler_menu")
    async def scheduler_menu(callback: types.CallbackQuery):
        lang = get_current_lang()
        if not is_admin(callback.from_user.id):
            await callback.answer(t("unauthorized_access", lang), show_alert=True)
            return

        cfg = load_scheduler_settings()
        is_on = cfg.get("enabled", False)
        status_icon = "🟢 Включён" if is_on else "🔴 Выключен"
        if lang == "uk":
            status_icon = "🟢 Увімкнено" if is_on else "🔴 Вимкнено"
        elif lang == "en":
            status_icon = "🟢 Enabled" if is_on else "🔴 Disabled"

        start_t = cfg.get("start_time", "09:00")
        end_t = cfg.get("end_time", "22:00")
        limit = cfg.get("daily_limit", 50)
        limit_text = t("limit_unlimited", lang) if limit <= 0 else t("limit_msgs", lang, count=limit)

        stats_lines = []
        for phone in active_sessions:
            sent_today = get_daily_sent_count(phone)
            limit_str = f"/{limit}" if limit > 0 else ""
            stats_lines.append(f"• <code>{html.escape(phone)}</code>: <b>{sent_today}{limit_str}</b>")
        stats_text = "\n".join(stats_lines) if stats_lines else f"<i>{t('status_no_accounts', lang)}</i>"

        toggle_btn_text = "🔴 Выключить планировщик" if is_on else "🟢 Включить планировщик"
        if lang == "uk":
            toggle_btn_text = "🔴 Вимкнути планувальник" if is_on else "🟢 Увімкнути планувальник"
        elif lang == "en":
            toggle_btn_text = "🔴 Disable Scheduler" if is_on else "🟢 Enable Scheduler"

        text = (
            f"{t('scheduler_title', lang)}\n\n"
            f"⚡️ {t('scheduler_status_label', lang)}: <b>{status_icon}</b>\n"
            f"🕒 {t('scheduler_hours_label', lang)}: <b>{start_t} — {end_t}</b>\n"
            f"📊 {t('scheduler_limit_label', lang)}: <b>{limit_text}</b>\n\n"
            f"{t('scheduler_today_stats', lang)}\n{stats_text}"
        )

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=toggle_btn_text, callback_data="toggle_scheduler")],
            [InlineKeyboardButton(text=t("btn_change_hours", lang), callback_data="scheduler_change_hours")],
            [InlineKeyboardButton(text=t("btn_change_limit", lang), callback_data="scheduler_change_limit")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")]
        ])

        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data == "toggle_scheduler")
    async def toggle_scheduler_handler(callback: types.CallbackQuery):
        lang = get_current_lang()
        cfg = load_scheduler_settings()
        new_state = not cfg.get("enabled", False)
        save_scheduler_settings(enabled=new_state)
        await callback.answer(t("scheduler_toggled", lang, status="включён" if new_state else "выключен"))
        await scheduler_menu(callback)

    @dp.callback_query(lambda c: c.data == "scheduler_change_hours")
    async def scheduler_change_hours_menu(callback: types.CallbackQuery):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🌅 08:00 — 21:00", callback_data="sched_hours_08:00-21:00")],
            [InlineKeyboardButton(text="☀️ 09:00 — 22:00", callback_data="sched_hours_09:00-22:00")],
            [InlineKeyboardButton(text="🌙 10:00 — 23:00", callback_data="sched_hours_10:00-23:00")],
            [InlineKeyboardButton(text="🌍 00:00 — 23:59 (24/7)", callback_data="sched_hours_00:00-23:59")],
            [InlineKeyboardButton(text=t("btn_custom_input", lang), callback_data="sched_hours_custom")],
            [InlineKeyboardButton(text=t("btn_back_to_scheduler", lang), callback_data="scheduler_menu")]
        ])
        await callback.message.edit_text(t("select_hours_preset", lang), reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("sched_hours_"))
    async def process_hours_preset(callback: types.CallbackQuery, state: FSMContext):
        val = callback.data.replace("sched_hours_", "")
        lang = get_current_lang()
        if val == "custom":
            await state.set_state(SchedulerStates.WaitingCustomHours)
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="scheduler_menu")]
            ])
            await callback.message.edit_text(t("enter_custom_hours", lang), reply_markup=keyboard, parse_mode="HTML")
            return
        
        parts = val.split("-")
        if len(parts) == 2:
            save_scheduler_settings(start_time=parts[0], end_time=parts[1])
            await callback.answer(t("hours_updated", lang, hours=val), show_alert=True)
            await scheduler_menu(callback)

    @dp.message(SchedulerStates.WaitingCustomHours)
    async def process_custom_hours(message: types.Message, state: FSMContext):
        lang = get_current_lang()
        raw_text = (message.text or "").strip().replace(" ", "")
        match = re.match(r"^(\d{1,2}:\d{2})-(\d{1,2}:\d{2})$", raw_text)
        if not match:
            await message.answer(t("invalid_hours_format", lang), parse_mode="HTML")
            return
        
        start_str, end_str = match.groups()
        try:
            sh, sm = map(int, start_str.split(":"))
            eh, em = map(int, end_str.split(":"))
            if not (0 <= sh <= 23 and 0 <= sm <= 59 and 0 <= eh <= 23 and 0 <= em <= 59):
                raise ValueError
        except Exception:
            await message.answer(t("invalid_hours_format", lang), parse_mode="HTML")
            return

        formatted_hours = f"{sh:02d}:{sm:02d}-{eh:02d}:{em:02d}"
        save_scheduler_settings(start_time=f"{sh:02d}:{sm:02d}", end_time=f"{eh:02d}:{em:02d}")
        await state.clear()
        await message.answer(
            f"{t('hours_updated', lang, hours=formatted_hours)}\n\n{t('main_menu_title', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    @dp.callback_query(lambda c: c.data == "scheduler_change_limit")
    async def scheduler_change_limit_menu(callback: types.CallbackQuery):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"25 {t('limit_msgs', lang, count='').strip()}", callback_data="sched_limit_25")],
            [InlineKeyboardButton(text=f"50 {t('limit_msgs', lang, count='').strip()}", callback_data="sched_limit_50")],
            [InlineKeyboardButton(text=f"100 {t('limit_msgs', lang, count='').strip()}", callback_data="sched_limit_100")],
            [InlineKeyboardButton(text=t("btn_no_limit", lang), callback_data="sched_limit_0")],
            [InlineKeyboardButton(text=t("btn_custom_input", lang), callback_data="sched_limit_custom")],
            [InlineKeyboardButton(text=t("btn_back_to_scheduler", lang), callback_data="scheduler_menu")]
        ])
        await callback.message.edit_text(t("select_limit_preset", lang), reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("sched_limit_"))
    async def process_limit_preset(callback: types.CallbackQuery, state: FSMContext):
        val = callback.data.replace("sched_limit_", "")
        lang = get_current_lang()
        if val == "custom":
            await state.set_state(SchedulerStates.WaitingCustomLimit)
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="scheduler_menu")]
            ])
            await callback.message.edit_text(t("enter_custom_limit", lang), reply_markup=keyboard, parse_mode="HTML")
            return
        
        if val.isdigit():
            lim = int(val)
            save_scheduler_settings(daily_limit=lim)
            lim_text = t("limit_unlimited", lang) if lim == 0 else t("limit_msgs", lang, count=lim)
            await callback.answer(t("limit_updated", lang, limit=lim_text), show_alert=True)
            await scheduler_menu(callback)

    @dp.message(SchedulerStates.WaitingCustomLimit)
    async def process_custom_limit(message: types.Message, state: FSMContext):
        lang = get_current_lang()
        raw_text = (message.text or "").strip()
        if not raw_text.isdigit() or not (0 <= int(raw_text) <= 1000):
            await message.answer(t("invalid_limit_format", lang), parse_mode="HTML")
            return
        
        lim = int(raw_text)
        save_scheduler_settings(daily_limit=lim)
        lim_text = t("limit_unlimited", lang) if lim == 0 else t("limit_msgs", lang, count=lim)
        await state.clear()
        await message.answer(
            f"{t('limit_updated', lang, limit=lim_text)}\n\n{t('main_menu_title', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    # Меню настроек
    @dp.callback_query(lambda c: c.data == "settings_menu")
    async def settings_menu(callback: types.CallbackQuery):
        lang = get_current_lang()
        if not is_admin(callback.from_user.id):
            await callback.answer(t("unauthorized_access", lang), show_alert=True)
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_language", lang), callback_data="select_language")],
            [InlineKeyboardButton(text=t("btn_change_password", lang), callback_data="change_bot_password")],
            [InlineKeyboardButton(text=t("btn_clear_data", lang), callback_data="clear_data")],
            [InlineKeyboardButton(text=t("btn_logout", lang), callback_data="logout_user")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")],
        ])
        await callback.message.edit_text(
            t("settings_title", lang),
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    # Смена пароля бота
    @dp.callback_query(lambda c: c.data == "change_bot_password")
    async def change_bot_password_start(callback: types.CallbackQuery, state: FSMContext):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="settings_menu")]
        ])
        await callback.message.edit_text(t("enter_new_password", lang), reply_markup=keyboard, parse_mode="HTML")
        await state.set_state(AuthStates.SettingNewPassword)

    @dp.message(AuthStates.SettingNewPassword)
    async def process_new_bot_password(message: types.Message, state: FSMContext):
        lang = get_current_lang()
        new_pwd = (message.text or "").strip()

        if new_pwd.lower() in ["off", "disable", "none", "нет", "вимкнено"]:
            set_bot_password("")
            await state.clear()
            await message.answer(
                t("password_disabled", lang),
                reply_markup=await get_main_inline_keyboard(lang),
                parse_mode="HTML"
            )
        else:
            set_bot_password(new_pwd)
            add_authorized_user(message.from_user.id)
            await state.clear()
            await message.answer(
                t("password_updated", lang),
                reply_markup=await get_main_inline_keyboard(lang),
                parse_mode="HTML"
            )

    @dp.callback_query(lambda c: c.data == "logout_user")
    async def logout_user_handler(callback: types.CallbackQuery, state: FSMContext):
        lang = get_current_lang()
        remove_authorized_user(callback.from_user.id)
        await state.clear()
        await callback.message.edit_text(t("logged_out", lang), reply_markup=None, parse_mode="HTML")

    # Выбор языка
    @dp.callback_query(lambda c: c.data == "select_language")
    async def select_language_menu(callback: types.CallbackQuery):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=name, callback_data=f"set_lang_{code}")]
            for code, name in LANGUAGES.items()
        ] + [[InlineKeyboardButton(text=t("btn_back", lang), callback_data="settings_menu")]])
        await callback.message.edit_text(t("select_language", lang), reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("set_lang_"))
    async def set_language_handler(callback: types.CallbackQuery):
        new_lang = callback.data.replace("set_lang_", "")
        save_settings(language=new_lang)
        await callback.answer(t("language_changed", new_lang), show_alert=True)
        status = await get_status_text(new_lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('main_menu_title', new_lang)}",
            reply_markup=await get_main_inline_keyboard(new_lang),
            parse_mode="HTML"
        )

    # ================== УПРАВЛЕНИЕ АККАУНТАМИ ==================
    @dp.callback_query(lambda c: c.data == "manage_accounts")
    async def manage_accounts(callback: types.CallbackQuery):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_add", lang), callback_data="add_account")],
            [InlineKeyboardButton(text=t("btn_list", lang), callback_data="show_accounts")],
            [InlineKeyboardButton(text=t("btn_delete", lang), callback_data="delete_account")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")],
        ])
        await callback.message.edit_text(t("manage_accounts_title", lang), reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data == "add_account")
    async def add_account_start(callback: types.CallbackQuery, state: FSMContext):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="cancel_to_accounts")]
        ])
        await callback.message.edit_text(t("enter_phone", lang), reply_markup=keyboard, parse_mode="HTML")
        await state.set_state(AddAccount.WaitingPhone)

    @dp.callback_query(lambda c: c.data == "cancel_to_accounts")
    async def cancel_to_accounts(callback: types.CallbackQuery, state: FSMContext):
        data = await state.get_data()
        phone = data.get("phone")
        if phone and phone in active_login_clients:
            client = active_login_clients.pop(phone, None)
            if client and client.is_connected():
                try:
                    await client.disconnect()
                except Exception:
                    pass
        await state.clear()
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_add", lang), callback_data="add_account")],
            [InlineKeyboardButton(text=t("btn_list", lang), callback_data="show_accounts")],
            [InlineKeyboardButton(text=t("btn_delete", lang), callback_data="delete_account")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")],
        ])
        await callback.message.edit_text(t("manage_accounts_title", lang), reply_markup=keyboard, parse_mode="HTML")

    @dp.message(AddAccount.WaitingPhone)
    async def process_phone(message: types.Message, state: FSMContext):
        phone = message.text.strip().replace(" ", "").replace("-", "")
        lang = get_current_lang()
        if not phone.startswith("+") or not phone[1:].isdigit():
            await message.answer(t("invalid_phone", lang), parse_mode="HTML")
            return
        
        await state.update_data(phone=phone)
        
        # Очищаем предыдущий зависший клиент для этого номера
        old_client = active_login_clients.pop(phone, None)
        if old_client and old_client.is_connected():
            try:
                await old_client.disconnect()
            except Exception:
                pass

        session_file = os.path.join(SESSION_DIR, f"{phone}.session")
        client = create_telegram_client(phone)
        try:
            await client.connect()
            
            # Проверяем, авторизован ли аккаунт уже
            if await client.is_user_authorized():
                logger.info(f"Аккаунт {phone} уже авторизован, обновляем группы...")
                await message.answer(t("account_already_authorized", lang, phone=phone), parse_mode="HTML")
                await finish_account_setup(client, phone, message, state)
                return

            # Если сессия на диске не авторизована, сбрасываем её, чтобы избежать рассинхронизации DC/ключей
            await client.disconnect()
            if os.path.exists(session_file):
                try:
                    os.remove(session_file)
                except Exception:
                    pass

            # Создаём чистый клиент для авторизации
            client = create_telegram_client(phone)
            await client.connect()
            sent_code = await client.send_code_request(phone)
            active_login_clients[phone] = client
            await state.update_data(phone=phone, phone_code_hash=sent_code.phone_code_hash)
            
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t("btn_resend_code", lang), callback_data=f"resend_code_{phone}")],
                [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="cancel_to_accounts")]
            ])
            await message.answer(t("enter_code", lang), reply_markup=keyboard, parse_mode="HTML")
            await state.set_state(AddAccount.WaitingCode)
        except PhoneNumberInvalidError:
            await message.answer(t("invalid_phone", lang), parse_mode="HTML")
            active_login_clients.pop(phone, None)
            try:
                await client.disconnect()
            except Exception:
                pass
            await state.clear()
        except FloodWaitError as e:
            await message.answer(f"⏳ Telegram FloodWait: {e.seconds} сек. Подождите перед повторной попыткой.", parse_mode="HTML")
            active_login_clients.pop(phone, None)
            try:
                await client.disconnect()
            except Exception:
                pass
            await state.clear()
        except Exception as e:
            logger.error(f"Ошибка отправки кода для {phone}: {e}")
            active_login_clients.pop(phone, None)
            try:
                await client.disconnect()
            except Exception:
                pass
            await state.clear()
            await message.answer(f"❌ <b>Ошибка:</b> {html.escape(str(e))}", parse_mode="HTML", reply_markup=await get_main_inline_keyboard(lang))

    @dp.callback_query(lambda c: c.data.startswith("resend_code_"))
    async def resend_code_handler(callback: types.CallbackQuery, state: FSMContext):
        data = await state.get_data()
        phone = callback.data.replace("resend_code_", "") or data.get("phone")
        lang = get_current_lang()

        if not phone:
            await callback.answer(t("no_accounts", lang), show_alert=True)
            return

        client = active_login_clients.get(phone)
        if not client or not client.is_connected():
            client = create_telegram_client(phone)
            await client.connect()
            active_login_clients[phone] = client

        try:
            sent_code = await client.send_code_request(phone)
            await state.update_data(phone=phone, phone_code_hash=sent_code.phone_code_hash)
            await state.set_state(AddAccount.WaitingCode)

            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t("btn_resend_code", lang), callback_data=f"resend_code_{phone}")],
                [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="cancel_to_accounts")]
            ])
            await callback.message.edit_text(t("code_resent", lang), reply_markup=keyboard, parse_mode="HTML")
            logger.info(f"Новый код успешно запрошен для {phone}")
        except FloodWaitError as e:
            await callback.answer(f"FloodWait: {e.seconds}s", show_alert=True)
            await callback.message.answer(f"⏳ Telegram FloodWait: {e.seconds} сек. Подождите перед запросом нового кода.", parse_mode="HTML")
        except Exception as e:
            logger.error(f"Ошибка при повторной отправке кода для {phone}: {e}")
            await callback.message.answer(f"❌ <b>Ошибка:</b> {html.escape(str(e))}", parse_mode="HTML")

    @dp.message(AddAccount.WaitingCode)
    async def process_code(message: types.Message, state: FSMContext):
        data = await state.get_data()
        phone = data.get("phone")
        phone_code_hash = data.get("phone_code_hash")
        client = active_login_clients.get(phone)
        lang = get_current_lang()

        # Очищаем код от любых нецифровых символов (пробелы, дефисы, точки, буквы)
        code_raw = (message.text or "").strip()
        code = re.sub(r'\D', '', code_raw)

        if not code:
            await message.answer(t("invalid_code_digits", lang), parse_mode="HTML")
            return

        if not client or not client.is_connected():
            client = create_telegram_client(phone)
            await client.connect()
            active_login_clients[phone] = client

        try:
            await client.sign_in(phone=phone, code=code, phone_code_hash=phone_code_hash)
            if await client.is_user_authorized():
                active_login_clients.pop(phone, None)
                await finish_account_setup(client, phone, message, state)
            else:
                await message.answer(f"❌ {t('status_unauthorized', lang)}", parse_mode="HTML")
                active_login_clients.pop(phone, None)
                await client.disconnect()
                await state.clear()
        except SessionPasswordNeededError:
            await message.answer(t("enter_password", lang), parse_mode="HTML")
            await state.set_state(AddAccount.WaitingPassword)
        except PhoneCodeExpiredError:
            logger.warning(f"Код подтверждения для {phone} истёк")
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t("btn_resend_code", lang), callback_data=f"resend_code_{phone}")],
                [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="cancel_to_accounts")]
            ])
            await message.answer(t("code_expired", lang), reply_markup=keyboard, parse_mode="HTML")
        except (PhoneCodeInvalidError, PhoneCodeEmptyError):
            logger.warning(f"Неверный код подтверждения для {phone}")
            keyboard = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t("btn_resend_code", lang), callback_data=f"resend_code_{phone}")],
                [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="cancel_to_accounts")]
            ])
            await message.answer(t("code_invalid", lang), reply_markup=keyboard, parse_mode="HTML")
        except FloodWaitError as e:
            await message.answer(f"⏳ Telegram FloodWait: {e.seconds} сек. Подождите перед повторной попыткой.", parse_mode="HTML")
            active_login_clients.pop(phone, None)
            if client:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            await state.clear()
        except Exception as e:
            logger.error(f"Ошибка авторизации по коду для {phone}: {e}")
            await message.answer(f"❌ <b>Ошибка:</b> {html.escape(str(e))}", parse_mode="HTML", reply_markup=await get_main_inline_keyboard(lang))
            active_login_clients.pop(phone, None)
            if client:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            await state.clear()

    @dp.message(AddAccount.WaitingPassword)
    async def process_password(message: types.Message, state: FSMContext):
        data = await state.get_data()
        phone = data["phone"]
        password = message.text.strip()
        client = active_login_clients.get(phone)
        lang = get_current_lang()

        if not client or not client.is_connected():
            client = create_telegram_client(phone)
            await client.connect()
            active_login_clients[phone] = client

        try:
            await client.sign_in(phone=phone, password=password)
            if await client.is_user_authorized():
                active_login_clients.pop(phone, None)
                await finish_account_setup(client, phone, message, state)
            else:
                await message.answer(t("invalid_password", lang), parse_mode="HTML")
        except (PasswordHashInvalidError, SessionPasswordNeededError):
            await message.answer(t("invalid_password", lang), parse_mode="HTML")
        except FloodWaitError as e:
            await message.answer(f"⏳ Telegram FloodWait: {e.seconds} сек.", parse_mode="HTML")
            active_login_clients.pop(phone, None)
            if client:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            await state.clear()
        except Exception as e:
            logger.error(f"Ошибка 2FA для {phone}: {e}")
            await message.answer(f"❌ <b>Ошибка:</b> {html.escape(str(e))}", parse_mode="HTML", reply_markup=await get_main_inline_keyboard(lang))
            active_login_clients.pop(phone, None)
            if client:
                try:
                    await client.disconnect()
                except Exception:
                    pass
            await state.clear()

    async def finish_account_setup(client: TelegramClient, phone: str, message: types.Message, state: FSMContext):
        lang = get_current_lang()
        active_login_clients.pop(phone, None)
        available_groups[phone] = []
        try:
            async for dialog in client.iter_dialogs():
                if (dialog.is_group or dialog.is_channel) and is_writable_entity(dialog.entity):
                    available_groups[phone].append((dialog.name or str(dialog.id), dialog.entity))
            
            save_available_groups(phone, available_groups[phone])
            
            me = await client.get_me()
            username = me.username or phone
            update_account_username(phone, username)
            
            if phone not in active_sessions:
                active_sessions.append(phone)
                save_active_sessions()
            
            load_selected_groups(phone)
            load_messages(phone)
            
            groups_count = len(available_groups[phone])
            success_msg = t("account_added", lang, phone=phone, groups=groups_count)
            status = await get_status_text(lang)
            await message.answer(
                f"{status}\n\n{success_msg}",
                reply_markup=await get_main_inline_keyboard(lang),
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Ошибка при настройке аккаунта {phone}: {e}")
            await message.answer(f"❌ <b>Ошибка:</b> {html.escape(str(e))}", parse_mode="HTML", reply_markup=await get_main_inline_keyboard(lang))
        finally:
            try:
                await client.disconnect()
            except Exception:
                pass
            await state.clear()

    # Просмотр списка аккаунтов
    @dp.callback_query(lambda c: c.data == "show_accounts")
    async def show_accounts(callback: types.CallbackQuery):
        lang = get_current_lang()
        if not active_sessions:
            await callback.message.edit_text(
                t("no_accounts", lang),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=t("btn_back", lang), callback_data="manage_accounts")]
                ]),
                parse_mode="HTML"
            )
            return
        
        lines = [f"📱 <code>{html.escape(phone)}</code>" for phone in active_sessions]
        accounts_text = "\n".join(lines)
        await callback.message.edit_text(
            f"{t('active_accounts_title', lang)}\n\n{accounts_text}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=t("btn_back", lang), callback_data="manage_accounts")]
            ]),
            parse_mode="HTML"
        )

    # Удаление аккаунта
    @dp.callback_query(lambda c: c.data == "delete_account")
    async def delete_account_menu(callback: types.CallbackQuery):
        lang = get_current_lang()
        if not active_sessions:
            await callback.message.edit_text(
                t("no_accounts", lang),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=t("btn_back", lang), callback_data="manage_accounts")]
                ]),
                parse_mode="HTML"
            )
            return

        keyboard = [
            [InlineKeyboardButton(text=f"📱 {phone}", callback_data=f"delete_{phone}")]
            for phone in active_sessions
        ]
        keyboard.append([InlineKeyboardButton(text=t("btn_back", lang), callback_data="manage_accounts")])

        await callback.message.edit_text(t("select_account_delete", lang), reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("delete_"))
    async def process_delete_account(callback: types.CallbackQuery):
        phone = callback.data.replace("delete_", "")
        lang = get_current_lang()

        # Отключаем клиента из активных рассылок и логинов перед удалением файла
        if phone in clients:
            try:
                if clients[phone].is_connected():
                    await clients[phone].disconnect()
            except Exception:
                pass
            clients.pop(phone, None)

        if phone in active_login_clients:
            try:
                if active_login_clients[phone].is_connected():
                    await active_login_clients[phone].disconnect()
            except Exception:
                pass
            active_login_clients.pop(phone, None)

        if phone in active_sessions:
            active_sessions.remove(phone)
            available_groups.pop(phone, None)
            selected_groups.pop(phone, None)
            
            if phone in message_lists:
                for msg in message_lists[phone]:
                    if msg.get("photo") and os.path.exists(msg["photo"]):
                        try:
                            os.remove(msg["photo"])
                        except Exception:
                            pass
                message_lists.pop(phone, None)

            session_file = os.path.join(SESSION_DIR, f"{phone}.session")
            if os.path.exists(session_file):
                try:
                    os.remove(session_file)
                except Exception:
                    pass

            delete_account_data(phone)
            save_active_sessions()
            logger.info(f"Аккаунт {phone} удалён")

        await callback.answer(t("account_deleted", lang, phone=phone), show_alert=False)
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('account_deleted', lang, phone=phone)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    # ================== УПРАВЛЕНИЕ СООБЩЕНИЯМИ ==================
    @dp.callback_query(lambda c: c.data == "manage_messages")
    async def manage_messages(callback: types.CallbackQuery):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_add", lang), callback_data="add_message")],
            [InlineKeyboardButton(text=t("btn_view", lang), callback_data="view_messages")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")],
        ])
        await callback.message.edit_text(t("manage_messages_title", lang), reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data == "add_message")
    async def add_message_select_acc(callback: types.CallbackQuery, state: FSMContext):
        lang = get_current_lang()
        if not active_sessions:
            await callback.message.edit_text(
                t("no_accounts", lang),
                reply_markup=await get_main_inline_keyboard(lang),
                parse_mode="HTML"
            )
            return

        keyboard = [
            [InlineKeyboardButton(text=f"📱 {phone}", callback_data=f"add_msg_{phone}")]
            for phone in active_sessions
        ]
        keyboard.append([InlineKeyboardButton(text=t("btn_back", lang), callback_data="manage_messages")])

        await callback.message.edit_text(t("select_account", lang), reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("add_msg_"))
    async def process_add_message_account(callback: types.CallbackQuery, state: FSMContext):
        phone = callback.data.replace("add_msg_", "")
        await state.update_data(phone=phone)
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="manage_messages")]
        ])
        await callback.message.edit_text(t("send_message_prompt", lang), reply_markup=keyboard, parse_mode="HTML")
        await state.set_state(AddMessage.WaitingText)

    @dp.message(AddMessage.WaitingText)
    async def process_message_text(message: types.Message, state: FSMContext):
        data = await state.get_data()
        phone = data["phone"]
        lang = get_current_lang()

        # ИСПРАВЛЕНИЕ: Корректное извлечение текста и подписи к фото
        text = message.text or message.caption or ""
        photo_path = None
        custom_emojis = []
        entities_data = []

        raw_entities = message.entities or message.caption_entities or []
        for entity in raw_entities:
            entity_info = {
                "type": entity.type,
                "offset": entity.offset,
                "length": entity.length
            }
            if entity.type == "text_link" and hasattr(entity, "url"):
                entity_info["url"] = entity.url
            elif entity.type == "custom_emoji" and hasattr(entity, "custom_emoji_id"):
                entity_info["custom_emoji_id"] = int(entity.custom_emoji_id)
                custom_emojis.append(entity_info)
            entities_data.append(entity_info)

        if message.photo:
            photo = message.photo[-1]
            file = await bot.get_file(photo.file_id)
            photo_path = os.path.join(PHOTO_DIR, f"{phone}_{photo.file_id}.jpg")
            await bot.download_file(file.file_path, photo_path)
            logger.info(f"Фото сохранено: {photo_path}")

        if not text and not photo_path:
            await message.answer(t("message_empty_error", lang), parse_mode="HTML")
            return

        if phone not in message_lists:
            message_lists[phone] = []

        message_lists[phone].append({
            "text": text,
            "photo": photo_path,
            "entities": entities_data,
            "custom_emojis": custom_emojis
        })
        save_messages(phone)

        status = await get_status_text(lang)
        await message.answer(
            f"{status}\n\n{t('message_added', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )
        await state.clear()

    @dp.callback_query(lambda c: c.data == "view_messages")
    async def view_messages_select_acc(callback: types.CallbackQuery):
        lang = get_current_lang()
        if not active_sessions:
            await callback.message.edit_text(t("no_accounts", lang), reply_markup=await get_main_inline_keyboard(lang), parse_mode="HTML")
            return

        keyboard = [
            [InlineKeyboardButton(text=f"📱 {phone} ({len(message_lists.get(phone, []))})", callback_data=f"view_msgs_{phone}")]
            for phone in active_sessions
        ]
        keyboard.append([InlineKeyboardButton(text=t("btn_back", lang), callback_data="manage_messages")])

        await callback.message.edit_text(t("select_account", lang), reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("view_msgs_"))
    async def process_view_messages(callback: types.CallbackQuery):
        phone = callback.data.replace("view_msgs_", "")
        lang = get_current_lang()
        messages = message_lists.get(phone, [])
        if not messages:
            await callback.message.edit_text(
                t("no_messages_for_account", lang, phone=phone),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=t("btn_back", lang), callback_data="view_messages")]
                ]),
                parse_mode="HTML"
            )
            return

        lines = []
        for idx, msg in enumerate(messages, start=1):
            txt = msg.get("text", "")
            short_txt = (txt[:60] + "...") if len(txt) > 60 else (txt if txt else "<i>[Текст отсутствует]</i>")
            photo_suffix = t("with_photo", lang) if msg.get("photo") else ""
            lines.append(f"<b>№{idx}:</b> {html.escape(short_txt)}{photo_suffix}")

        keyboard = [
            [InlineKeyboardButton(text=t("del_msg_btn", lang, idx=idx), callback_data=f"del_msg_{phone}_{idx-1}")]
            for idx in range(1, len(messages) + 1)
        ]
        keyboard.append([InlineKeyboardButton(text=t("btn_back", lang), callback_data="view_messages")])

        text_out = t("messages_for_account_title", lang, phone=html.escape(phone)) + "\n\n" + "\n\n".join(lines)
        await callback.message.edit_text(text_out, reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("del_msg_"))
    async def process_delete_message(callback: types.CallbackQuery):
        parts = callback.data.split("_")
        phone = parts[2]
        index = int(parts[3])
        lang = get_current_lang()

        if phone in message_lists and 0 <= index < len(message_lists[phone]):
            msg = message_lists[phone].pop(index)
            if msg.get("photo") and os.path.exists(msg["photo"]):
                try:
                    os.remove(msg["photo"])
                except Exception:
                    pass
            save_messages(phone)
            logger.info(f"Сообщение {index} удалено для {phone}")

        await callback.answer(t("message_deleted", lang), show_alert=False)
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('message_deleted', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    # ================== УПРАВЛЕНИЕ ГРУППАМИ ==================
    @dp.callback_query(lambda c: c.data == "select_groups")
    async def select_groups_acc(callback: types.CallbackQuery):
        lang = get_current_lang()
        if not active_sessions:
            await callback.message.edit_text(t("no_accounts", lang), reply_markup=await get_main_inline_keyboard(lang), parse_mode="HTML")
            return

        keyboard = [
            [InlineKeyboardButton(text=f"📱 {phone} ({len(selected_groups.get(phone, []))}/{len(available_groups.get(phone, []))})", callback_data=f"sel_groups_{phone}_0")]
            for phone in active_sessions
        ]
        keyboard.append([InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")])

        await callback.message.edit_text(t("select_account", lang), reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("sel_groups_"))
    async def process_select_groups_page(callback: types.CallbackQuery):
        parts = callback.data.split("_")
        phone = parts[2]
        page = int(parts[3])
        lang = get_current_lang()

        load_available_groups(phone)
        groups = available_groups.get(phone, [])
        if not groups:
            await callback.message.edit_text(
                t("no_groups_found", lang, phone=phone),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=t("btn_back", lang), callback_data="select_groups")]
                ]),
                parse_mode="HTML"
            )
            return

        total_groups = len(groups)
        total_pages = max(1, (total_groups + GROUPS_PER_PAGE - 1) // GROUPS_PER_PAGE)
        page = max(0, min(page, total_pages - 1))

        start_idx = page * GROUPS_PER_PAGE
        end_idx = min(start_idx + GROUPS_PER_PAGE, total_groups)
        current_groups = groups[start_idx:end_idx]

        selected_ids = {g["id"] for g in selected_groups.get(phone, [])}
        keyboard = build_groups_keyboard(phone, page, total_pages, current_groups, selected_ids, lang)

        title = t("groups_page_title", lang, phone=phone, page=page+1, total_pages=total_pages)
        await callback.message.edit_text(title, reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("refresh_groups_"))
    async def refresh_groups_handler(callback: types.CallbackQuery):
        parts = callback.data.split("_")
        phone = parts[2]
        page = int(parts[3])
        lang = get_current_lang()

        await callback.answer(t("refreshing_groups", lang), show_alert=False)
        total, new_count = await sync_telegram_dialogs(phone, available_groups)

        total_pages = max(1, (total + GROUPS_PER_PAGE - 1) // GROUPS_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        start_idx = page * GROUPS_PER_PAGE
        end_idx = min(start_idx + GROUPS_PER_PAGE, total)
        current_groups = available_groups.get(phone, [])[start_idx:end_idx]

        selected_ids = {g["id"] for g in selected_groups.get(phone, [])}
        keyboard = build_groups_keyboard(phone, page, total_pages, current_groups, selected_ids, lang)
        title = t("groups_page_title", lang, phone=phone, page=page+1, total_pages=total_pages)

        notice = t("groups_refreshed", lang, total=total, new=new_count)
        await callback.message.edit_text(f"{notice}\n\n{title}", reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("toggle_group_"))
    async def toggle_group(callback: types.CallbackQuery):
        parts = callback.data.split("_")
        phone = parts[2]
        group_id = int(parts[3])
        page = int(parts[4])
        lang = get_current_lang()

        if phone not in selected_groups:
            selected_groups[phone] = []

        group_item = next((g for g in available_groups.get(phone, []) if (hasattr(g[1], 'id') and g[1].id == group_id)), None)
        group_name = group_item[0] if group_item else str(group_id)

        if any(g["id"] == group_id for g in selected_groups[phone]):
            selected_groups[phone] = [g for g in selected_groups[phone] if g["id"] != group_id]
        else:
            selected_groups[phone].append({"id": group_id, "title": group_name})

        save_selected_groups(phone)

        groups = available_groups.get(phone, [])
        total_groups = len(groups)
        total_pages = max(1, (total_groups + GROUPS_PER_PAGE - 1) // GROUPS_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        start_idx = page * GROUPS_PER_PAGE
        end_idx = min(start_idx + GROUPS_PER_PAGE, total_groups)

        selected_ids = {g["id"] for g in selected_groups[phone]}
        keyboard = build_groups_keyboard(phone, page, total_pages, groups[start_idx:end_idx], selected_ids, lang)
        title = t("groups_page_title", lang, phone=phone, page=page+1, total_pages=total_pages)
        await callback.message.edit_text(title, reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("select_all_page_"))
    async def select_all_page(callback: types.CallbackQuery):
        parts = callback.data.split("_")
        phone = parts[3]
        page = int(parts[4])
        lang = get_current_lang()

        count = select_all_page_groups(selected_groups, available_groups, phone, page, GROUPS_PER_PAGE)
        save_selected_groups(phone)
        await callback.answer(t("selected_count_alert", lang, count=count), show_alert=False)

        groups = available_groups.get(phone, [])
        total_groups = len(groups)
        total_pages = max(1, (total_groups + GROUPS_PER_PAGE - 1) // GROUPS_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        start_idx = page * GROUPS_PER_PAGE
        end_idx = min(start_idx + GROUPS_PER_PAGE, total_groups)

        selected_ids = {g["id"] for g in selected_groups.get(phone, [])}
        keyboard = build_groups_keyboard(phone, page, total_pages, groups[start_idx:end_idx], selected_ids, lang)
        title = t("groups_page_title", lang, phone=phone, page=page+1, total_pages=total_pages)
        await callback.message.edit_text(title, reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("deselect_all_page_"))
    async def deselect_all_page(callback: types.CallbackQuery):
        parts = callback.data.split("_")
        phone = parts[3]
        page = int(parts[4])
        lang = get_current_lang()

        count = deselect_all_page_groups(selected_groups, available_groups, phone, page, GROUPS_PER_PAGE)
        save_selected_groups(phone)
        await callback.answer(t("deselected_count_alert", lang, count=count), show_alert=False)

        groups = available_groups.get(phone, [])
        total_groups = len(groups)
        total_pages = max(1, (total_groups + GROUPS_PER_PAGE - 1) // GROUPS_PER_PAGE)
        page = max(0, min(page, total_pages - 1))
        start_idx = page * GROUPS_PER_PAGE
        end_idx = min(start_idx + GROUPS_PER_PAGE, total_groups)

        selected_ids = {g["id"] for g in selected_groups.get(phone, [])}
        keyboard = build_groups_keyboard(phone, page, total_pages, groups[start_idx:end_idx], selected_ids, lang)
        title = t("groups_page_title", lang, phone=phone, page=page+1, total_pages=total_pages)
        await callback.message.edit_text(title, reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data.startswith("copy_selection_"))
    async def copy_selection_menu(callback: types.CallbackQuery):
        from_phone = callback.data.split("_")[2]
        lang = get_current_lang()

        if from_phone not in selected_groups or not selected_groups[from_phone]:
            await callback.answer(t("no_groups_selected", lang), show_alert=True)
            return

        similar = get_accounts_with_similar_groups(from_phone, selected_groups, available_groups, active_sessions)
        if not similar:
            await callback.answer(t("no_similar_accounts", lang), show_alert=True)
            return

        keyboard = []
        for other_phone, percent, common, total in similar:
            keyboard.append([
                InlineKeyboardButton(
                    text=f"{other_phone} ({percent}% / {common} общих)",
                    callback_data=f"do_copy_selection_{from_phone}_{other_phone}"
                )
            ])
        keyboard.append([InlineKeyboardButton(text=t("btn_back", lang), callback_data=f"sel_groups_{from_phone}_0")])

        await callback.message.edit_text(
            t("copy_selection_title", lang, phone=from_phone),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
            parse_mode="HTML"
        )

    @dp.callback_query(lambda c: c.data.startswith("do_copy_selection_"))
    async def do_copy_selection(callback: types.CallbackQuery):
        parts = callback.data.split("_")
        from_phone = parts[3]
        to_phone = parts[4]
        lang = get_current_lang()

        copied, skipped = copy_selection_to_account(from_phone, to_phone, selected_groups, available_groups)
        save_selected_groups(to_phone)
        await callback.answer(t("copy_success_alert", lang, copied=copied, skipped=skipped), show_alert=True)

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_to_accounts", lang), callback_data="select_groups")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data=f"sel_groups_{from_phone}_0")]
        ])
        await callback.message.edit_text(
            f"✅ <b>{t('btn_copy_selection', lang)}</b>\n\n{t('copy_success_alert', lang, copied=copied, skipped=skipped)}",
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    # ================== ЗАПУСК И ОСТАНОВКА РАССЫЛКИ ==================
    @dp.callback_query(lambda c: c.data == "start_spamming")
    async def start_spamming_step1(callback: types.CallbackQuery, state: FSMContext):
        lang = get_current_lang()
        if is_spamming:
            await callback.message.edit_text(
                t("spam_already_running", lang),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=t("btn_stop_spam", lang), callback_data="stop_spamming")],
                    [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")]
                ]),
                parse_mode="HTML"
            )
            return

        if not active_sessions:
            await callback.message.edit_text(t("no_accounts", lang), reply_markup=await get_main_inline_keyboard(lang), parse_mode="HTML")
            return

        await state.update_data(selected_accounts=list(active_sessions))
        keyboard = []
        for phone in active_sessions:
            keyboard.append([
                InlineKeyboardButton(text=f"✅ {phone}", callback_data=f"toggle_spam_acc_{phone}")
            ])
        keyboard.append([InlineKeyboardButton(text=t("btn_continue", lang), callback_data="spam_accounts_done")])
        keyboard.append([InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="back_to_main")])

        await callback.message.edit_text(t("select_spam_accounts", lang), reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")
        await state.set_state(StartSpamming.SelectingAccounts)

    @dp.callback_query(lambda c: c.data.startswith("toggle_spam_acc_"), StartSpamming.SelectingAccounts)
    async def toggle_spam_acc(callback: types.CallbackQuery, state: FSMContext):
        phone = callback.data.replace("toggle_spam_acc_", "")
        data = await state.get_data()
        selected = data.get("selected_accounts", [])
        if phone in selected:
            selected.remove(phone)
        else:
            selected.append(phone)
        await state.update_data(selected_accounts=selected)

        lang = get_current_lang()
        keyboard = []
        for p in active_sessions:
            emoji = "✅" if p in selected else "⬜"
            keyboard.append([InlineKeyboardButton(text=f"{emoji} {p}", callback_data=f"toggle_spam_acc_{p}")])
        keyboard.append([InlineKeyboardButton(text=t("btn_continue", lang), callback_data="spam_accounts_done")])
        keyboard.append([InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="back_to_main")])

        await callback.message.edit_text(t("select_spam_accounts", lang), reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard), parse_mode="HTML")

    @dp.callback_query(lambda c: c.data == "spam_accounts_done", StartSpamming.SelectingAccounts)
    async def spam_accounts_done(callback: types.CallbackQuery, state: FSMContext):
        data = await state.get_data()
        selected = data.get("selected_accounts", [])
        lang = get_current_lang()
        if not selected:
            await callback.answer(t("select_at_least_one_acc", lang), show_alert=True)
            return

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("mode_simultaneous", lang), callback_data="spam_mode_simultaneous")],
            [InlineKeyboardButton(text=t("mode_sequential", lang), callback_data="spam_mode_sequential")],
            [InlineKeyboardButton(text=t("mode_random", lang), callback_data="spam_mode_random")],
            [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="back_to_main")]
        ])
        await callback.message.edit_text(t("select_spam_mode", lang), reply_markup=keyboard, parse_mode="HTML")
        await state.set_state(StartSpamming.SelectingMode)

    @dp.callback_query(lambda c: c.data.startswith("spam_mode_"), StartSpamming.SelectingMode)
    async def spam_mode_selected(callback: types.CallbackQuery, state: FSMContext):
        mode = callback.data.replace("spam_mode_", "")
        await state.update_data(mode=mode)
        lang = get_current_lang()

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_cancel", lang), callback_data="back_to_main")]
        ])
        await callback.message.edit_text(t("enter_interval", lang), reply_markup=keyboard, parse_mode="HTML")
        await state.set_state(StartSpamming.SettingInterval)

    @dp.message(StartSpamming.SettingInterval)
    async def process_spam_interval(message: types.Message, state: FSMContext):
        global spamming_accounts, spam_mode, spam_interval, spamming_task, is_spamming
        lang = get_current_lang()

        if not message.text.isdigit() or int(message.text) < 5:
            await message.answer(t("invalid_interval", lang), parse_mode="HTML")
            return

        interval = int(message.text)
        data = await state.get_data()
        spamming_accounts = data["selected_accounts"]
        spam_mode = data["mode"]
        spam_interval = interval

        save_settings(mode=spam_mode, interval=spam_interval)
        is_spamming = True

        await setup_clients()
        spamming_task = asyncio.create_task(start_spamming())

        status = await get_status_text(lang)
        await message.answer(
            f"{status}\n\n{t('spam_started', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )
        await state.clear()

    @dp.callback_query(lambda c: c.data == "stop_spamming")
    async def stop_spamming(callback: types.CallbackQuery):
        global spamming_task, spamming_accounts, is_spamming
        lang = get_current_lang()
        if is_spamming:
            is_spamming = False
            if spamming_task and not spamming_task.done():
                spamming_task.cancel()
            await disconnect_clients()
            spamming_accounts = []
            logger.info("Рассылка остановлена администратором")

        await callback.answer(t("spam_stopped", lang), show_alert=False)
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('spam_stopped', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    # ================== ОТЧЁТЫ ==================
    @dp.callback_query(lambda c: c.data == "show_report")
    async def show_report(callback: types.CallbackQuery):
        lang = get_current_lang()
        reports = load_reports(limit=12)
        if not reports:
            await callback.message.edit_text(
                t("no_reports", lang),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")]
                ]),
                parse_mode="HTML"
            )
            return

        lines = []
        for ts, phone, group, has_photo in reports:
            photo_badge = t("with_photo", lang) if has_photo else ""
            lines.append(f"🕒 <code>{ts}</code>: <b>{html.escape(phone)}</b> → <i>{html.escape(group)}</i>{photo_badge}")

        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_clear_reports", lang), callback_data="clear_reports_action")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="back_to_main")]
        ])
        await callback.message.edit_text(
            t("reports_title", lang) + "\n\n" + "\n".join(lines),
            reply_markup=keyboard,
            parse_mode="HTML"
        )

    @dp.callback_query(lambda c: c.data == "clear_reports_action")
    async def clear_reports_action(callback: types.CallbackQuery):
        clear_reports()
        lang = get_current_lang()
        await callback.answer(t("reports_cleared", lang), show_alert=True)
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('reports_cleared', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    # ================== ОЧИСТКА ДАННЫХ ==================
    @dp.callback_query(lambda c: c.data == "clear_data")
    async def clear_data_menu(callback: types.CallbackQuery):
        lang = get_current_lang()
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t("btn_accounts", lang), callback_data="clear_all_accounts")],
            [InlineKeyboardButton(text=t("btn_messages", lang), callback_data="clear_all_messages")],
            [InlineKeyboardButton(text=t("btn_groups", lang), callback_data="clear_all_groups")],
            [InlineKeyboardButton(text=t("btn_reports", lang), callback_data="clear_reports_action")],
            [InlineKeyboardButton(text=t("btn_back", lang), callback_data="settings_menu")],
        ])
        await callback.message.edit_text(t("clear_data_title", lang), reply_markup=keyboard, parse_mode="HTML")

    @dp.callback_query(lambda c: c.data == "clear_all_accounts")
    async def clear_all_accounts(callback: types.CallbackQuery):
        lang = get_current_lang()
        for phone in list(active_sessions):
            session_file = os.path.join(SESSION_DIR, f"{phone}.session")
            if os.path.exists(session_file):
                try:
                    os.remove(session_file)
                except Exception:
                    pass
            delete_account_data(phone)
        active_sessions.clear()
        available_groups.clear()
        selected_groups.clear()
        message_lists.clear()
        save_active_sessions()

        await callback.answer(t("accounts_cleared", lang), show_alert=True)
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('accounts_cleared', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    @dp.callback_query(lambda c: c.data == "clear_all_messages")
    async def clear_all_messages(callback: types.CallbackQuery):
        lang = get_current_lang()
        for phone in list(message_lists.keys()):
            for msg in message_lists[phone]:
                if msg.get("photo") and os.path.exists(msg["photo"]):
                    try:
                        os.remove(msg["photo"])
                    except Exception:
                        pass
            message_lists[phone] = []
            save_messages(phone)
        message_lists.clear()

        await callback.answer(t("messages_cleared", lang), show_alert=True)
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('messages_cleared', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )

    @dp.callback_query(lambda c: c.data == "clear_all_groups")
    async def clear_all_groups(callback: types.CallbackQuery):
        lang = get_current_lang()
        selected_groups.clear()
        for phone in active_sessions:
            save_selected_groups(phone)

        await callback.answer(t("groups_cleared", lang), show_alert=True)
        status = await get_status_text(lang)
        await callback.message.edit_text(
            f"{status}\n\n{t('groups_cleared', lang)}",
            reply_markup=await get_main_inline_keyboard(lang),
            parse_mode="HTML"
        )