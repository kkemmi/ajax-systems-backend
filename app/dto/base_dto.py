"""Базовий DTO: серіалізація відповіді та валідація вхідного JSON."""
import re
from dataclasses import dataclass, fields
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from app.exceptions import ValidationError


@dataclass(frozen=True)
class Field:
    """Опис одного вхідного поля (правила валідації)."""
    kind: str                          # int | str | float | bool | datetime | enum
    required: bool = False
    nullable: bool = False
    min_len: Optional[int] = None
    max_len: Optional[int] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    choices: Optional[tuple] = None


def _serialize(value, declared_type):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if declared_type is bool:
        return bool(value)
    return value


def _convert(name, value, spec):
    k = spec.kind
    if k in ("int", "float"):
        if isinstance(value, bool):
            raise ValueError(f"Поле '{name}' має бути числом")
        if isinstance(value, str) and re.fullmatch(r"-?\d+(\.\d+)?", value.strip()):
            value = float(value) if k == "float" else (int(value) if value.strip().lstrip("-").isdigit() else None)
        if k == "int" and isinstance(value, float) and value.is_integer():
            value = int(value)
        if k == "int" and not isinstance(value, int):
            raise ValueError(f"Поле '{name}' має бути цілим числом")
        if k == "float" and not isinstance(value, (int, float)):
            raise ValueError(f"Поле '{name}' має бути числом")
        if spec.min_value is not None and value < spec.min_value:
            raise ValueError(f"Поле '{name}' має бути не менше {spec.min_value:g}")
        if spec.max_value is not None and value > spec.max_value:
            raise ValueError(f"Поле '{name}' має бути не більше {spec.max_value:g}")
        return float(value) if k == "float" else int(value)
    if k in ("str", "enum"):
        if not isinstance(value, str):
            raise ValueError(f"Поле '{name}' має бути рядком")
        value = value.strip()
        if k == "enum":
            if value not in spec.choices:
                raise ValueError(f"Поле '{name}': допустимі значення {', '.join(spec.choices)}")
            return value
        if not value:
            raise ValueError(f"Поле '{name}' не може бути порожнім")
        if spec.min_len and len(value) < spec.min_len:
            raise ValueError(f"Поле '{name}' має містити щонайменше {spec.min_len} символів")
        if spec.max_len and len(value) > spec.max_len:
            raise ValueError(f"Поле '{name}' має містити не більше {spec.max_len} символів")
        return value
    if k == "bool":
        if isinstance(value, bool):
            return value
        if value in (0, 1):
            return bool(value)
        if isinstance(value, str) and value.lower() in ("true", "false"):
            return value.lower() == "true"
        raise ValueError(f"Поле '{name}' має бути true або false")
    if k == "datetime":
        if isinstance(value, datetime):
            return value
        try:
            return datetime.fromisoformat(str(value).strip())
        except ValueError:
            raise ValueError(f"Поле '{name}': очікується формат YYYY-MM-DD HH:MM:SS")
    raise ValueError(f"Невідомий тип поля '{name}'")


class BaseDTO:
    """Усі DTO є dataclass. INPUT описує, що клієнт може надсилати."""
    INPUT: dict = {}

    @classmethod
    def from_row(cls, row):
        """Рядок з БД (словник) -> DTO. Зайві колонки ігноруються (напр. password_hash)."""
        return cls(**{f.name: row.get(f.name) for f in fields(cls)})

    def to_dict(self):
        return {f.name: _serialize(getattr(self, f.name), f.type) for f in fields(self)}

    @classmethod
    def parse_request(cls, payload, partial=False):
        """Перевіряє JSON від клієнта. partial=True для оновлення (поля необов'язкові)."""
        if not isinstance(payload, dict):
            raise ValidationError("Тіло запиту має бути JSON-об'єктом")
        unknown = set(payload) - set(cls.INPUT)
        if unknown:
            raise ValidationError(f"Невідомі поля: {', '.join(sorted(unknown))}")
        clean, errors = {}, []
        for name, spec in cls.INPUT.items():
            if name not in payload:
                if spec.required and not partial:
                    errors.append(f"Поле '{name}' є обов'язковим")
                continue
            value = payload[name]
            if value is None:
                if spec.nullable:
                    clean[name] = None
                else:
                    errors.append(f"Поле '{name}' не може бути null")
                continue
            try:
                clean[name] = _convert(name, value, spec)
            except ValueError as e:
                errors.append(str(e))
        if errors:
            raise ValidationError("Помилки валідації", errors)
        return clean


class CompositeDTO:
    """Батьківський DTO + списки дочірніх DTO (вивід M:1 та M:M)."""

    def __init__(self, parent, **children):
        self.parent = parent
        self.children = children

    def to_dict(self):
        data = self.parent.to_dict()
        for key, items in self.children.items():
            data[key] = [item.to_dict() for item in items]
        return data
