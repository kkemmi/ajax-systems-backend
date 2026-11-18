from app.dao.entity_daos import (DeviceDao, ObjectDao, RoomDao, UserDao,
                                 UserObjectAccessDao, ZoneDao)
from app.dto.base_dto import CompositeDTO
from app.dto.entities import ObjectDTO, RoomDTO, UserAccessDTO, ZoneDTO
from app.exceptions import ConflictError
from app.service.base_service import BaseService


class ObjectService(BaseService):
    NAME = "Об'єкт"
    FILTERS = ("owner_id",)

    def __init__(self):
        super().__init__(ObjectDao(), ObjectDTO)
        self.user_dao = UserDao()
        self.zone_dao = ZoneDao()
        self.room_dao = RoomDao()
        self.device_dao = DeviceDao()
        self.access_dao = UserObjectAccessDao()

    def _check_name(self, owner_id, name, existing=None):
        self._unique(self.dao.find_one_by(owner_id=owner_id, name=name), "object_id", existing,
                     "У цього власника вже є об'єкт з такою назвою")

    def _grant_owner_access(self, owner_id, object_id):
        if self.access_dao.find_one_by(user_id=owner_id, object_id=object_id) is None:
            self.access_dao.insert({"user_id": owner_id, "object_id": object_id,
                                    "granted_at": self.now()})

    def before_create(self, clean):
        self._require(self.user_dao, clean["owner_id"], "Користувач")
        self._check_name(clean["owner_id"], clean["name"])
        return clean

    def after_create(self, row):
        # Бізнес-правило: власник автоматично отримує доступ до свого об'єкта
        self._grant_owner_access(row["owner_id"], row["object_id"])

    def before_update(self, existing, clean):
        owner = clean.get("owner_id", existing["owner_id"])
        if "owner_id" in clean:
            self._require(self.user_dao, owner, "Користувач")
        self._check_name(owner, clean.get("name", existing["name"]), existing)
        return clean

    def after_update(self, old_row, new_row):
        if old_row["owner_id"] != new_row["owner_id"]:
            self._grant_owner_access(new_row["owner_id"], new_row["object_id"])

    def before_delete(self, existing):
        if self.device_dao.find_by_object(existing["object_id"]):
            raise ConflictError("Спочатку видаліть датчики цього об'єкта")

    # ---- вивід зв'язків ----
    def get_zones(self, object_id):
        self._get_row(object_id)
        return [ZoneDTO.from_row(r) for r in self.zone_dao.find_by(object_id=object_id)]

    def get_rooms(self, object_id):
        self._get_row(object_id)
        return [RoomDTO.from_row(r) for r in self.room_dao.find_by(object_id=object_id)]

    def get_all_with_zones(self):
        """M:1: для кожного об'єкта вивести його зони."""
        zones = {}
        for z in self.zone_dao.find_all():
            zones.setdefault(z["object_id"], []).append(ZoneDTO.from_row(z))
        return [CompositeDTO(ObjectDTO.from_row(o), zones=zones.get(o["object_id"], []))
                for o in self.dao.find_all()]

    def get_details(self, object_id):
        """Один об'єкт разом із зонами та приміщеннями."""
        obj = self._get_row(object_id)
        return CompositeDTO(
            ObjectDTO.from_row(obj),
            zones=[ZoneDTO.from_row(r) for r in self.zone_dao.find_by(object_id=object_id)],
            rooms=[RoomDTO.from_row(r) for r in self.room_dao.find_by(object_id=object_id)])

    # M:M (users <-> objects)
    def get_users(self, object_id):
        self._get_row(object_id)
        return [UserAccessDTO.from_row(r) for r in self.user_dao.find_for_object(object_id)]

    def get_all_with_users(self):
        """Для кожного об'єкта: усі користувачі, які мають до нього доступ."""
        grouped = {}
        for r in self.user_dao.find_all_object_links():
            grouped.setdefault(r["link_object_id"], []).append(UserAccessDTO.from_row(r))
        return [CompositeDTO(ObjectDTO.from_row(o), users=grouped.get(o["object_id"], []))
                for o in self.dao.find_all()]


object_service = ObjectService()
