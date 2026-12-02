import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import utils.config as config
import utils.i18n as i18n
import utils.spintax as spintax
import database.sqlite as db
import core.client as client
import core.group_manager as gm

def run_tests():
    print("Testing i18n...")
    assert i18n.t("btn_status", "ru") == "📊 Статус"
    assert i18n.t("btn_status", "uk") == "📊 Статус"
    assert i18n.t("btn_status", "en") == "📊 Status"
    assert i18n.t("status_running", "uk") == "🟢 Запущена"
    assert i18n.t("status_running", "en") == "🟢 Running"
    print("i18n tests passed.")

    print("Testing spintax & message randomization...")
    text_spintax = "{Hello|Hi|Greetings}, {world|friends}! {time_greeting} {random_emoji}"
    res, _ = spintax.randomize_message(text_spintax, lang="en")
    print(f"Spintax result (EN): {res}")
    assert any(g in res for g in ["Hello", "Hi", "Greetings"])
    assert any(w in res for w in ["world", "friends"])

    # Test entity offset preservation in spintax
    raw_template = "Start {abc|defghij} middle **bold**"
    entities = [{"type": "bold", "offset": 26, "length": 8}]
    rand_text, rand_entities = spintax.parse_spintax(raw_template, entities)
    print(f"Parsed text: '{rand_text}', entities: {rand_entities}")
    assert len(rand_entities) == 1
    assert rand_entities[0]["type"] == "bold"
    print("Spintax tests passed.")

    print("Testing DB operations...")
    db.init_db()
    count = db.get_reports_count()
    print(f"Current reports count: {count}")
    
    db.save_settings(mode="random", interval=90, language="uk")
    db.load_settings()
    assert db.sending_mode == "random"
    assert db.sending_interval == 90
    assert db.current_language == "uk"
    print("DB settings tests passed.")

    print("Testing group manager pagination...")
    avail = {"+12345": [("Group 1", type("E", (), {"id": 101})()), ("Group 2", type("E", (), {"id": 102})())]}
    sel = {"+12345": []}
    
    added = gm.select_all_page_groups(sel, avail, "+12345", 0, 10)
    assert added == 2
    assert len(sel["+12345"]) == 2
    
    deselected = gm.deselect_all_page_groups(sel, avail, "+12345", 0, 10)
    assert deselected == 2
    assert len(sel["+12345"]) == 0
    
    kb = gm.build_groups_keyboard("+12345", 0, 1, avail["+12345"], {101}, "en")
    assert kb is not None
    print("Group manager tests passed.")

    print("Testing client entities and client factory...")
    test_client = client.create_telegram_client("+12345")
    assert test_client is not None
    
    entities_data = [{"type": "bold", "offset": 0, "length": 5}]
    telethon_entities = client.build_entities_from_data(entities_data)
    assert len(telethon_entities) == 1
    print("Client tests passed.")

    print("Testing bot password & authorization...")
    db.set_bot_password("mypass123")
    assert db.get_bot_password() == "mypass123"
    
    test_uid = 987654321
    assert not db.is_user_authorized_in_db(test_uid)
    db.add_authorized_user(test_uid)
    assert db.is_user_authorized_in_db(test_uid)
    db.remove_authorized_user(test_uid)
    assert not db.is_user_authorized_in_db(test_uid)
    
    # Disable password
    db.set_bot_password("")
    assert db.get_bot_password() == ""
    print("Password & auth tests passed.")

    print("Testing is_writable_entity filter...")
    class MockEntity:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    e_broadcast = MockEntity(id=1, broadcast=True, creator=False, admin_rights=None)
    e_broadcast_admin = MockEntity(id=2, broadcast=True, creator=False, admin_rights=MockEntity(post_messages=True))
    e_open_group = MockEntity(id=3, broadcast=False, megagroup=True)
    e_muted_group = MockEntity(id=4, broadcast=False, megagroup=True, banned_rights=MockEntity(send_messages=True))
    e_closed_group = MockEntity(id=5, broadcast=False, megagroup=True, default_banned_rights=MockEntity(send_messages=True), creator=False, admin_rights=None)

    assert not gm.is_writable_entity(e_broadcast)
    assert gm.is_writable_entity(e_broadcast_admin)
    assert gm.is_writable_entity(e_open_group)
    assert not gm.is_writable_entity(e_muted_group)
    assert not gm.is_writable_entity(e_closed_group)
    print("is_writable_entity tests passed.")

    print("Testing scheduler & daily limits...")
    db.save_scheduler_settings(enabled=True, start_time="08:30", end_time="21:45", daily_limit=45)
    sched = db.load_scheduler_settings()
    assert sched["enabled"] is True
    assert sched["start_time"] == "08:30"
    assert sched["end_time"] == "21:45"
    assert sched["daily_limit"] == 45
    
    from core.bot import check_schedule_window
    in_win, _ = check_schedule_window("00:00", "23:59")
    assert in_win is True
    print("Scheduler tests passed.")

    # Clean up test session file
    test_sess = os.path.join(config.SESSION_DIR, "+12345.session")
    if os.path.exists(test_sess):
        try:
            os.remove(test_sess)
        except Exception:
            pass

    print("\n✅ ALL SYSTEM TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
