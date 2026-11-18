from app.dao.entity_daos import ObjectDao, UserDao, UserObjectAccessDao
from app.dto.entities import UserObjectAccessDTO
from app.exceptions import ConflictError
from app.service.base_service import BaseService


class UserObjectAccessService(BaseService):
    NAME = "Доступ"
    FILTERS = ("user_id", "object_id")

    def __init__(self):
        super().__init__(UserObjectAccessDao(), UserObjectAccessDTO)
        self.user_dao = UserDao()
        self.object_dao = ObjectDao()

    def before_create(self, clean):
        self._require(self.user_dao, clean["user_id"], "Користувач")
        self._require(self.object_dao, clean["object_id"], "Об'єкт")
        self._unique(self.dao.find_one_by(user_id=clean["user_id"], object_id=clean["object_id"]),
                     "access_id", None, "Цей користувач уже має доступ до цього об'єкта")
        clean.setdefault("granted_at", self.now())
        return clean

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "user_id", "object_id")
        return clean

    def before_delete(self, existing):
        obj = self.object_dao.find_by_id(existing["object_id"])
        if obj and obj["owner_id"] == existing["user_id"]:
            raise ConflictError("Не можна відкликати доступ власника об'єкта")


user_object_access_service = UserObjectAccessService()
