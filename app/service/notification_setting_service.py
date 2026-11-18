from app.dao.entity_daos import NotificationSettingDao, ObjectDao, UserDao, UserObjectAccessDao
from app.dto.entities import NotificationSettingDTO
from app.exceptions import ValidationError
from app.service.base_service import BaseService


class NotificationSettingService(BaseService):
    NAME = "Налаштування сповіщень"
    FILTERS = ("user_id", "object_id", "event_type", "channel")

    def __init__(self):
        super().__init__(NotificationSettingDao(), NotificationSettingDTO)
        self.user_dao = UserDao()
        self.object_dao = ObjectDao()
        self.access_dao = UserObjectAccessDao()

    def _check_unique(self, user_id, object_id, event_type, channel, existing=None):
        self._unique(self.dao.find_one_by(user_id=user_id, object_id=object_id,
                                          event_type=event_type, channel=channel),
                     "setting_id", existing, "Таке налаштування сповіщень уже існує")

    def before_create(self, clean):
        self._require(self.user_dao, clean["user_id"], "Користувач")
        self._require(self.object_dao, clean["object_id"], "Об'єкт")
        if self.access_dao.find_one_by(user_id=clean["user_id"], object_id=clean["object_id"]) is None:
            raise ValidationError("Користувач не має доступу до цього об'єкта")   # бізнес-правило
        self._check_unique(clean["user_id"], clean["object_id"], clean["event_type"], clean["channel"])
        clean.setdefault("is_enabled", True)
        return clean

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "user_id", "object_id")
        self._check_unique(existing["user_id"], existing["object_id"],
                           clean.get("event_type", existing["event_type"]),
                           clean.get("channel", existing["channel"]), existing)
        return clean


notification_setting_service = NotificationSettingService()
