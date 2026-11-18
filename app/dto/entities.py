"""DTO для всіх 11 таблиць + допоміжні DTO для виводу зв'язків."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from app.dto.base_dto import BaseDTO, Field

EVENT_TYPES = ("motion", "door_open", "fire_alarm", "leak", "low_battery",
               "tamper", "glass_break", "connection_lost")
CHANNELS = ("push", "sms", "email", "call")
ACCESS_LEVELS = ("guest", "user", "admin", "owner", "installer")


@dataclass
class UserDTO(BaseDTO):
    user_id: int
    email: str
    phone: str
    first_name: str
    last_name: str
    created_at: Optional[datetime] = None
    # password_hash навмисно відсутній: хеш пароля клієнту не повертається
    INPUT = {
        "email": Field("str", required=True, max_len=100),
        "phone": Field("str", required=True, max_len=20),
        "first_name": Field("str", required=True, max_len=50),
        "last_name": Field("str", required=True, max_len=50),
        "password": Field("str", required=True, min_len=6, max_len=72),
    }


@dataclass
class ObjectDTO(BaseDTO):
    object_id: int
    owner_id: int
    name: str
    address: str
    created_at: Optional[datetime] = None
    INPUT = {
        "owner_id": Field("int", required=True, min_value=1),
        "name": Field("str", required=True, max_len=100),
        "address": Field("str", required=True, max_len=200),
    }


@dataclass
class ZoneDTO(BaseDTO):
    zone_id: int
    object_id: int
    name: str
    description: Optional[str] = None
    INPUT = {
        "object_id": Field("int", required=True, min_value=1),
        "name": Field("str", required=True, max_len=100),
        "description": Field("str", nullable=True, max_len=255),
    }


@dataclass
class RoomDTO(BaseDTO):
    room_id: int
    object_id: int
    zone_id: Optional[int]
    room_type: str
    name: str
    floor_number: int
    area_m2: Optional[float] = None
    INPUT = {
        "object_id": Field("int", required=True, min_value=1),
        "zone_id": Field("int", nullable=True, min_value=1),
        "room_type": Field("enum", choices=("room", "corridor", "technical")),
        "name": Field("str", required=True, max_len=100),
        "floor_number": Field("int", min_value=-5, max_value=200),
        "area_m2": Field("float", nullable=True, min_value=0, max_value=9999.99),
    }


@dataclass
class UserObjectAccessDTO(BaseDTO):
    access_id: int
    user_id: int
    object_id: int
    granted_at: Optional[datetime] = None
    INPUT = {
        "user_id": Field("int", required=True, min_value=1),
        "object_id": Field("int", required=True, min_value=1),
        "granted_at": Field("datetime"),
    }


@dataclass
class ZoneAccessDTO(BaseDTO):
    zone_access_id: int
    access_id: int
    zone_id: int
    access_level: str
    INPUT = {
        "access_id": Field("int", required=True, min_value=1),
        "zone_id": Field("int", required=True, min_value=1),
        "access_level": Field("enum", choices=ACCESS_LEVELS),
    }


@dataclass
class DeviceDTO(BaseDTO):
    device_id: int
    room_id: int
    device_type: str
    serial_number: str
    name: str
    status: str
    battery_level: Optional[int] = None
    installed_at: Optional[datetime] = None
    INPUT = {
        "room_id": Field("int", required=True, min_value=1),
        "device_type": Field("enum", required=True, choices=("motion", "door", "fire", "leak", "glass")),
        "serial_number": Field("str", required=True, max_len=30),
        "name": Field("str", required=True, max_len=100),
        "status": Field("enum", choices=("online", "offline", "tamper")),
        "battery_level": Field("int", nullable=True, min_value=0, max_value=100),
        "installed_at": Field("datetime"),
    }


@dataclass
class DeviceSettingDTO(BaseDTO):
    setting_id: int
    device_id: int
    setting_name: str
    setting_value: str
    INPUT = {
        "device_id": Field("int", required=True, min_value=1),
        "setting_name": Field("str", required=True, max_len=60),
        "setting_value": Field("str", required=True, max_len=50),
    }


@dataclass
class DeviceEventDTO(BaseDTO):
    event_id: int
    device_id: int
    event_type: str
    occurred_at: Optional[datetime] = None
    details: Optional[str] = None
    INPUT = {
        "device_id": Field("int", required=True, min_value=1),
        "event_type": Field("enum", required=True, choices=EVENT_TYPES),
        "occurred_at": Field("datetime"),
        "details": Field("str", nullable=True, max_len=255),
    }


@dataclass
class NotificationSettingDTO(BaseDTO):
    setting_id: int
    user_id: int
    object_id: int
    event_type: str
    channel: str
    is_enabled: bool
    INPUT = {
        "user_id": Field("int", required=True, min_value=1),
        "object_id": Field("int", required=True, min_value=1),
        "event_type": Field("enum", required=True, choices=EVENT_TYPES),
        "channel": Field("enum", required=True, choices=CHANNELS),
        "is_enabled": Field("bool"),
    }


@dataclass
class SystemNotificationDTO(BaseDTO):
    notification_id: int
    user_id: int
    object_id: int
    event_id: Optional[int]
    channel: str
    title: str
    message: str
    sent_at: Optional[datetime] = None
    is_read: bool = False
    INPUT = {
        "user_id": Field("int", required=True, min_value=1),
        "object_id": Field("int", required=True, min_value=1),
        "event_id": Field("int", nullable=True, min_value=1),
        "channel": Field("enum", required=True, choices=CHANNELS),
        "title": Field("str", required=True, max_len=100),
        "message": Field("str", required=True, max_len=255),
        "sent_at": Field("datetime"),
        "is_read": Field("bool"),
    }


# ---- DTO для виводу зв'язків (результат JOIN-запитів) ----

@dataclass
class ObjectAccessDTO(BaseDTO):
    """Об'єкт + інформація про доступ користувача (M:M users <-> objects)."""
    object_id: int
    owner_id: int
    name: str
    address: str
    access_id: int
    granted_at: Optional[datetime] = None


@dataclass
class UserAccessDTO(BaseDTO):
    """Користувач (без пароля) + інформація про доступ до об'єкта."""
    user_id: int
    email: str
    phone: str
    first_name: str
    last_name: str
    access_id: int
    granted_at: Optional[datetime] = None


@dataclass
class ZoneUserDTO(BaseDTO):
    """Користувач із рівнем доступу до зони (M:M zones <-> users)."""
    user_id: int
    email: str
    first_name: str
    last_name: str
    zone_access_id: int
    access_level: str


@dataclass
class UserZoneDTO(BaseDTO):
    """Зона з рівнем доступу користувача."""
    zone_id: int
    object_id: int
    name: str
    description: Optional[str]
    zone_access_id: int
    access_level: str
