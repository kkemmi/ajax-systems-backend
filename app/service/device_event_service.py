from app.dao.entity_daos import DeviceDao, DeviceEventDao
from app.dto.entities import DeviceEventDTO
from app.service.base_service import BaseService
from app.service.event_notifier import EventNotifier


class DeviceEventService(BaseService):
    NAME = "Подію"
    FILTERS = ("device_id", "event_type")

    def __init__(self):
        super().__init__(DeviceEventDao(), DeviceEventDTO)
        self.device_dao = DeviceDao()
        self.notifier = EventNotifier()

    def before_create(self, clean):
        self._require(self.device_dao, clean["device_id"], "Датчик")
        clean.setdefault("occurred_at", self.now())
        return clean

    def after_create(self, row):
        # Бізнес-правило: нова подія -> сповіщення користувачам за їхніми налаштуваннями
        self.notifier.dispatch(row)

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "device_id")
        return clean


device_event_service = DeviceEventService()
