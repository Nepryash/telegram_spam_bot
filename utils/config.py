# utils/config.py
import os
from dotenv import load_dotenv

load_dotenv()

# Основные пути
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
SESSION_DIR = os.path.join(DATA_DIR, "sessions")
PHOTO_DIR = os.path.join(DATA_DIR, "photos")
DATABASE_PATH = os.path.join(DATA_DIR, "bot_database.db")

# API ID и API Hash для Telegram
_api_id_raw = os.getenv("API_ID", "29294039")
try:
    API_ID = int(_api_id_raw)
except ValueError:
    API_ID = 29294039

API_HASH = os.getenv("API_HASH", "2eac3d1c5148432824b64f32fc3de18d")
BOT_TOKEN = os.getenv("BOT_TOKEN", "")
BOT_PASSWORD = os.getenv("BOT_PASSWORD", "")

# Список ID администраторов (через запятую в .env, например: ADMIN_IDS=12345678,87654321)
_admin_ids_raw = os.getenv("ADMIN_IDS", "")
ADMIN_IDS = [int(x.strip()) for x in _admin_ids_raw.split(",") if x.strip().isdigit()]

# Язык по умолчанию (ru, uk, en)
DEFAULT_LANGUAGE = os.getenv("DEFAULT_LANGUAGE", "ru").lower()
if DEFAULT_LANGUAGE not in ["ru", "uk", "en"]:
    DEFAULT_LANGUAGE = "ru"

# Параметры эмуляции клиента Telegram для защиты от подозрительных сессий
CLIENT_DEVICE_MODEL = os.getenv("CLIENT_DEVICE_MODEL", "Desktop x64")
CLIENT_SYSTEM_VERSION = os.getenv("CLIENT_SYSTEM_VERSION", "Windows 11")
CLIENT_APP_VERSION = os.getenv("CLIENT_APP_VERSION", "5.4.1 x64")
CLIENT_LANG_CODE = os.getenv("CLIENT_LANG_CODE", "en")
CLIENT_SYSTEM_LANG_CODE = os.getenv("CLIENT_SYSTEM_LANG_CODE", "en-US")

# Создание директорий
for directory in [DATA_DIR, SESSION_DIR, PHOTO_DIR]:
    try:
        os.makedirs(directory, exist_ok=True)
    except Exception:
        pass