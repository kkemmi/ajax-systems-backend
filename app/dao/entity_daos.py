"""DAO для всіх таблиць: CRUD успадковується, тут лише специфічні SQL-запити (JOIN тощо)."""
from app import database as db
from app.dao.base_dao import BaseDao


class UserDao(BaseDao):
    TABLE, PK = "users", "user_id"
    COLUMNS = ("email", "phone", "first_name", "last_name", "password_hash", "created_at")

    # M:M (users <-> objects): користувачі, які мають доступ до об'єкта
    _USER_ACCESS = ("u.user_id, u.email, u.phone, u.first_name, u.last_name, "
                    "uoa.access_id, uoa.granted_at")

    def find_for_object(self, object_id):
        return db.query_all(
            f"SELECT {self._USER_ACCESS} FROM users u "
            "JOIN user_object_access uoa ON uoa.user_id = u.user_id "
            "WHERE uoa.object_id = %s ORDER BY u.user_id", (object_id,))

    def find_all_object_links(self):
        """Усі пари (об'єкт -> користувач) одним запитом."""
        return db.query_all(
            f"SELECT uoa.object_id AS link_object_id, {self._USER_ACCESS} FROM users u "
            "JOIN user_object_access uoa ON uoa.user_id = u.user_id "
            "ORDER BY uoa.object_id, u.user_id")


class ObjectDao(BaseDao):
    TABLE, PK = "objects", "object_id"
    COLUMNS = ("owner_id", "name", "address", "created_at")

    _OBJ_ACCESS = "o.object_id, o.owner_id, o.name, o.address, uoa.access_id, uoa.granted_at"

    # M:M (users <-> objects): об'єкти, до яких має доступ користувач
    def find_for_user(self, user_id):
        return db.query_all(
            f"SELECT {self._OBJ_ACCESS} FROM objects o "
            "JOIN user_object_access uoa ON uoa.object_id = o.object_id "
            "WHERE uoa.user_id = %s ORDER BY o.object_id", (user_id,))

    def find_all_user_links(self):
        return db.query_all(
            f"SELECT uoa.user_id AS link_user_id, {self._OBJ_ACCESS} FROM objects o "
            "JOIN user_object_access uoa ON uoa.object_id = o.object_id "
            "ORDER BY uoa.user_id, o.object_id")


class ZoneDao(BaseDao):
    TABLE, PK = "zones", "zone_id"
    COLUMNS = ("object_id", "name", "description")


class RoomDao(BaseDao):
    TABLE, PK = "rooms", "room_id"
    COLUMNS = ("object_id", "zone_id", "room_type", "name", "floor_number", "area_m2")


class UserObjectAccessDao(BaseDao):
    TABLE, PK = "user_object_access", "access_id"
    COLUMNS = ("user_id", "object_id", "granted_at")


class ZoneAccessDao(BaseDao):
    TABLE, PK = "zone_access", "zone_access_id"
    COLUMNS = ("access_id", "zone_id", "access_level")

    # M:M (zones <-> users) через zone_access + user_object_access
    def find_users_of_zone(self, zone_id):
        return db.query_all(
            "SELECT u.user_id, u.email, u.first_name, u.last_name, "
            "za.zone_access_id, za.access_level "
            "FROM zone_access za "
            "JOIN user_object_access uoa ON uoa.access_id = za.access_id "
            "JOIN users u ON u.user_id = uoa.user_id "
            "WHERE za.zone_id = %s ORDER BY u.user_id", (zone_id,))

    def find_zones_of_user(self, user_id):
        return db.query_all(
            "SELECT z.zone_id, z.object_id, z.name, z.description, "
            "za.zone_access_id, za.access_level "
            "FROM zone_access za "
            "JOIN user_object_access uoa ON uoa.access_id = za.access_id "
            "JOIN zones z ON z.zone_id = za.zone_id "
            "WHERE uoa.user_id = %s ORDER BY z.zone_id", (user_id,))


class DeviceDao(BaseDao):
    TABLE, PK = "devices", "device_id"
    COLUMNS = ("room_id", "device_type", "serial_number", "name", "status",
               "battery_level", "installed_at")

    def find_by_object(self, object_id):
        return db.query_all(
            "SELECT d.* FROM devices d JOIN rooms r ON r.room_id = d.room_id "
            "WHERE r.object_id = %s ORDER BY d.device_id", (object_id,))

    def find_object_id(self, device_id):
        """Об'єкт, у якому встановлений датчик (devices -> rooms -> objects)."""
        row = db.query_one(
            "SELECT r.object_id FROM devices d JOIN rooms r ON r.room_id = d.room_id "
            "WHERE d.device_id = %s", (device_id,))
        return row["object_id"] if row else None


class DeviceSettingDao(BaseDao):
    TABLE, PK = "device_settings", "setting_id"
    COLUMNS = ("device_id", "setting_name", "setting_value")


class DeviceEventDao(BaseDao):
    TABLE, PK = "device_events", "event_id"
    COLUMNS = ("device_id", "event_type", "occurred_at", "details")

    def find_by_device(self, device_id):
        """Історія подій датчика (використовує індекс idx_events_device_time)."""
        return db.query_all(
            "SELECT * FROM device_events WHERE device_id = %s "
            "ORDER BY occurred_at DESC, event_id DESC", (device_id,))


class NotificationSettingDao(BaseDao):
    TABLE, PK = "notification_settings", "setting_id"
    COLUMNS = ("user_id", "object_id", "event_type", "channel", "is_enabled")

    def find_enabled(self, object_id, event_type):
        return db.query_all(
            "SELECT * FROM notification_settings "
            "WHERE object_id = %s AND event_type = %s AND is_enabled = 1 "
            "ORDER BY setting_id", (object_id, event_type))


class SystemNotificationDao(BaseDao):
    TABLE, PK = "system_notifications", "notification_id"
    COLUMNS = ("user_id", "object_id", "event_id", "channel", "title", "message",
               "sent_at", "is_read")

    def find_by_user(self, user_id, unread_only=False):
        """Сповіщення користувача (використовує індекс idx_sysnotif_user_read)."""
        sql = "SELECT * FROM system_notifications WHERE user_id = %s"
        if unread_only:
            sql += " AND is_read = 0"
        return db.query_all(sql + " ORDER BY sent_at DESC, notification_id DESC", (user_id,))
