from app.dao.entity_daos import DeviceDao, ObjectDao, RoomDao, ZoneDao
from app.dto.entities import DeviceDTO, RoomDTO
from app.exceptions import ConflictError, ValidationError
from app.service.base_service import BaseService


class RoomService(BaseService):
    NAME = "Приміщення"
    FILTERS = ("object_id", "zone_id", "room_type")

    def __init__(self):
        super().__init__(RoomDao(), RoomDTO)
        self.object_dao = ObjectDao()
        self.zone_dao = ZoneDao()
        self.device_dao = DeviceDao()

    def _check_zone(self, object_id, zone_id):
        if zone_id is None:
            return
        zone = self._require(self.zone_dao, zone_id, "Зона")
        if zone["object_id"] != object_id:     # бізнес-правило: зона з того ж об'єкта
            raise ValidationError("Зона належить іншому об'єкту")

    def _check_name(self, object_id, name, existing=None):
        self._unique(self.dao.find_one_by(object_id=object_id, name=name), "room_id", existing,
                     "У цьому об'єкті вже є приміщення з такою назвою")

    def before_create(self, clean):
        self._require(self.object_dao, clean["object_id"], "Об'єкт")
        self._check_zone(clean["object_id"], clean.get("zone_id"))
        self._check_name(clean["object_id"], clean["name"])
        return clean

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "object_id")
        if "zone_id" in clean:
            self._check_zone(existing["object_id"], clean["zone_id"])
        self._check_name(existing["object_id"], clean.get("name", existing["name"]), existing)
        return clean

    def before_delete(self, existing):
        if self.device_dao.find_by(room_id=existing["room_id"]):
            raise ConflictError("У приміщенні є датчики: спочатку видаліть їх")

    def get_devices(self, room_id):
        """M:1: датчики приміщення."""
        self._get_row(room_id)
        return [DeviceDTO.from_row(r) for r in self.device_dao.find_by(room_id=room_id)]


room_service = RoomService()
