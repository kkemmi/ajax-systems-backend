from app.dao.entity_daos import ObjectDao, RoomDao, ZoneAccessDao, ZoneDao
from app.dto.base_dto import CompositeDTO
from app.dto.entities import RoomDTO, ZoneDTO, ZoneUserDTO
from app.service.base_service import BaseService


class ZoneService(BaseService):
    NAME = "Зону"
    FILTERS = ("object_id",)

    def __init__(self):
        super().__init__(ZoneDao(), ZoneDTO)
        self.object_dao = ObjectDao()
        self.room_dao = RoomDao()
        self.zone_access_dao = ZoneAccessDao()

    def _check_name(self, object_id, name, existing=None):
        self._unique(self.dao.find_one_by(object_id=object_id, name=name), "zone_id", existing,
                     "У цьому об'єкті вже є зона з такою назвою")

    def before_create(self, clean):
        self._require(self.object_dao, clean["object_id"], "Об'єкт")
        self._check_name(clean["object_id"], clean["name"])
        return clean

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "object_id")
        self._check_name(existing["object_id"], clean.get("name", existing["name"]), existing)
        return clean

    # ---- вивід зв'язків ----
    def get_rooms(self, zone_id):
        self._get_row(zone_id)
        return [RoomDTO.from_row(r) for r in self.room_dao.find_by(zone_id=zone_id)]

    def get_all_with_rooms(self):
        """M:1: для кожної зони вивести її приміщення."""
        rooms = {}
        for r in self.room_dao.find_all():
            if r["zone_id"] is not None:
                rooms.setdefault(r["zone_id"], []).append(RoomDTO.from_row(r))
        return [CompositeDTO(ZoneDTO.from_row(z), rooms=rooms.get(z["zone_id"], []))
                for z in self.dao.find_all()]

    def get_users(self, zone_id):
        """M:M: користувачі, які мають доступ до зони, та їхні рівні."""
        self._get_row(zone_id)
        return [ZoneUserDTO.from_row(r) for r in self.zone_access_dao.find_users_of_zone(zone_id)]


zone_service = ZoneService()
