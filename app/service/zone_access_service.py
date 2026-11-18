from app.dao.entity_daos import UserObjectAccessDao, ZoneAccessDao, ZoneDao
from app.dto.entities import ZoneAccessDTO
from app.exceptions import ValidationError
from app.service.base_service import BaseService


class ZoneAccessService(BaseService):
    NAME = "Доступ до зони"
    FILTERS = ("access_id", "zone_id", "access_level")

    def __init__(self):
        super().__init__(ZoneAccessDao(), ZoneAccessDTO)
        self.access_dao = UserObjectAccessDao()
        self.zone_dao = ZoneDao()

    def before_create(self, clean):
        access = self._require(self.access_dao, clean["access_id"], "Запис доступу до об'єкта")
        zone = self._require(self.zone_dao, clean["zone_id"], "Зона")
        if zone["object_id"] != access["object_id"]:   # бізнес-правило
            raise ValidationError("Зона належить іншому об'єкту, ніж запис доступу")
        self._unique(self.dao.find_one_by(access_id=clean["access_id"], zone_id=clean["zone_id"]),
                     "zone_access_id", None, "Для цього доступу рівень у цій зоні вже задано")
        clean.setdefault("access_level", "guest")
        return clean

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "access_id", "zone_id")
        return clean


zone_access_service = ZoneAccessService()
