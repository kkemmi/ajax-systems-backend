import re

from werkzeug.security import generate_password_hash

from app.dao.entity_daos import ObjectDao, UserDao, ZoneAccessDao
from app.dto.base_dto import CompositeDTO
from app.dto.entities import ObjectAccessDTO, UserDTO, UserZoneDTO
from app.exceptions import ConflictError, ValidationError
from app.service.base_service import BaseService

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserService(BaseService):
    NAME = "Користувача"
    FILTERS = ("last_name", "email")

    def __init__(self):
        super().__init__(UserDao(), UserDTO)
        self.object_dao = ObjectDao()
        self.zone_access_dao = ZoneAccessDao()

    # ---- бізнес-правила ----
    def _check_unique_fields(self, clean, existing=None):
        if "email" in clean:
            if not EMAIL_RE.match(clean["email"]):
                raise ValidationError("Некоректний email")
            self._unique(self.dao.find_one_by(email=clean["email"]), "user_id", existing,
                         "Користувач з таким email уже існує")
        if "phone" in clean:
            self._unique(self.dao.find_one_by(phone=clean["phone"]), "user_id", existing,
                         "Користувач з таким телефоном уже існує")

    @staticmethod
    def _to_db(clean):
        data = {k: v for k, v in clean.items() if k != "password"}
        if "password" in clean:   # пароль зберігається лише у вигляді хеша
            data["password_hash"] = generate_password_hash(clean["password"], method="pbkdf2:sha256")
        return data

    def before_create(self, clean):
        self._check_unique_fields(clean)
        return self._to_db(clean)

    def before_update(self, existing, clean):
        self._check_unique_fields(clean, existing)
        return self._to_db(clean)

    def before_delete(self, existing):
        owned = self.object_dao.find_by(owner_id=existing["user_id"])
        if owned:
            raise ConflictError(f"Неможливо видалити: користувач є власником {len(owned)} об'єкт(ів)")

    # ---- вивід зв'язків M:M (users <-> objects, users <-> zones) ----
    def get_objects(self, user_id):
        self._get_row(user_id)
        return [ObjectAccessDTO.from_row(r) for r in self.object_dao.find_for_user(user_id)]

    def get_all_with_objects(self):
        """Для кожного користувача: усі об'єкти, до яких він має доступ."""
        grouped = {}
        for r in self.object_dao.find_all_user_links():
            grouped.setdefault(r["link_user_id"], []).append(ObjectAccessDTO.from_row(r))
        return [CompositeDTO(UserDTO.from_row(u), objects=grouped.get(u["user_id"], []))
                for u in self.dao.find_all()]

    def get_zones(self, user_id):
        self._get_row(user_id)
        return [UserZoneDTO.from_row(r) for r in self.zone_access_dao.find_zones_of_user(user_id)]


user_service = UserService()
