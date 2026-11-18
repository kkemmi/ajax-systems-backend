from app.dao.entity_daos import DeviceDao, DeviceSettingDao
from app.dto.entities import DeviceSettingDTO
from app.service.base_service import BaseService


class DeviceSettingService(BaseService):
    NAME = "Налаштування датчика"
    FILTERS = ("device_id",)

    def __init__(self):
        super().__init__(DeviceSettingDao(), DeviceSettingDTO)
        self.device_dao = DeviceDao()

    def _check_name(self, device_id, name, existing=None):
        self._unique(self.dao.find_one_by(device_id=device_id, setting_name=name), "setting_id",
                     existing, "У цього датчика вже є налаштування з такою назвою")

    def before_create(self, clean):
        self._require(self.device_dao, clean["device_id"], "Датчик")
        self._check_name(clean["device_id"], clean["setting_name"])
        return clean

    def before_update(self, existing, clean):
        self._forbid_change(existing, clean, "device_id")
        self._check_name(existing["device_id"], clean.get("setting_name", existing["setting_name"]), existing)
        return clean


device_setting_service = DeviceSettingService()
