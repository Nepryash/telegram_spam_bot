# core/client.py
import asyncio
import os
import random
from telethon import TelegramClient
from telethon.errors import (
    FloodWaitError, PeerFloodError, UserBannedInChannelError,
    ChatWriteForbiddenError, SlowModeWaitError, ChannelPrivateError,
    ChatAdminRequiredError, AuthKeyUnregisteredError, MessageEmptyError,
    ChannelInvalidError
)
from telethon.tl.types import (
    MessageEntityBold, MessageEntityItalic, MessageEntityUnderline, MessageEntityStrike,
    MessageEntityCode, MessageEntityPre, MessageEntityTextUrl, MessageEntityMention,
    MessageEntityHashtag, MessageEntityCashtag, MessageEntityPhone, MessageEntityCustomEmoji,
    PeerChannel, PeerChat
)
from utils.config import (
    SESSION_DIR, API_ID, API_HASH,
    CLIENT_DEVICE_MODEL, CLIENT_SYSTEM_VERSION, CLIENT_APP_VERSION,
    CLIENT_LANG_CODE, CLIENT_SYSTEM_LANG_CODE
)
from utils.logger import logger

# Маппинг типов entity из aiogram в Telethon
ENTITY_TYPE_MAP = {
    "bold": MessageEntityBold,
    "italic": MessageEntityItalic,
    "underline": MessageEntityUnderline,
    "strikethrough": MessageEntityStrike,
    "strike": MessageEntityStrike,
    "code": MessageEntityCode,
    "pre": MessageEntityPre,
    "text_link": MessageEntityTextUrl,
    "mention": MessageEntityMention,
    "hashtag": MessageEntityHashtag,
    "cashtag": MessageEntityCashtag,
    "phone_number": MessageEntityPhone,
    "custom_emoji": MessageEntityCustomEmoji,
}

def create_telegram_client(phone: str) -> TelegramClient:
    """
    Создаёт экземпляр TelegramClient с реалистичными параметрами устройства
    для предотвращения блокировок из-за аномальных сессий.
    """
    session_path = os.path.join(SESSION_DIR, phone)
    return TelegramClient(
        session_path,
        API_ID,
        API_HASH,
        device_model=CLIENT_DEVICE_MODEL,
        system_version=CLIENT_SYSTEM_VERSION,
        app_version=CLIENT_APP_VERSION,
        lang_code=CLIENT_LANG_CODE,
        system_lang_code=CLIENT_SYSTEM_LANG_CODE,
        connection_retries=5,
        retry_delay=2,
        timeout=15
    )

def build_entities_from_data(entities_data: list) -> list:
    """Конвертирует data entities в Telethon entities."""
    if not entities_data:
        return []
    entities = []
    for entity_info in entities_data:
        entity_type = entity_info.get("type", "").lower()
        offset = int(entity_info.get("offset", 0))
        length = int(entity_info.get("length", 0))
        
        if entity_type in ENTITY_TYPE_MAP:
            entity_class = ENTITY_TYPE_MAP[entity_type]
            try:
                if entity_type == "text_link" and "url" in entity_info:
                    entities.append(entity_class(offset=offset, length=length, url=entity_info["url"]))
                elif entity_type == "custom_emoji" and "custom_emoji_id" in entity_info:
                    custom_emoji_id = int(entity_info.get("custom_emoji_id"))
                    entities.append(entity_class(offset=offset, length=length, document_id=custom_emoji_id))
                else:
                    entities.append(entity_class(offset=offset, length=length))
            except Exception as e:
                logger.warning(f"Ошибка при создании entity {entity_type}: {e}")
    
    return entities

async def resolve_peer_target(client: TelegramClient, group_id: int):
    """
    Безопасно разрешает целевой InputPeer для Telethon,
    обрабатывая каналы, супергруппы и обычные чаты.
    """
    try:
        return await client.get_input_entity(group_id)
    except Exception:
        pass
    
    # Попытка через get_entity
    try:
        return await client.get_entity(group_id)
    except Exception:
        pass
    
    # Попытка через PeerChannel если ID положительный
    try:
        return await client.get_input_entity(PeerChannel(abs(group_id)))
    except Exception:
        pass
    
    return group_id

async def send_message(
    phone: str,
    client: TelegramClient,
    group_id: int,
    group_title: str,
    text: str,
    photo_path: str = None,
    custom_emojis: list = None,
    entities: list = None
):
    """
    Отправляет сообщение в указанную группу с полной защитой от FloodWait,
    PeerFlood и ошибок разрешений Telegram.
    
    Returns:
        tuple: (success: bool, has_photo: bool, status: str, wait_seconds: int)
    """
    try:
        if not client.is_connected():
            await client.connect()
        if not await client.is_user_authorized():
            logger.warning(f"Клиент для {phone} не авторизован")
            return False, False, "unauthorized", 0
        
        has_photo = bool(photo_path and os.path.exists(photo_path))
        
        # Преобразуем entities в Telethon формат
        telethon_entities = build_entities_from_data(entities) if entities else []

        # Разрешаем сущность группы
        target = await resolve_peer_target(client, group_id)

        # Небольшая задержка перед отправкой (имитация человека)
        await asyncio.sleep(random.uniform(0.8, 1.8))

        # Отправляем сообщение
        if has_photo:
            await client.send_file(
                target,
                photo_path,
                caption=text or "",
                formatting_entities=telethon_entities if telethon_entities else None
            )
            logger.info(f"Отправлено фото с текстом от {phone} в {group_title}")
        else:
            if not text:
                logger.warning(f"Пропуск отправки для {phone} в {group_title}: текст и фото отсутствуют")
                return False, False, "empty_message", 0
            
            await client.send_message(
                target,
                text,
                formatting_entities=telethon_entities if telethon_entities else None
            )
            logger.info(f"Отправлено текстовое сообщение от {phone} в {group_title}")
            
        return True, has_photo, "ok", 0

    except FloodWaitError as e:
        wait_time = int(e.seconds)
        logger.warning(f"⚠️ [FloodWait] Аккаунт {phone} получил ограничение на {wait_time} сек от Telegram.")
        return False, False, "flood_wait", wait_time

    except SlowModeWaitError as e:
        wait_time = int(e.seconds)
        logger.warning(f"⏱ [SlowMode] В группе {group_title} активен медленный режим. Ожидание {wait_time} сек.")
        return False, False, "slow_mode", wait_time

    except PeerFloodError:
        logger.error(f"🛑 [PeerFlood] Аккаунт {phone} временно заблокирован Telegram за частую отправку (Spam Restriction).")
        return False, False, "peer_flood", 3600

    except (ChatWriteForbiddenError, UserBannedInChannelError, ChannelPrivateError, ChatAdminRequiredError) as e:
        logger.warning(f"🔒 [Отказ в доступе] Аккаунт {phone} не может писать в {group_title}: {type(e).__name__}")
        return False, False, "forbidden", 0

    except ChannelInvalidError:
        logger.warning(f"❌ [Неверный канал] Группа {group_title} ({group_id}) недоступна для {phone}")
        return False, False, "invalid_channel", 0

    except MessageEmptyError:
        logger.warning(f"❌ Сообщение для {phone} в {group_title} пустое")
        return False, False, "empty_message", 0

    except Exception as e:
        logger.error(f"Ошибка при отправке сообщения от {phone} в {group_title}: {str(e)}")
        return False, False, f"error: {str(e)}", 0