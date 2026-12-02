# database/sqlite.py
import sqlite3
import json
import os
from datetime import datetime
from utils.config import DATABASE_PATH, API_ID, API_HASH, DEFAULT_LANGUAGE, BOT_PASSWORD
from utils.logger import logger

# Глобальные переменные в памяти
active_sessions = []
available_groups = {}  # Все группы для каждого аккаунта {phone: [(title, entity), ...]}
selected_groups = {}   # Выбранные группы {phone: [{"id": group_id, "title": title}, ...]}
message_lists = {}     # Сообщения {phone: [{"text": ..., "photo": ..., "entities": ..., "custom_emojis": ...}]}
sending_mode = "simultaneous"
sending_interval = 60
current_language = DEFAULT_LANGUAGE

def get_db_connection():
    """Создаёт подключение к БД с таймаутом."""
    return sqlite3.connect(DATABASE_PATH, timeout=15)

def init_db():
    """Инициализация таблиц базы данных и выполнение миграций."""
    try:
        os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute('''CREATE TABLE IF NOT EXISTS sessions
                     (phone TEXT PRIMARY KEY, username TEXT)''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS groups
                     (phone TEXT, group_id INTEGER, title TEXT, selected INTEGER,
                      PRIMARY KEY (phone, group_id))''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS messages
                     (phone TEXT, message TEXT, photo TEXT, custom_emojis TEXT, entities TEXT DEFAULT '[]')''')
        
        # Миграция entities для messages
        c.execute("PRAGMA table_info(messages)")
        columns = [col[1] for col in c.fetchall()]
        if "entities" not in columns:
            try:
                c.execute("ALTER TABLE messages ADD COLUMN entities TEXT DEFAULT '[]'")
                logger.info("Добавлен столбец entities в таблицу messages")
            except Exception as e:
                logger.warning(f"Миграция entities: {e}")

        c.execute('''CREATE TABLE IF NOT EXISTS reports
                     (timestamp TEXT, phone TEXT, group_name TEXT, has_photo INTEGER)''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS settings
                     (key TEXT PRIMARY KEY, value TEXT)''')

        c.execute('''CREATE TABLE IF NOT EXISTS authorized_users
                     (user_id INTEGER PRIMARY KEY, auth_date TEXT)''')
        
        conn.commit()
        logger.info("База данных успешно инициализирована")
    except Exception as e:
        logger.error(f"Ошибка при инициализации базы данных: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def save_active_sessions():
    """Сохранение активных сессий в базу данных."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        for phone in active_sessions:
            c.execute("SELECT username FROM sessions WHERE phone = ?", (phone,))
            row = c.fetchone()
            username = row[0] if (row and row[0]) else phone
            c.execute("INSERT OR REPLACE INTO sessions (phone, username) VALUES (?, ?)", (phone, username))
        conn.commit()
        logger.info(f"Активные сессии сохранены в базе данных: {active_sessions}")
        return True
    except Exception as e:
        logger.error(f"Ошибка при сохранении активных сессий: {e}")
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass

def load_active_sessions():
    """Загрузка активных сессий из базы данных."""
    global active_sessions
    try:
        conn = get_db_connection()
        c = conn.cursor()
        phones = [row[0] for row in c.execute("SELECT phone FROM sessions")]
        active_sessions.clear()
        active_sessions.extend(phones)
        logger.info(f"Загружены активные сессии из базы данных: {active_sessions}")
        return list(active_sessions)
    except Exception as e:
        logger.error(f"Ошибка при загрузке активных сессий: {e}")
        return []
    finally:
        try:
            conn.close()
        except Exception:
            pass

def get_username(phone):
    """Получение сохранённого имени пользователя."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT username FROM sessions WHERE phone = ?", (phone,))
        result = c.fetchone()
        return result[0] if result else None
    except Exception as e:
        logger.error(f"Ошибка при получении имени пользователя для {phone}: {e}")
        return None
    finally:
        try:
            conn.close()
        except Exception:
            pass

