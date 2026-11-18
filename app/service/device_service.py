from app.dao.entity_daos import DeviceDao, DeviceEventDao, DeviceSettingDao, RoomDao
from app.dto.entities import DeviceDTO, DeviceEventDTO, DeviceSettingDTO
from app.service.base_service import BaseService
from app.service.event_notifier import EventNotifier

LOW_BATTERY_THRESHOLD = 15


class DeviceService(BaseService):
    NAME = "Датчик"
    FILTERS = ("room_id", "device_type", "status")

    def __init__(self):
        super().__init__(DeviceDao(), DeviceDTO)
        self.room_dao = RoomDao()
        self.setting_dao = DeviceSettingDao()
        self.event_dao = DeviceEventDao()
        self.notifier = EventNotifier()

    def _check_serial(self, serial, existing=None):
        self._unique(self.dao.find_one_by(serial_number=serial), "device_id", existing,
                     "Датчик з таким серійним номером уже існує")

    def before_create(self, clean):
        self._require(self.room_dao, clean["room_id"], "Приміщення")
        self._check_serial(clean["serial_number"])
        clean.setdefault("status", "online")
        clean.setdefault("installed_at", self.now())
        return clean

    def before_update(self, existing, clean):
        if "room_id" in clean:
            self._require(self.room_dao, clean["room_id"], "Приміщення")
        if "serial_number" in clean:
            self._check_serial(clean["serial_number"], existing)
        return clean

    def after_update(self, old_row, new_row):
        # Бізнес-правило: коли заряд опускається до порогу, створюється подія
        # low_battery і розсилаються сповіщення відповідно до налаштувань
        old, new = old_row["battery_level"], new_row["battery_level"]
        if new is not None and new <= LOW_BATTERY_THRESHOLD and (old is None or old > LOW_BATTERY_THRESHOLD):
            event_id = self.event_dao.insert({
                "device_id": new_row["device_id"], "event_type": "low_battery",
                "occurred_at": self.now(), "details": f"Заряд {new}%"})
            self.notifier.dispatch(self.event_dao.find_by_id(event_id))

    # ---- вивід зв'язків M:1 ----
    def get_settings(self, device_id):
        self._get_row(device_id)
        return [DeviceSettingDTO.from_row(r) for r in self.setting_dao.find_by(device_id=device_id)]

    def get_events(self, device_id):
        self._get_row(device_id)
        return [DeviceEventDTO.from_row(r) for r in self.event_dao.find_by_device(device_id)]


device_service = DeviceService()
