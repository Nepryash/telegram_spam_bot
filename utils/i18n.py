# utils/i18n.py
"""
Localization module for Russian (ru), Ukrainian (uk), and English (en).
"""

LANGUAGES = {
    "ru": "🇷🇺 Русский",
    "uk": "🇺🇦 Українська",
    "en": "🇬🇧 English"
}

DEFAULT_LANGUAGE = "ru"

TRANSLATIONS = {
    # Main menu & buttons
    "btn_status": {"ru": "📊 Статус", "uk": "📊 Статус", "en": "📊 Status"},
    "btn_accounts": {"ru": "👥 Аккаунты", "uk": "👥 Акаунти", "en": "👥 Accounts"},
    "btn_messages": {"ru": "✉️ Сообщения", "uk": "✉️ Повідомлення", "en": "✉️ Messages"},
    "btn_groups": {"ru": "📢 Группы", "uk": "📢 Групи", "en": "📢 Groups"},
    "btn_reports": {"ru": "📈 Отчёты", "uk": "📈 Звіти", "en": "📈 Reports"},
    "btn_scheduler": {"ru": "⏰ Расписание", "uk": "⏰ Розклад", "en": "⏰ Scheduler"},
    "btn_settings": {"ru": "⚙️ Настройки", "uk": "⚙️ Налаштування", "en": "⚙️ Settings"},
    "btn_start_spam": {"ru": "🚀 Запустить рассылку", "uk": "🚀 Запустити розсилку", "en": "🚀 Start Mailing"},
    "btn_stop_spam": {"ru": "🛑 Остановить рассылку", "uk": "🛑 Зупинити розсилку", "en": "🛑 Stop Mailing"},
    "btn_launch_unavailable": {"ru": "ℹ️ Запуск недоступен", "uk": "ℹ️ Запуск недоступний", "en": "ℹ️ Start Unavailable"},
    "btn_back": {"ru": "⬅️ Назад", "uk": "⬅️ Назад", "en": "⬅️ Back"},
    "btn_cancel": {"ru": "❌ Отмена", "uk": "❌ Скасувати", "en": "❌ Cancel"},
    "btn_add": {"ru": "➕ Добавить", "uk": "➕ Додати", "en": "➕ Add"},
    "btn_list": {"ru": "📋 Список", "uk": "📋 Список", "en": "📋 List"},
    "btn_delete": {"ru": "🗑 Удалить", "uk": "🗑 Видалити", "en": "🗑 Delete"},
    "btn_view": {"ru": "📋 Просмотр", "uk": "📋 Перегляд", "en": "📋 View"},
    "btn_select_all": {"ru": "✅ Выбрать все", "uk": "✅ Вибрати всі", "en": "✅ Select all"},
    "btn_deselect_all": {"ru": "❌ Снять все", "uk": "❌ Зняти всі", "en": "❌ Deselect all"},
    "btn_copy_selection": {"ru": "📋 Скопировать выбор", "uk": "📋 Скопіювати вибір", "en": "📋 Copy selection"},
    "btn_to_accounts": {"ru": "⬅️ К списку аккаунтов", "uk": "⬅️ До списку акаунтів", "en": "⬅️ Back to accounts"},
    "btn_next_page": {"ru": "Вперёд ➡️", "uk": "Вперед ➡️", "en": "Next ➡️"},
    "btn_prev_page": {"ru": "⬅️ Назад", "uk": "⬅️ Назад", "en": "⬅️ Prev"},
    "btn_clear_reports": {"ru": "🗑 Очистить отчёты", "uk": "🗑 Очистити звіти", "en": "🗑 Clear reports"},
    "btn_clear_data": {"ru": "🗑 Очистить данные", "uk": "🗑 Очистити дані", "en": "🗑 Clear all data"},
    "btn_language": {"ru": "🌐 Язык / Мова / Language", "uk": "🌐 Мова / Язык / Language", "en": "🌐 Language"},
    
    # Modes
    "mode_simultaneous": {"ru": "📤 Сразу во все группы", "uk": "📤 Одразу в усі групи", "en": "📤 All groups sequentially"},
    "mode_sequential": {"ru": "🔄 По очереди в одну группу", "uk": "🔄 По черзі в одну групу", "en": "🔄 One group rotation"},
    "mode_random": {"ru": "🎲 Случайный выбор групп", "uk": "🎲 Випадковий вибір груп", "en": "🎲 Random group sample"},
    
    # Status & headers
    "main_menu_title": {"ru": "<b>Главное меню</b>", "uk": "<b>Головне меню</b>", "en": "<b>Main Menu</b>"},
    "status_title": {"ru": "<b>📊 Статус бота:</b>", "uk": "<b>📊 Статус бота:</b>", "en": "<b>📊 Bot Status:</b>"},
    "status_mailing": {"ru": "Рассылка", "uk": "Розсилка", "en": "Mailing"},
    "status_running": {"ru": "🟢 Запущена", "uk": "🟢 Запущена", "en": "🟢 Running"},
    "status_stopped": {"ru": "🔴 Остановлена", "uk": "🔴 Зупинена", "en": "🔴 Stopped"},
    "status_accounts": {"ru": "Аккаунты", "uk": "Акаунти", "en": "Accounts"},
    "status_groups": {"ru": "Выбрано групп", "uk": "Обрано груп", "en": "Selected groups"},
    "status_messages": {"ru": "Сообщения", "uk": "Повідомлення", "en": "Messages"},
    "status_sent": {"ru": "Отправлено сообщений", "uk": "Відправлено повідомлень", "en": "Total sent"},
    "status_mode": {"ru": "Режим", "uk": "Режим", "en": "Mode"},
    "status_not_selected": {"ru": "Не выбран", "uk": "Не вибраний", "en": "Not selected"},
    "status_interval": {"ru": "Интервал", "uk": "Інтервал", "en": "Interval"},
    "status_accounts_list": {"ru": "<b>Статус аккаунтов:</b>", "uk": "<b>Статус акаунтів:</b>", "en": "<b>Accounts status:</b>"},
    "status_authorized": {"ru": "✅ Авторизован", "uk": "✅ Авторизований", "en": "✅ Authorized"},
    "status_unauthorized": {"ru": "❌ Не авторизован", "uk": "❌ Не авторизований", "en": "❌ Unauthorized"},
    "status_no_accounts": {"ru": "Нет добавленных аккаунтов", "uk": "Немає доданих акаунтів", "en": "No accounts added"},
    
    # Accounts
    "manage_accounts_title": {"ru": "<b>👥 Управление аккаунтами</b>", "uk": "<b>👥 Керування акаунтами</b>", "en": "<b>👥 Accounts Management</b>"},
    "enter_phone": {"ru": "📱 Введите номер телефона в международном формате (например, <code>+1234567890</code>):", "uk": "📱 Введіть номер телефону в міжнародному форматі (наприклад, <code>+1234567890</code>):", "en": "📱 Enter phone number in international format (e.g. <code>+1234567890</code>):"},
    "invalid_phone": {"ru": "❌ Неверный формат номера. Используйте +1234567890", "uk": "❌ Невірний формат номера. Використовуйте +1234567890", "en": "❌ Invalid phone format. Use +1234567890"},
    "enter_code": {
        "ru": "🔑 <b>Введите код подтверждения из Telegram:</b>\n\n⚠️ <b>ВАЖНО:</b> Telegram автоматически аннулирует код, если отправить его слитными цифрами в чат бота (встроенная защита Telegram).\n👉 <b>Отправьте код с пробелами или дефисами</b> (например: <code>1 2 3 4 5</code> или <code>1-2-3-4-5</code>):",
        "uk": "🔑 <b>Введіть код підтвердження з Telegram:</b>\n\n⚠️ <b>ВАЖЛИВО:</b> Telegram автоматично скасовує код, якщо надіслати його суцільними цифрами в чат бота (захист Telegram).\n👉 <b>Надішліть код із пробілами або дефісами</b> (наприклад: <code>1 2 3 4 5</code> або <code>1-2-3-4-5</code>):",
        "en": "🔑 <b>Enter confirmation code from Telegram:</b>\n\n⚠️ <b>IMPORTANT:</b> Telegram automatically revokes login codes sent as plain continuous numbers in bot chats (anti-phishing protection).\n👉 <b>Please enter the code with spaces or dashes</b> (e.g. <code>1 2 3 4 5</code> or <code>1-2-3-4-5</code>):"
    },
    "enter_password": {"ru": "🔐 Введите пароль двухфакторной аутентификации (2FA):", "uk": "🔐 Введіть пароль двофакторної автентифікації (2FA):", "en": "🔐 Enter 2FA cloud password:"},
    "invalid_password": {"ru": "❌ Неверный пароль. Введите снова:", "uk": "❌ Невірний пароль. Введіть знову:", "en": "❌ Invalid password. Enter again:"},
    "code_expired": {
        "ru": "⏱ <b>Код подтверждения истёк или был отозван Telegram.</b>\n\n💡 <i>Telegram аннулирует код, если он отправлен сплошными цифрами или истёк его таймер.</i>\n\n👉 Нажмите <b>«🔄 Отправить новый код»</b> ниже и отправьте полученный код <b>с пробелами</b> (например: <code>1 2 3 4 5</code>):",
        "uk": "⏱ <b>Код підтвердження минув або був відкликаний Telegram.</b>\n\n💡 <i>Telegram анулює код, якщо його надіслано суцільними цифрами або минув таймер.</i>\n\n👉 Натисніть <b>«🔄 Надіслати новий код»</b> нижче та надішліть отриманий код <b>із пробілами</b> (наприклад: <code>1 2 3 4 5</code>):",
        "en": "⏱ <b>Confirmation code expired or was revoked by Telegram.</b>\n\n💡 <i>Telegram automatically invalidates codes sent as plain numbers or if the timer expired.</i>\n\n👉 Click <b>\"🔄 Resend new code\"</b> below and send the new code <b>with spaces</b> (e.g. <code>1 2 3 4 5</code>):"
    },
    "code_invalid": {
        "ru": "❌ <b>Неверный код подтверждения.</b>\n\nПожалуйста, отправьте код с пробелами (например: <code>1 2 3 4 5</code>) или запросите новый код кнопкой ниже:",
        "uk": "❌ <b>Невірний код підтвердження.</b>\n\nБудь ласка, надішліть код із пробілами (наприклад: <code>1 2 3 4 5</code>) або запросіть новий код кнопкою нижче:",
        "en": "❌ <b>Invalid confirmation code.</b>\n\nPlease enter the code with spaces (e.g. <code>1 2 3 4 5</code>) or request a new code using the button below:"
    },
    "btn_resend_code": {"ru": "🔄 Отправить новый код", "uk": "🔄 Надіслати новий код", "en": "🔄 Resend new code"},
    "code_resent": {
        "ru": "🔑 <b>Новый код запрошен!</b>\n\nПроверьте Telegram или SMS и отправьте код <b>с пробелами</b> (например: <code>1 2 3 4 5</code>):",
        "uk": "🔑 <b>Новий код запитано!</b>\n\nПеревірте Telegram або SMS та надішліть код <b>із пробілами</b> (наприклад: <code>1 2 3 4 5</code>):",
        "en": "🔑 <b>Fresh code requested!</b>\n\nCheck Telegram or SMS and enter the code <b>with spaces</b> (e.g. <code>1 2 3 4 5</code>):"
    },
    "invalid_code_digits": {
        "ru": "❌ Код не распознан. Отправьте цифры кода с пробелами (например: <code>1 2 3 4 5</code>):",
        "uk": "❌ Код не розпізнано. Надішліть цифри коду з пробілами (наприклад: <code>1 2 3 4 5</code>):",
        "en": "❌ Code not recognized. Send code digits with spaces (e.g. <code>1 2 3 4 5</code>):"
    },
    "account_added": {"ru": "✅ Аккаунт {phone} успешно добавлен!\n👥 Найдено групп: {groups}", "uk": "✅ Акаунт {phone} успішно додано!\n👥 Знайдено груп: {groups}", "en": "✅ Account {phone} added successfully!\n👥 Groups found: {groups}"},
    "select_account_delete": {"ru": "🗑 Выберите аккаунт для удаления:", "uk": "🗑 Виберіть акаунт для видалення:", "en": "🗑 Select account to delete:"},
    "account_deleted": {"ru": "✅ Аккаунт {phone} удалён", "uk": "✅ Акаунт {phone} видалено", "en": "✅ Account {phone} deleted"},
    "no_accounts": {"ru": "❌ Нет добавленных аккаунтов. Сначала добавьте аккаунт.", "uk": "❌ Немає доданих акаунтів. Спочатку додайте аккаунт.", "en": "❌ No accounts. Please add an account first."},
    "active_accounts_title": {"ru": "<b>Активные аккаунты:</b>", "uk": "<b>Активні акаунти:</b>", "en": "<b>Active accounts:</b>"},
    
    # Messages
    "manage_messages_title": {"ru": "<b>✉️ Управление сообщениями</b>", "uk": "<b>✉️ Керування повідомленнями</b>", "en": "<b>✉️ Messages Management</b>"},
    "select_account": {"ru": "📱 Выберите аккаунт:", "uk": "📱 Виберіть акаунт:", "en": "📱 Select account:"},
    "send_message_prompt": {
        "ru": "📝 Отправьте сообщение (текст, фото с подписью или просто фото):\n\n💡 <b>Поддержка Spintax и тегов рандомизации:</b>\n• <code>{Привет|Здравствуйте|Добрый день}</code> — случайный выбор из вариантов\n• <code>{time_greeting}</code> — приветствие по времени суток (утро/день/вечер)\n• <code>{random_emoji}</code> — случайный нейтральный эмодзи\n• <i>Поддерживается жирный, курсив, ссылки и премиум-эмодзи.</i>",
        "uk": "📝 Надішліть повідомлення (текст, фото з підписом або просто фото):\n\n💡 <b>Підтримка Spintax та тегів рандомізації:</b>\n• <code>{Привіт|Вітаю|Доброго дня}</code> — випадковий вибір із варіантів\n• <code>{time_greeting}</code> — привітання за часом доби (ранок/день/вечір)\n• <code>{random_emoji}</code> — випадковий нейтральний емодзі\n• <i>Підтримується жирний, курсив, посилання та преміум-емодзі.</i>",
        "en": "📝 Send message (text, photo with caption, or photo only):\n\n💡 <b>Spintax & Dynamic Tags supported:</b>\n• <code>{Hello|Hi|Greetings}</code> — random choice from options\n• <code>{time_greeting}</code> — time-aware greeting (morning/afternoon/evening)\n• <code>{random_emoji}</code> — random subtle emoji\n• <i>Bold, italic, links, and premium emojis are fully supported.</i>"
    },
    "message_added": {"ru": "✅ Сообщение успешно сохранено!", "uk": "✅ Повідомлення успішно збережено!", "en": "✅ Message saved successfully!"},
    "message_empty_error": {"ru": "❌ Сообщение не может быть пустым. Отправьте текст или фото.", "uk": "❌ Повідомлення не може бути порожнім. Надішліть текст або фото.", "en": "❌ Message cannot be empty. Send text or photo."},
    "no_messages_for_account": {"ru": "❌ Для аккаунта {phone} нет сохранённых сообщений.", "uk": "❌ Для акаунта {phone} немає збережених повідомлень.", "en": "❌ No saved messages for {phone}."},
    "messages_for_account_title": {"ru": "<b>Сообщения для {phone}:</b>", "uk": "<b>Повідомлення для {phone}:</b>", "en": "<b>Messages for {phone}:</b>"},
    "message_item": {"ru": "✉️ Сообщение {idx}: {text}", "uk": "✉️ Повідомлення {idx}: {text}", "en": "✉️ Message {idx}: {text}"},
    "del_msg_btn": {"ru": "🗑 Удалить №{idx}", "uk": "🗑 Видалити №{idx}", "en": "🗑 Delete #{idx}"},
    "message_deleted": {"ru": "✅ Сообщение удалено", "uk": "✅ Повідомлення видалено", "en": "✅ Message deleted"},
    "with_photo": {"ru": " [с фото]", "uk": " [з фото]", "en": " [with photo]"},
    
    # Groups
    "groups_page_title": {"ru": "👥 Группы для <code>{phone}</code> (Стр. {page}/{total_pages}):", "uk": "👥 Групи для <code>{phone}</code> (Стор. {page}/{total_pages}):", "en": "👥 Groups for <code>{phone}</code> (Page {page}/{total_pages}):"},
    "no_groups_found": {"ru": "❌ У аккаунта {phone} не найдено групп или каналов.", "uk": "❌ В акаунта {phone} не знайдено груп або каналів.", "en": "❌ No groups or channels found for {phone}."},
    "selected_count_alert": {"ru": "✅ Выбрано {count} групп на странице!", "uk": "✅ Вибрано {count} груп на сторінці!", "en": "✅ Selected {count} groups on page!"},
    "deselected_count_alert": {"ru": "❌ Снято {count} групп на странице!", "uk": "❌ Знято {count} груп на сторінці!", "en": "❌ Deselected {count} groups on page!"},
    "copy_selection_title": {"ru": "📋 Скопировать выбор групп из <code>{phone}</code> на:", "uk": "📋 Скопіювати вибір груп з <code>{phone}</code> на:", "en": "📋 Copy group selection from <code>{phone}</code> to:"},
    "copy_success_alert": {"ru": "✅ Скопировано {copied} групп.\n⚠️ Пропущено {skipped} (нет у целевого аккаунта).", "uk": "✅ Скопійовано {copied} груп.\n⚠️ Пропущено {skipped} (немає в цільового акаунта).", "en": "✅ Copied {copied} groups.\n⚠️ Skipped {skipped} (not in target account)."},
    "no_similar_accounts": {"ru": "❌ Нет других аккаунтов с пересекающимися группами.", "uk": "❌ Немає інших акаунтів зі спільними групами.", "en": "❌ No other accounts share groups with this one."},
    "no_groups_selected": {"ru": "❌ У этого аккаунта нет выбранных групп.", "uk": "❌ В цього акаунта немає обраних груп.", "en": "❌ No groups selected for this account."},
    "btn_refresh_groups": {"ru": "🔄 Обновить группы из Telegram", "uk": "🔄 Оновити групи з Telegram", "en": "🔄 Refresh groups from Telegram"},
    "groups_refreshed": {"ru": "✅ Диалоги синхронизированы!\nВсего групп/каналов: <b>{total}</b> (новых: <b>+{new}</b>)", "uk": "✅ Діалоги синхронізовано!\nВсього груп/каналів: <b>{total}</b> (нових: <b>+{new}</b>)", "en": "✅ Dialogs synced!\nTotal groups/channels: <b>{total}</b> (new: <b>+{new}</b>)"},
    "refreshing_groups": {"ru": "🔄 Сканирование Telegram диалогов...", "uk": "🔄 Сканування Telegram діалогів...", "en": "🔄 Scanning Telegram dialogs..."},
    "account_already_authorized": {"ru": "✅ <b>Аккаунт {phone} уже авторизован!</b>\nСессия активна, обновляем список групп...", "uk": "✅ <b>Акаунт {phone} вже авторизований!</b>\nСесія активна, оновлюємо список груп...", "en": "✅ <b>Account {phone} is already authorized!</b>\nSession active, refreshing group list..."},
    
    # Spam start & process
    "spam_already_running": {"ru": "❌ Рассылка уже запущена. Сначала остановите её.", "uk": "❌ Розсилка вже запущена. Спочатку зупиніть її.", "en": "❌ Mailing is already running. Please stop it first."},
    "select_spam_accounts": {"ru": "📱 Выберите аккаунты для рассылки:", "uk": "📱 Виберіть акаунти для розсилки:", "en": "📱 Select accounts for mailing:"},
    "btn_continue": {"ru": "➡️ Продолжить", "uk": "➡️ Продовжити", "en": "➡️ Continue"},
    "select_at_least_one_acc": {"ru": "❌ Выберите хотя бы один аккаунт для запуска.", "uk": "❌ Виберіть хоча б один акаунт для запуску.", "en": "❌ Please select at least one account."},
    "select_spam_mode": {"ru": "📤 Выберите режим рассылки:\n\n• <b>Сразу во все</b>: отправляет во все выбранные группы по очереди\n• <b>По очереди</b>: отправляет в одну случайную группу за цикл\n• <b>Случайный выбор</b>: отправляет в случайную подвыборку групп", "uk": "📤 Виберіть режим розсилки:\n\n• <b>Одразу в усі</b>: надсилає в усі вибрані групи по черзі\n• <b>По черзі</b>: надсилає в одну випадкову групу за цикл\n• <b>Випадковий вибір</b>: надсилає у випадкову вибірку груп", "en": "📤 Select mailing mode:\n\n• <b>All groups</b>: sends to all selected groups in turn\n• <b>Rotation</b>: sends to one random group per cycle\n• <b>Random sample</b>: sends to a randomized subset of groups"},
    "enter_interval": {"ru": "⏱ Введите интервал между отправками в секундах (рекомендуется от 60 до 180 сек для защиты от блокировок):", "uk": "⏱ Введіть інтервал між відправками в секундах (рекомендується від 60 до 180 сек для захисту від блокувань):", "en": "⏱ Enter delay interval in seconds (recommended 60–180s for anti-ban safety):"},
    "invalid_interval": {"ru": "❌ Интервал должен быть целым числом больше 5 секунд.", "uk": "❌ Інтервал має бути цілим числом більше 5 секунд.", "en": "❌ Interval must be an integer greater than 5 seconds."},
    "spam_started": {"ru": "✅ Рассылка успешно запущена с защитой от блокировок и рандомизацией задержек!", "uk": "✅ Розсилку успішно запущено із захистом від блокувань та рандомізацією пауз!", "en": "✅ Mailing successfully started with anti-ban throttling and jitter!"},
    "spam_stopped": {"ru": "🛑 Рассылка остановлена.", "uk": "🛑 Розсилку зупинено.", "en": "🛑 Mailing stopped."},
    
    # Reports & clearing
    "reports_title": {"ru": "<b>📈 Последние отправки:</b>", "uk": "<b>📈 Останні відправки:</b>", "en": "<b>📈 Recent Dispatches:</b>"},
    "no_reports": {"ru": "📊 Отчётов пока нет. Запустите рассылку для сбора статистики.", "uk": "📊 Звітів поки немає. Запустіть розсилку для збору статистики.", "en": "📊 No reports yet. Start mailing to gather stats."},
    "reports_cleared": {"ru": "✅ Все отчёты очищены.", "uk": "✅ Усі звіти очищено.", "en": "✅ Reports cleared."},
    "settings_title": {"ru": "<b>⚙️ Настройки бота</b>", "uk": "<b>⚙️ Налаштування бота</b>", "en": "<b>⚙️ Bot Settings</b>"},
    "clear_data_title": {"ru": "<b>🗑 Очистка данных</b>\n<i>Выберите, что хотите удалить:</i>", "uk": "<b>🗑 Очищення даних</b>\n<i>Виберіть, що бажаєте видалити:</i>", "en": "<b>🗑 Data Purge</b>\n<i>Select what to clear:</i>"},
    "accounts_cleared": {"ru": "✅ Все аккаунты удалены.", "uk": "✅ Усі акаунти видалено.", "en": "✅ All accounts cleared."},
    "messages_cleared": {"ru": "✅ Все сообщения удалены.", "uk": "✅ Усі повідомлення видалено.", "en": "✅ All messages cleared."},
    "groups_cleared": {"ru": "✅ Выбор групп очищен.", "uk": "✅ Вибір груп очищено.", "en": "✅ Group selections cleared."},
    "unauthorized_access": {"ru": "⛔ Доступ запрещён. Вы не являетесь администратором бота.", "uk": "⛔ Доступ заборонено. Ви не є адміністратором бота.", "en": "⛔ Access denied. You are not authorized to use this bot."},
    "language_changed": {"ru": "✅ Язык интерфейса изменён на Русский!", "uk": "✅ Мову інтерфейсу змінено на Українську!", "en": "✅ Interface language set to English!"},
    "select_language": {"ru": "🌐 Выберите язык интерфейса:", "uk": "🌐 Оберіть мову інтерфейсу:", "en": "🌐 Choose interface language:"},
    
    # Password Protection
    "enter_bot_password": {"ru": "🔒 <b>Вход в панель управления</b>\n\nБот защищён паролем. Пожалуйста, введите пароль для доступа:", "uk": "🔒 <b>Вхід до панелі керування</b>\n\nБот захищений паролем. Будь ласка, введіть пароль для доступу:", "en": "🔒 <b>Control Panel Login</b>\n\nThis bot is password-protected. Please enter the password to access:"},
    "password_correct": {"ru": "✅ Пароль верный! Доступ предоставлен.", "uk": "✅ Пароль вірний! Доступ надано.", "en": "✅ Password accepted! Access granted."},
    "password_incorrect": {"ru": "❌ Неверный пароль. Попробуйте снова:", "uk": "❌ Невірний пароль. Спробуйте ще раз:", "en": "❌ Incorrect password. Please try again:"},
    "btn_change_password": {"ru": "🔐 Пароль бота", "uk": "🔐 Пароль бота", "en": "🔐 Bot Password"},
    "btn_logout": {"ru": "🚪 Выйти", "uk": "🚪 Вийти", "en": "🚪 Log out"},
    "logged_out": {"ru": "🚪 Вы успешно вышли из панели управления.", "uk": "🚪 Ви успішно вийшли з панелі керування.", "en": "🚪 You have successfully logged out."},
    "enter_new_password": {"ru": "🔐 Введите новый пароль для бота:\n<i>(Или отправьте <code>off</code> для отключения защиты паролем)</i>", "uk": "🔐 Введіть новий пароль для бота:\n<i>(Або надішліть <code>off</code> для вимкнення захисту паролем)</i>", "en": "🔐 Enter new password for the bot:\n<i>(Or send <code>off</code> to disable password protection)</i>"},
    "password_updated": {"ru": "✅ Пароль бота успешно обновлён!", "uk": "✅ Пароль бота успішно оновлено!", "en": "✅ Bot password updated successfully!"},
    "password_disabled": {"ru": "✅ Защита паролем успешно отключена.", "uk": "✅ Захист паролем успішно вимкнено.", "en": "✅ Password protection disabled."},
    
    # Scheduler & Limits
    "status_scheduler": {"ru": "Расписание", "uk": "Розклад", "en": "Scheduler"},
    "scheduler_title": {"ru": "<b>⏰ Планировщик и лимиты</b>\n\nНастройте рабочие часы и дневные лимиты сообщений для защиты аккаунтов от блокировок.", "uk": "<b>⏰ Планувальник та ліміти</b>\n\nНалаштуйте робочі години та денні ліміти повідомлень для захисту акаунтів від блокувань.", "en": "<b>⏰ Scheduler & Limits</b>\n\nConfigure operating hours and daily message limits for anti-ban account protection."},
    "scheduler_status_label": {"ru": "Статус", "uk": "Статус", "en": "Status"},
    "scheduler_hours_label": {"ru": "Рабочие часы", "uk": "Робочі години", "en": "Operating hours"},
    "scheduler_limit_label": {"ru": "Дневной лимит на аккаунт", "uk": "Денний ліміт на акаунт", "en": "Daily limit per account"},
    "scheduler_today_stats": {"ru": "<b>📊 Отправлено сегодня:</b>", "uk": "<b>📊 Відправлено сьогодні:</b>", "en": "<b>📊 Sent today:</b>"},
    "btn_toggle_scheduler": {"ru": "🔄 Переключить вкл/выкл", "uk": "🔄 Перемкнути увімк/вимк", "en": "🔄 Toggle ON/OFF"},
    "btn_change_hours": {"ru": "🕒 Изменить рабочие часы", "uk": "🕒 Змінити робочі години", "en": "🕒 Change Operating Hours"},
    "btn_change_limit": {"ru": "📊 Изменить дневной лимит", "uk": "📊 Змінити денний ліміт", "en": "📊 Change Daily Limit"},
    "select_hours_preset": {"ru": "🕒 <b>Выберите готовый интервал или введите свой:</b>", "uk": "🕒 <b>Оберіть готовий інтервал або введіть свій:</b>", "en": "🕒 <b>Select a time preset or enter custom hours:</b>"},
    "select_limit_preset": {"ru": "📊 <b>Выберите суточный лимит сообщений на один аккаунт:</b>", "uk": "📊 <b>Оберіть добовий ліміт повідомлень на один акаунт:</b>", "en": "📊 <b>Select daily message limit per account:</b>"},
    "hours_updated": {"ru": "✅ Рабочие часы обновлены: <b>{hours}</b>", "uk": "✅ Робочі години оновлено: <b>{hours}</b>", "en": "✅ Operating hours updated: <b>{hours}</b>"},
    "limit_updated": {"ru": "✅ Дневной лимит обновлён: <b>{limit}</b>", "uk": "✅ Денний ліміт оновлено: <b>{limit}</b>", "en": "✅ Daily limit updated: <b>{limit}</b>"},
    "scheduler_toggled": {"ru": "✅ Планировщик {status}!", "uk": "✅ Планувальник {status}!", "en": "✅ Scheduler {status}!"},
    "enter_custom_hours": {"ru": "✍️ Введите рабочие часы в формате <code>ЧЧ:ММ-ЧЧ:ММ</code> (например: <code>09:00-22:00</code>):", "uk": "✍️ Введіть робочі години у форматі <code>ГГ:ХХ-ГГ:ХХ</code> (наприклад: <code>09:00-22:00</code>):", "en": "✍️ Enter operating hours in <code>HH:MM-HH:MM</code> format (e.g. <code>09:00-22:00</code>):"},
    "invalid_hours_format": {"ru": "❌ Неверный формат времени. Используйте ЧЧ:ММ-ЧЧ:ММ (например: <code>09:00-22:00</code>).", "uk": "❌ Невірний формат часу. Використовуйте ГГ:ХХ-ГГ:ХХ (наприклад: <code>09:00-22:00</code>).", "en": "❌ Invalid time format. Use HH:MM-HH:MM (e.g. <code>09:00-22:00</code>)."},
    "enter_custom_limit": {"ru": "✍️ Введите число сообщений в день на один аккаунт (от 1 до 500, или 0 для отключения):", "uk": "✍️ Введіть кількість повідомлень на день на один акаунт (від 1 до 500, або 0 для вимкнення):", "en": "✍️ Enter daily messages per account (from 1 to 500, or 0 for unlimited):"},
    "invalid_limit_format": {"ru": "❌ Лимит должен быть целым числом от 0 до 1000.", "uk": "❌ Ліміт має бути цілим числом від 0 до 1000.", "en": "❌ Limit must be an integer between 0 and 1000."},
    "limit_unlimited": {"ru": "Без ограничений", "uk": "Без обмежень", "en": "Unlimited"},
    "limit_msgs": {"ru": "{count} сообщ./день", "uk": "{count} повід./день", "en": "{count} msgs/day"},
    "btn_custom_input": {"ru": "✍️ Ввести вручную", "uk": "✍️ Ввести вручну", "en": "✍️ Custom Input"},
    "btn_no_limit": {"ru": "♾️ Без лимита", "uk": "♾️ Без ліміту", "en": "♾️ Unlimited"},
    "btn_back_to_scheduler": {"ru": "⬅️ К планировщику", "uk": "⬅️ До планувальника", "en": "⬅️ Back to Scheduler"}
}

def t(key: str, lang: str = "ru", **kwargs) -> str:
    """Get localized text by key and format with kwargs."""
    lang_dict = TRANSLATIONS.get(key, {})
    text = lang_dict.get(lang) or lang_dict.get(DEFAULT_LANGUAGE, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