def update_account_username(phone, username):
    """Обновление имени пользователя аккаунта."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO sessions (phone, username) VALUES (?, ?)", (phone, username))
        conn.commit()
        logger.info(f"Обновлено имя пользователя для {phone}: {username}")
    except Exception as e:
        logger.error(f"Ошибка при обновлении имени пользователя для {phone}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def save_available_groups(phone, groups):
    """Сохранение всех доступных групп аккаунта."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM groups WHERE phone = ?", (phone,))
        selected_ids = {g["id"] for g in selected_groups.get(phone, [])}
        for item in groups:
            name, entity = item
            group_id = entity.id if hasattr(entity, "id") else item[1]
            title = name
            selected = 1 if group_id in selected_ids else 0
            c.execute("INSERT OR REPLACE INTO groups (phone, group_id, title, selected) VALUES (?, ?, ?, ?)",
                      (phone, group_id, title, selected))
        conn.commit()
        logger.info(f"Сохранены доступные группы для {phone}: {len(groups)} групп")
    except Exception as e:
        logger.error(f"Ошибка при сохранении доступных групп для {phone}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def load_available_groups(phone):
    """Загрузка доступных групп из базы данных."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT group_id, title, selected FROM groups WHERE phone = ?", (phone,))
        groups = []
        selected = []
        for row in c.fetchall():
            group_id, title, is_selected = row
            # Создаем объект-обертку с id и title
            entity_obj = type('Entity', (), {'id': group_id, 'title': title})()
            groups.append((title, entity_obj))
            if is_selected:
                selected.append({"id": group_id, "title": title})
        
        available_groups[phone] = groups
        selected_groups[phone] = selected
        logger.info(f"Загружены группы для {phone}: {len(groups)} доступно, {len(selected)} выбрано")
    except Exception as e:
        logger.error(f"Ошибка при загрузке групп для {phone}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def save_selected_groups(phone):
    """Сохранение выбранных групп для аккаунта."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("UPDATE groups SET selected = 0 WHERE phone = ?", (phone,))
        for group in selected_groups.get(phone, []):
            c.execute("UPDATE groups SET selected = 1 WHERE phone = ? AND group_id = ?",
                      (phone, group["id"]))
        conn.commit()
        logger.info(f"Сохранены выбранные группы для {phone}: {len(selected_groups.get(phone, []))} групп")
    except Exception as e:
        logger.error(f"Ошибка при сохранении выбранных групп для {phone}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def load_selected_groups(phone):
    """Загрузка выбранных групп для аккаунта."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT group_id, title FROM groups WHERE phone = ? AND selected = 1", (phone,))
        selected_groups[phone] = [{"id": row[0], "title": row[1]} for row in c.fetchall()]
        logger.info(f"Загружены выбранные группы для {phone}: {len(selected_groups[phone])} групп")
    except Exception as e:
        logger.error(f"Ошибка при загрузке выбранных групп для {phone}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def save_messages(phone):
    """Сохранение сообщений для аккаунта."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM messages WHERE phone = ?", (phone,))
        for msg in message_lists.get(phone, []):
            custom_emojis_json = json.dumps(msg.get("custom_emojis", []))
            entities_json = json.dumps(msg.get("entities", []))
            text_val = msg.get("text") or ""
            photo_val = msg.get("photo")
            c.execute("INSERT INTO messages (phone, message, photo, custom_emojis, entities) VALUES (?, ?, ?, ?, ?)",
                      (phone, text_val, photo_val, custom_emojis_json, entities_json))
        conn.commit()
        logger.info(f"Сохранены сообщения для {phone}: {len(message_lists.get(phone, []))} сообщений")
    except Exception as e:
        logger.error(f"Ошибка при сохранении сообщений для {phone}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def load_messages(phone):
    """Загрузка сообщений для аккаунта."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT message, photo, custom_emojis, entities FROM messages WHERE phone = ?", (phone,))
        messages = []
        for row in c.fetchall():
            message, photo, custom_emojis_json, entities_json = row
            entities = json.loads(entities_json) if entities_json else []
            custom_emojis = json.loads(custom_emojis_json) if custom_emojis_json else []
            messages.append({
                "text": message or "",
                "photo": photo,
                "custom_emojis": custom_emojis,
                "entities": entities
            })
        message_lists[phone] = messages
        logger.info(f"Загружены сообщения для {phone}: {len(messages)} сообщений")
    except Exception as e:
        logger.error(f"Ошибка при загрузке сообщений для {phone}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def save_report(timestamp, phone, group_name, has_photo):
    """Сохранение отчёта об отправке."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT INTO reports (timestamp, phone, group_name, has_photo) VALUES (?, ?, ?, ?)",
                  (timestamp, phone, group_name, int(has_photo)))
        conn.commit()
        logger.info(f"Сохранён отчёт: {timestamp} {phone} -> {group_name} (фото={has_photo})")
    except Exception as e:
        logger.error(f"Ошибка при сохранении отчёта для {phone} в {group_name}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def get_reports_count() -> int:
    """Быстрый подсчёт общего количества отчётов без выгрузки всех строк."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT COUNT(*) FROM reports")
        result = c.fetchone()
        return result[0] if result else 0
    except Exception as e:
        logger.error(f"Ошибка при подсчёте отчётов: {e}")
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass

def load_reports(limit=10):
    """Загрузка последних отчётов с ограничением."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT timestamp, phone, group_name, has_photo FROM reports ORDER BY rowid DESC LIMIT ?",
                  (limit,))
        reports = c.fetchall()
        logger.info(f"Загружено {len(reports)} отчётов из базы данных")
        return reports
    except Exception as e:
        logger.error(f"Ошибка при загрузке отчётов: {e}")
        return []
    finally:
        try:
            conn.close()
        except Exception:
            pass

def clear_reports():
    """Очистка всех отчётов."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM reports")
        conn.commit()
        logger.info("Все отчёты удалены из базы данных")
    except Exception as e:
        logger.error(f"Ошибка при очистке отчётов: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def save_settings(mode=None, interval=None, language=None):
    """Сохранение настроек в базу данных."""
    global sending_mode, sending_interval, current_language
    try:
        conn = get_db_connection()
        c = conn.cursor()
        if mode is not None:
            sending_mode = mode
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("sending_mode", mode))
        if interval is not None:
            sending_interval = int(interval)
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("sending_interval", str(interval)))
        if language is not None:
            current_language = language
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", ("language", language))
        conn.commit()
        logger.info(f"Сохранены настройки: mode={sending_mode}, interval={sending_interval}, lang={current_language}")
    except Exception as e:
        logger.error(f"Ошибка при сохранении настроек: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def load_settings():
    """Загрузка настроек из базы данных."""
    global sending_mode, sending_interval, current_language
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT key, value FROM settings")
        for key, value in c.fetchall():
            if key == "sending_mode" and value:
                sending_mode = value
            elif key == "sending_interval" and value and value.isdigit():
                sending_interval = int(value)
            elif key == "language" and value in ["ru", "uk", "en"]:
                current_language = value
        logger.info(f"Загружены настройки: mode={sending_mode}, interval={sending_interval}, lang={current_language}")
    except Exception as e:
        logger.error(f"Ошибка при загрузке настроек: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def delete_account_data(phone):
    """Удаление всех связанных данных аккаунта из БД."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM sessions WHERE phone = ?", (phone,))
        c.execute("DELETE FROM groups WHERE phone = ?", (phone,))
        c.execute("DELETE FROM messages WHERE phone = ?", (phone,))
        conn.commit()
        logger.info(f"Удалены все данные для {phone} из базы данных")
        return True
    except Exception as e:
        logger.error(f"Ошибка при удалении данных для {phone}: {e}")
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass

