"""Базовий сервіс: типовий CRUD + хуки для бізнес-логіки.

Сервіс бере дані з DAO, перевіряє бізнес-правила й повертає DTO.
Дочірні сервіси перевизначають хуки before_create / after_create /
before_update / after_update / before_delete.
"""
from datetime import datetime

from app.exceptions import ConflictError, NotFoundError, ValidationError


class BaseService:
    NAME = "Запис"          # назва сутності для повідомлень
    FILTERS = ()            # за якими полями можна фільтрувати GET-список

    def __init__(self, dao, dto_cls):
        self.dao = dao
        self.dto_cls = dto_cls

    # ---------- CRUD ----------
    def get_all(self, filters=None):
        rows = self.dao.find_all(filters)
        return [self.dto_cls.from_row(r) for r in rows]

    def get_by_id(self, item_id):
        return self.dto_cls.from_row(self._get_row(item_id))

    def create(self, payload):
        clean = self.dto_cls.parse_request(payload)           # 1) валідація формату
        data = self.before_create(clean)                      # 2) бізнес-правила
        new_id = self.dao.insert(data)                        # 3) запис у БД
        row = self._get_row(new_id)
        self.after_create(row)                                # 4) побічні дії
        return self.dto_cls.from_row(row)

    def update(self, item_id, payload):
        existing = self._get_row(item_id)
        clean = self.dto_cls.parse_request(payload, partial=True)
        if not clean:
            raise ValidationError("Не передано жодного поля для оновлення")
        data = self.before_update(existing, clean)
        if data:
            self.dao.update(item_id, data)
        row = self._get_row(item_id)
        self.after_update(existing, row)
        return self.dto_cls.from_row(row)

    def delete(self, item_id):
        existing = self._get_row(item_id)
        self.before_delete(existing)
        self.dao.delete(item_id)

    # ---------- хуки (за замовчуванням нічого не роблять) ----------
    def before_create(self, clean):
        return clean

    def after_create(self, row):
        pass

    def before_update(self, existing, clean):
        return clean

    def after_update(self, old_row, new_row):
        pass

    def before_delete(self, existing):
        pass

    # ---------- допоміжні методи ----------
    def _get_row(self, item_id):
        row = self.dao.find_by_id(item_id)
        if row is None:
            raise NotFoundError(f"{self.NAME} з id={item_id} не знайдено")
        return row

    @staticmethod
    def _require(dao, item_id, label):
        """Перевіряє, що пов'язаний запис існує (для зовнішніх ключів)."""
        row = dao.find_by_id(item_id)
        if row is None:
            raise ValidationError(f"{label} з id={item_id} не існує")
        return row

    @staticmethod
    def _forbid_change(existing, clean, *names):
        for n in names:
            if n in clean and clean[n] != existing[n]:
                raise ValidationError(f"Поле '{n}' змінювати не можна")

    @staticmethod
    def _unique(found_row, pk, existing, message):
        """Кидає 409, якщо знайдено інший запис із такими самими значеннями."""
        if found_row is not None and (existing is None or found_row[pk] != existing[pk]):
            raise ConflictError(message)

    @staticmethod
    def now():
        return datetime.now().replace(microsecond=0)
