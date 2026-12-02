# utils/spintax.py
"""
Spintax and message randomization engine.
Supports:
1. Spintax syntax: {Привет|Здравствуйте|Доброго дня}
2. Nested spintax: {{Привет|Хей}|{Здравствуйте|Добрый день}}
3. Dynamic tags:
   - {time_greeting} -> Time-aware greeting (Good morning/afternoon/evening)
   - {random_emoji} -> Random subtle emoji
4. Entity offset tracking for bold, italic, links, custom emoji
5. Invisible zero-width fingerprint randomization (anti-hash-matching)
"""

import re
import random
from datetime import datetime

# Наборы нейтральных эмодзи для подстановки {random_emoji}
SAFE_RANDOM_EMOJIS = [
    "✨", "👋", "💫", "🔹", "▫️", "💬", "📌", "⚡️", "🚀", "🌟", "🤝", "🔥"
]

# Zero-width символы, невидимые глазу, но меняющие SHA256/MD5 хэш текста сообщения
ZERO_WIDTH_CHARS = [
    "\u200b",  # Zero-width space
    "\u200c",  # Zero-width non-joiner
    "\u200d",  # Zero-width joiner
    "\ufeff"   # Zero-width no-break space
]

def get_time_greeting(lang: str = "ru") -> str:
    """Возвращает приветствие в зависимости от текущего времени суток."""
    hour = datetime.now().hour
    if lang == "uk":
        if 5 <= hour < 12:
            return random.choice(["Доброго ранку", "Радий вітати", "Вітаю"])
        elif 12 <= hour < 18:
            return random.choice(["Доброго дня", "Вітаю", "Добрий день"])
        elif 18 <= hour < 23:
            return random.choice(["Доброго вечора", "Добрий вечір", "Вітаю"])
        else:
            return random.choice(["Вітаю", "Доброї ночі", "Привіт"])
    elif lang == "en":
        if 5 <= hour < 12:
            return random.choice(["Good morning", "Hello", "Greetings"])
        elif 12 <= hour < 18:
            return random.choice(["Good afternoon", "Hello", "Hi there"])
        elif 18 <= hour < 23:
            return random.choice(["Good evening", "Hello", "Greetings"])
        else:
            return random.choice(["Hello", "Hi there", "Greetings"])
    else:  # ru
        if 5 <= hour < 12:
            return random.choice(["Доброе утро", "Здравствуйте", "Приветствую"])
        elif 12 <= hour < 18:
            return random.choice(["Добрый день", "Здравствуйте", "Приветствую"])
        elif 18 <= hour < 23:
            return random.choice(["Добрый вечер", "Здравствуйте", "Приветствую"])
        else:
            return random.choice(["Здравствуйте", "Приветствую", "Доброй ночи"])

def apply_dynamic_tags(text: str, lang: str = "ru") -> str:
    """Заменяет динамические теги на случайные вариации."""
    if not text:
        return ""
    
    # {time_greeting}
    while "{time_greeting}" in text:
        text = text.replace("{time_greeting}", get_time_greeting(lang), 1)
        
    # {random_emoji}
    while "{random_emoji}" in text:
        text = text.replace("{random_emoji}", random.choice(SAFE_RANDOM_EMOJIS), 1)
        
    return text

def parse_spintax(text: str, entities: list = None, lang: str = "ru") -> tuple[str, list]:
    """
    Раскрывает Spintax шаблоны вида {вариант1|вариант2|вариант3}
    с сохранением и пересчётом смещений для formatting entities.
    """
    if not text:
        return "", []

    # Копируем entities для изменения смещений
    adjusted_entities = []
    if entities:
        for ent in entities:
            adjusted_entities.append(dict(ent))

    # Сначала раскрываем динамические теги времени
    if "{time_greeting}" in text or "{random_emoji}" in text:
        # Для простоты заменяем теги до spintax
        text = apply_dynamic_tags(text, lang)

    # Рекурсивный поиск внутренних spintax блоков {opt1|opt2|...}
    pattern = re.compile(r'\{([^{}]+)\}')
    
    while True:
        match = pattern.search(text)
        if not match:
            break
        
        start, end = match.span()
        raw_options = match.group(1)
        options = raw_options.split('|')
        chosen_option = random.choice(options)
        
        # Разница в длине для корректировки смещений entities
        original_len = end - start
        new_len = len(chosen_option)
        delta = new_len - original_len
        
        # Корректируем entities
        surviving_entities = []
        for ent in adjusted_entities:
            ent_offset = ent.get("offset", 0)
            ent_len = ent.get("length", 0)
            ent_end = ent_offset + ent_len
            
            if ent_offset >= end:
                # Сущность находится полностью после заменяемого блока
                ent["offset"] = ent_offset + delta
                surviving_entities.append(ent)
            elif ent_end <= start:
                # Сущность находится полностью до заменяемого блока
                surviving_entities.append(ent)
            elif ent_offset <= start and ent_end >= end:
                # Сущность охватывает весь блок (например, жирный шрифт на всём предложении)
                ent["length"] = max(1, ent_len + delta)
                surviving_entities.append(ent)
            else:
                # Сущность внутри блока или частично пересекает
                # Оставляем, скорректировав длину
                ent["length"] = max(1, min(ent_len, new_len))
                surviving_entities.append(ent)
                
        adjusted_entities = surviving_entities
        text = text[:start] + chosen_option + text[end:]

    return text, adjusted_entities

def add_invisible_jitter(text: str) -> str:
    """
    Добавляет невидимые zero-width символы в случайные позиции текста.
    Каждое отправленное сообщение получает уникальный хэш в Telegram,
    полностью предотвращая детектирование одинакового контента спам-фильтрами.
    """
    if not text:
        return text

    words = text.split(" ")
    if len(words) <= 1:
        # Добавляем 1-2 невидимых символа в конец
        return text + "".join(random.choices(ZERO_WIDTH_CHARS, k=random.randint(1, 3)))

    # Выбираем 1-2 случайных пробела между словами и вставляем zero-width char
    indices_to_modify = set(random.sample(range(len(words) - 1), k=min(2, len(words) - 1)))
    new_words = []
    for i, word in enumerate(words):
        new_words.append(word)
        if i in indices_to_modify:
            new_words.append(random.choice(ZERO_WIDTH_CHARS))
            
    return " ".join(new_words)

def randomize_message(text: str, entities: list = None, lang: str = "ru") -> tuple[str, list]:
    """
    Комплексная рандомизация сообщения перед отправкой:
    1. Раскрытие Spintax шаблонов и динамических тегов
    2. Добавление невидимой вариативности (Zero-width Jitter)
    """
    if not text:
        return "", []
    
    # Раскрываем Spintax
    expanded_text, updated_entities = parse_spintax(text, entities, lang=lang)
    
    # Добавляем невидимый джиттер для защиты от хэш-фильтров
    varied_text = add_invisible_jitter(expanded_text)
    
    return varied_text, updated_entities