def get_bot_password() -> str:
    """Получить установленный пароль бота из БД или из .env."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT value FROM settings WHERE key = 'bot_password'")
        row = c.fetchone()
        if row and row[0] is not None:
            return row[0].strip()
    except Exception as e:
        logger.error(f"Ошибка получения пароля: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return (BOT_PASSWORD or "").strip()

def set_bot_password(password: str):
    """Установить или отключить пароль бота."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('bot_password', ?)", (password.strip(),))
        conn.commit()
        logger.info(f"Пароль бота обновлён: {'[Установлен]' if password else '[Отключён]'}")
    except Exception as e:
        logger.error(f"Ошибка сохранения пароля: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def add_authorized_user(user_id: int):
    """Добавить пользователя в список авторизованных по паролю."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        now_str = json.dumps({"auth_at": os.name})
        c.execute("INSERT OR REPLACE INTO authorized_users (user_id, auth_date) VALUES (?, ?)", (user_id, now_str))
        conn.commit()
        logger.info(f"Пользователь {user_id} авторизован в боте")
    except Exception as e:
        logger.error(f"Ошибка авторизации пользователя {user_id}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def remove_authorized_user(user_id: int):
    """Удалить пользователя из списка авторизованных (выход)."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM authorized_users WHERE user_id = ?", (user_id,))
        conn.commit()
        logger.info(f"Пользователь {user_id} разлогинен")
    except Exception as e:
        logger.error(f"Ошибка разлогинивания {user_id}: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def is_user_authorized_in_db(user_id: int) -> bool:
    """Проверить, вводил ли пользователь правильный пароль."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT 1 FROM authorized_users WHERE user_id = ?", (user_id,))
        return bool(c.fetchone())
    except Exception as e:
        logger.error(f"Ошибка проверки авторизации {user_id}: {e}")
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass

def clear_authorized_users():
    """Сброс всех авторизаций пользователей."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("DELETE FROM authorized_users")
        conn.commit()
        logger.info("Все авторизации пользователей сброшены")
    except Exception as e:
        logger.error(f"Ошибка очистки авторизаций: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

def save_scheduler_settings(enabled: bool = None, start_time: str = None, end_time: str = None, daily_limit: int = None):
    """Сохранение настроек планировщика в базу данных."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        if enabled is not None:
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('scheduler_enabled', ?)", ("1" if enabled else "0",))
        if start_time is not None:
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('schedule_start_time', ?)", (start_time.strip(),))
        if end_time is not None:
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('schedule_end_time', ?)", (end_time.strip(),))
        if daily_limit is not None:
            c.execute("INSERT OR REPLACE INTO settings (key, value) VALUES ('daily_limit_per_account', ?)", (str(int(daily_limit)),))
        conn.commit()
        logger.info(f"Настройки планировщика сохранены: enabled={enabled}, start={start_time}, end={end_time}, limit={daily_limit}")
        return True
    except Exception as e:
        logger.error(f"Ошибка сохранения настроек планировщика: {e}")
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass

def load_scheduler_settings() -> dict:
    """Загрузка настроек планировщика из базы данных."""
    settings = {
        "enabled": False,
        "start_time": "09:00",
        "end_time": "22:00",
        "daily_limit": 50
    }
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT key, value FROM settings WHERE key IN ('scheduler_enabled', 'schedule_start_time', 'schedule_end_time', 'daily_limit_per_account')")
        for key, val in c.fetchall():
            if key == "scheduler_enabled":
                settings["enabled"] = (val == "1" or str(val).lower() == "true")
            elif key == "schedule_start_time" and val:
                settings["start_time"] = val.strip()
            elif key == "schedule_end_time" and val:
                settings["end_time"] = val.strip()
            elif key == "daily_limit_per_account" and val and val.isdigit():
                settings["daily_limit"] = int(val)
    except Exception as e:
        logger.error(f"Ошибка загрузки настроек планировщика: {e}")
    finally:
        try:
            conn.close()
        except Exception:
            pass
    return settings

def get_daily_sent_count(phone: str) -> int:
    """Подсчёт количества отправленных сообщений за сегодняшние сутки для аккаунта."""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        today_prefix = datetime.now().strftime("%Y-%m-%d") + "%"
        c.execute("SELECT COUNT(*) FROM reports WHERE phone = ? AND timestamp LIKE ?", (phone, today_prefix))
        row = c.fetchone()
        return row[0] if row else 0
    except Exception as e:
        logger.error(f"Ошибка подсчёта дневных отправок для {phone}: {e}")
        return 0
    finally:
        try:
            conn.close()
        except Exception:
            pass