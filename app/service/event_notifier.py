"""Створення системних сповіщень при появі події датчика.

Бізнес-правило: для кожного ввімкненого налаштування сповіщень
(notification_settings) цього об'єкта та типу події створюється запис
у system_notifications (по одному на кожного користувача й канал).
"""
from datetime import datetime

from app.dao.entity_daos import DeviceDao, NotificationSettingDao, SystemNotificationDao

EVENT_TITLES = {
    "motion": "Виявлено рух",
    "door_open": "Двері відчинено",
    "fire_alarm": "Пожежна тривога",
    "leak": "Виявлено протікання",
    "low_battery": "Низький заряд батареї",
    "tamper": "Тривога вскриття",
    "glass_break": "Розбиття скла",
    "connection_lost": "Втрата зв'язку",
}


class EventNotifier:
    def __init__(self):
        self.device_dao = DeviceDao()
        self.setting_dao = NotificationSettingDao()
        self.notification_dao = SystemNotificationDao()

    def dispatch(self, event_row):
        """Повертає кількість створених сповіщень."""
        object_id = self.device_dao.find_object_id(event_row["device_id"])
        if object_id is None:
            return 0
        title = EVENT_TITLES.get(event_row["event_type"], event_row["event_type"])
        message = event_row.get("details") or title
        created = 0
        for s in self.setting_dao.find_enabled(object_id, event_row["event_type"]):
            self.notification_dao.insert({
                "user_id": s["user_id"], "object_id": object_id,
                "event_id": event_row["event_id"], "channel": s["channel"],
                "title": title, "message": message[:255],
                "sent_at": datetime.now().replace(microsecond=0), "is_read": False,
            })
            created += 1
        return created
