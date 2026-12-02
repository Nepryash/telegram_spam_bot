# core/group_manager.py
"""
Менеджер групп:
- Кэширование групп в памяти
- Функция "Выбрать все" на странице
- Снять выбор со страницы
- Копирование выбора между аккаунтами
- Генерация инлайн-клавиатуры пагинации
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.i18n import t

_groups_cache = {}

def cache_groups(phone, groups):
    """Сохранить группы в кэш."""
    _groups_cache[phone] = groups

def get_cached_groups(phone):
    """Получить группы из кэша."""
    return _groups_cache.get(phone)

def clear_cache(phone=None):
    """Очистить кэш."""
    global _groups_cache
    if phone:
        _groups_cache.pop(phone, None)
    else:
        _groups_cache.clear()

def select_all_page_groups(selected_groups_dict, available_groups_dict, phone, page, groups_per_page):
    """Выбрать все группы на текущей странице."""
    if phone not in available_groups_dict or not available_groups_dict[phone]:
        return 0
    
    total_groups = len(available_groups_dict[phone])
    start_idx = page * groups_per_page
    end_idx = min(start_idx + groups_per_page, total_groups)
    current_page_groups = available_groups_dict[phone][start_idx:end_idx]
    
    if phone not in selected_groups_dict:
        selected_groups_dict[phone] = []
    
    selected_ids = {g["id"] for g in selected_groups_dict[phone]}
    count_added = 0
    
    for name, entity in current_page_groups:
        group_id = entity.id if hasattr(entity, "id") else entity
        if group_id not in selected_ids:
            selected_groups_dict[phone].append({"id": group_id, "title": name})
            selected_ids.add(group_id)
            count_added += 1
    
    return count_added

def deselect_all_page_groups(selected_groups_dict, available_groups_dict, phone, page, groups_per_page):
    """Снять выбор со всех групп на текущей странице."""
    if phone not in available_groups_dict or not available_groups_dict[phone]:
        return 0
    
    total_groups = len(available_groups_dict[phone])
    start_idx = page * groups_per_page
    end_idx = min(start_idx + groups_per_page, total_groups)
    current_page_groups = available_groups_dict[phone][start_idx:end_idx]
    
    if phone not in selected_groups_dict:
        return 0
    
    page_group_ids = {entity.id if hasattr(entity, "id") else entity for name, entity in current_page_groups}
    
    deselected_count = 0
    new_selected = []
    for g in selected_groups_dict[phone]:
        if g["id"] not in page_group_ids:
            new_selected.append(g)
        else:
            deselected_count += 1
    
    selected_groups_dict[phone] = new_selected
    return deselected_count

def copy_selection_to_account(from_phone, to_phone, selected_groups_dict, available_groups_dict):
    """Скопировать выбор групп с одного аккаунта на другой."""
    if from_phone not in selected_groups_dict or from_phone not in available_groups_dict:
        return 0, 0
    
    if to_phone not in available_groups_dict:
        return 0, 0
    
    to_account_group_ids = {entity.id if hasattr(entity, "id") else entity for name, entity in available_groups_dict[to_phone]}
    
    if to_phone not in selected_groups_dict:
        selected_groups_dict[to_phone] = []
    
    selected_ids_to = {g["id"] for g in selected_groups_dict[to_phone]}
    copied = 0
    skipped = 0
    
    for group in selected_groups_dict[from_phone]:
        if group["id"] in to_account_group_ids:
            if group["id"] not in selected_ids_to:
                selected_groups_dict[to_phone].append(group)
                selected_ids_to.add(group["id"])
                copied += 1
        else:
            skipped += 1
    
    return copied, skipped

def get_accounts_with_similar_groups(phone, selected_groups_dict, available_groups_dict, active_sessions):
    """Получить список аккаунтов с похожими группами."""
    if phone not in available_groups_dict:
        return []
    
    source_group_ids = {entity.id if hasattr(entity, "id") else entity for name, entity in available_groups_dict[phone]}
    similar_accounts = []
    
    for other_phone in active_sessions:
        if other_phone == phone or other_phone not in available_groups_dict:
            continue
        
        other_group_ids = {entity.id if hasattr(entity, "id") else entity for name, entity in available_groups_dict[other_phone]}
        
        common = len(source_group_ids & other_group_ids)
        total = len(source_group_ids | other_group_ids)
        
        if total > 0 and common > 0:
            similarity = (common / total) * 100
            similar_accounts.append((other_phone, int(similarity), common, total))
    
    similar_accounts.sort(key=lambda x: x[1], reverse=True)
    return similar_accounts

def is_writable_entity(entity) -> bool:
    """
    Проверяет, разрешена ли отправка сообщений в данный чат/канал.
    Отфильтровывает:
    - Каналы только для чтения (read-only channels / broadcasts), где у пользователя нет прав публикации
    - Группы, где у пользователя есть персональный бан (banned_rights.send_messages)
    - Группы, закрытые администратором для всех не-админов (default_banned_rights.send_messages)
    - Покинутые, деактивированные или мигрировавшие чаты (left, kicked, deactivated, migrated_to)
    """
    if not entity:
        return False
        
    if getattr(entity, 'left', False) or getattr(entity, 'kicked', False) or getattr(entity, 'deactivated', False):
        return False
        
    if getattr(entity, 'migrated_to', None):
        return False

    is_creator = getattr(entity, 'creator', False)
    admin_rights = getattr(entity, 'admin_rights', None)
    is_admin = is_creator or bool(admin_rights)

    # 1. Если это канал вещания (broadcast channel)
    if getattr(entity, 'broadcast', False):
        if is_creator:
            return True
        if admin_rights and getattr(admin_rights, 'post_messages', False):
            return True
        return False  # Обычные подписчики не могут публиковать посты в канал

    # 2. Персональный бан пользователя
    banned_rights = getattr(entity, 'banned_rights', None)
    if banned_rights and getattr(banned_rights, 'send_messages', False):
        return False

    # 3. Глобальный запрет сообщений в группе (разрешено только админам)
    default_banned_rights = getattr(entity, 'default_banned_rights', None)
    if default_banned_rights and getattr(default_banned_rights, 'send_messages', False) and not is_admin:
        return False

    return True

async def sync_telegram_dialogs(phone: str, available_groups_dict: dict) -> tuple[int, int]:
    """
    Подключается к Telethon и выгружает свежие диалоги (группы и каналы) из Telegram.
    Фильтрует каналы только для чтения и группы с запретом на отправку сообщений.
    Сохраняет новые группы в БД и сохраняет существующие отметки (selected).
    Возвращает (всего_групп, новых_найдено).
    """
    from core.client import create_telegram_client
    from database.sqlite import save_available_groups, load_selected_groups
    from utils.logger import logger
    
    client = create_telegram_client(phone)
    try:
        await client.connect()
        if not await client.is_user_authorized():
            logger.warning(f"Не удалось обновить группы: аккаунт {phone} не авторизован")
            return len(available_groups_dict.get(phone, [])), 0
        
        fresh_dialogs = []
        async for dialog in client.iter_dialogs():
            if not (dialog.is_group or dialog.is_channel):
                continue
            # Фильтруем группы/каналы только для чтения
            if not is_writable_entity(dialog.entity):
                continue
            fresh_dialogs.append((dialog.name or str(dialog.id), dialog.entity))
        
        # Получаем старые ID
        old_ids = set()
        for item in available_groups_dict.get(phone, []):
            gid = item[1].id if hasattr(item[1], 'id') else item[1]
            old_ids.add(gid)
            
        new_count = 0
        for item in fresh_dialogs:
            gid = item[1].id if hasattr(item[1], 'id') else item[1]
            if gid not in old_ids:
                new_count += 1
                
        available_groups_dict[phone] = fresh_dialogs
        cache_groups(phone, fresh_dialogs)
        load_selected_groups(phone)
        save_available_groups(phone, fresh_dialogs)
        logger.info(f"Диалоги для {phone} синхронизированы: {len(fresh_dialogs)} открытых групп (+{new_count} новых)")
        return len(fresh_dialogs), new_count
    except Exception as e:
        logger.error(f"Ошибка при синхронизации групп для {phone}: {e}")
        return len(available_groups_dict.get(phone, [])), 0
    finally:
        try:
            await client.disconnect()
        except Exception:
            pass

def build_groups_keyboard(phone: str, page: int, total_pages: int, current_groups: list, selected_ids: set, lang: str = "ru") -> InlineKeyboardMarkup:
    """Генерация компактной и локализованной клавиатуры пагинации для групп."""
    keyboard = []
    
    # Кнопки групп на странице
    for name, entity in current_groups:
        group_id = entity.id if hasattr(entity, "id") else entity
        is_selected = group_id in selected_ids
        emoji = "✅" if is_selected else "⬜"
        # Обрезаем слишком длинные названия для кнопок
        display_name = name if len(name) <= 30 else name[:28] + "..."
        keyboard.append([
            InlineKeyboardButton(
                text=f"{emoji} {display_name}",
                callback_data=f"toggle_group_{phone}_{group_id}_{page}"
            )
        ])
    
    # Действия со страницей
    keyboard.append([
        InlineKeyboardButton(text=t("btn_select_all", lang), callback_data=f"select_all_page_{phone}_{page}"),
        InlineKeyboardButton(text=t("btn_deselect_all", lang), callback_data=f"deselect_all_page_{phone}_{page}")
    ])
    
    # Навигация пагинации
    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton(text=t("btn_prev_page", lang), callback_data=f"sel_groups_{phone}_{page-1}"))
    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton(text=t("btn_next_page", lang), callback_data=f"sel_groups_{phone}_{page+1}"))
    if nav_buttons:
        keyboard.append(nav_buttons)
    
    # Кнопка ручного обновления групп из Telegram
    keyboard.append([InlineKeyboardButton(text=t("btn_refresh_groups", lang), callback_data=f"refresh_groups_{phone}_{page}")])
    
    # Копирование и выход
    keyboard.append([InlineKeyboardButton(text=t("btn_copy_selection", lang), callback_data=f"copy_selection_{phone}")])
    keyboard.append([InlineKeyboardButton(text=t("btn_to_accounts", lang), callback_data="select_groups")])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)