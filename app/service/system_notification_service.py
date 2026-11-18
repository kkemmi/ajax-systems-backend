from app.dao.entity_daos import (DeviceDao, DeviceEventDao, ObjectDao, SystemNotificationDao,
                                 UserDao, UserObjectAccessDao)
from app.dto.entities import SystemNotificationDTO
from app.exceptions import NotFoundError, ValidationError
from app.service.base_service import BaseService


class SystemNotificationService(BaseService):
    NAME = "Сповіщення"
    FILTERS = ("user_id", "object_id", "channel", "is_read")

    def __init__(self):
        super().__init__(SystemNotificationDao(), SystemNotificationDTO)
        self.user_dao = UserDao()
        self.object_dao = ObjectDao()
        self.access_dao = UserObjectAccessDao()
        self.event_dao = DeviceEventDao()
        self.device_dao = DeviceDao()

    def before_create(self, clean):
        self._require(self.user_dao, clean["user_id"], "Користувач")
        self._require(self.object_dao, clean["object_id"], "Об'єкт")
        if self.access_dao.find_one_by(user_id=clean["user_id"], object_id=clean["object_id"]) is None:
            raise ValidationError("Користувач не має доступу до цього об'єкта")
        if clean.get("event_id") is not None:
            event = self._require(self.event_dao, clean["event_id"], "Подія")
            if self.device_dao.find_object_id(event["device_id"]) != clean["object_id"]:
                raise ValidationError("Подія стосується іншого об'єкта")
        clean.setdefault("sent_at", self.now())
        clean.setdefault("is_read", False)
        return clean

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "user_id", "object_id", "event_id")
        return clean

    def mark_read(self, notification_id):
        self._get_row(notification_id)
        self.dao.update(notification_id, {"is_read": True})
        return self.get_by_id(notification_id)

    def get_for_user(self, user_id, unread_only=False):
        """M:1: сповіщення конкретного користувача."""
        if self.user_dao.find_by_id(user_id) is None:
            raise NotFoundError(f"Користувача з id={user_id} не знайдено")
        return [SystemNotificationDTO.from_row(r) for r in self.dao.find_by_user(user_id, unread_only)]


system_notification_service = SystemNotificationService()
