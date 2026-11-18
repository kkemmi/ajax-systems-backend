"""Автотест API (необов'язковий). Запуск: python -m unittest discover -s tests -v

Працює БЕЗ MySQL: функції app.database підміняються на SQLite у пам'яті.
Перевіряє CRUD, бізнес-правила та вивід зв'язків M:1 і M:M через Flask test client.
"""
import sqlite3
import unittest
from datetime import datetime

from app import create_app
from app import database

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE users (user_id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL UNIQUE, phone TEXT NOT NULL UNIQUE,
  first_name TEXT NOT NULL, last_name TEXT NOT NULL, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE objects (object_id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER NOT NULL REFERENCES users(user_id),
  name TEXT NOT NULL, address TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(owner_id, name));
CREATE TABLE zones (zone_id INTEGER PRIMARY KEY AUTOINCREMENT, object_id INTEGER NOT NULL REFERENCES objects(object_id) ON DELETE CASCADE,
  name TEXT NOT NULL, description TEXT, UNIQUE(object_id, name));
CREATE TABLE rooms (room_id INTEGER PRIMARY KEY AUTOINCREMENT, object_id INTEGER NOT NULL REFERENCES objects(object_id) ON DELETE CASCADE,
  zone_id INTEGER REFERENCES zones(zone_id) ON DELETE SET NULL, room_type TEXT NOT NULL DEFAULT 'room', name TEXT NOT NULL,
  floor_number INTEGER NOT NULL DEFAULT 1, area_m2 REAL, UNIQUE(object_id, name));
CREATE TABLE user_object_access (access_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
  object_id INTEGER NOT NULL REFERENCES objects(object_id) ON DELETE CASCADE, granted_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(user_id, object_id));
CREATE TABLE zone_access (zone_access_id INTEGER PRIMARY KEY AUTOINCREMENT, access_id INTEGER NOT NULL REFERENCES user_object_access(access_id) ON DELETE CASCADE,
  zone_id INTEGER NOT NULL REFERENCES zones(zone_id) ON DELETE CASCADE, access_level TEXT NOT NULL DEFAULT 'guest', UNIQUE(access_id, zone_id));
CREATE TABLE devices (device_id INTEGER PRIMARY KEY AUTOINCREMENT, room_id INTEGER NOT NULL REFERENCES rooms(room_id), device_type TEXT NOT NULL,
  serial_number TEXT NOT NULL UNIQUE, name TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'online', battery_level INTEGER, installed_at TEXT);
CREATE TABLE device_settings (setting_id INTEGER PRIMARY KEY AUTOINCREMENT, device_id INTEGER NOT NULL REFERENCES devices(device_id) ON DELETE CASCADE,
  setting_name TEXT NOT NULL, setting_value TEXT NOT NULL, UNIQUE(device_id, setting_name));
CREATE TABLE device_events (event_id INTEGER PRIMARY KEY AUTOINCREMENT, device_id INTEGER NOT NULL REFERENCES devices(device_id) ON DELETE CASCADE,
  event_type TEXT NOT NULL, occurred_at TEXT NOT NULL, details TEXT);
CREATE TABLE notification_settings (setting_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
  object_id INTEGER NOT NULL REFERENCES objects(object_id) ON DELETE CASCADE, event_type TEXT NOT NULL, channel TEXT NOT NULL,
  is_enabled INTEGER NOT NULL DEFAULT 1, UNIQUE(user_id, object_id, event_type, channel));
CREATE TABLE system_notifications (notification_id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
  object_id INTEGER NOT NULL REFERENCES objects(object_id) ON DELETE CASCADE, event_id INTEGER REFERENCES device_events(event_id) ON DELETE SET NULL,
  channel TEXT NOT NULL, title TEXT NOT NULL, message TEXT NOT NULL, sent_at TEXT NOT NULL, is_read INTEGER NOT NULL DEFAULT 0);
"""


def _prep(sql, params):
    fixed = [p.strftime("%Y-%m-%d %H:%M:%S") if isinstance(p, datetime) else p for p in params]
    return sql.replace("%s", "?"), fixed


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)

        def query_all(sql, params=()):
            s, p = _prep(sql, params)
            return [dict(r) for r in self.conn.execute(s, p).fetchall()]

        def query_one(sql, params=()):
            rows = query_all(sql, params)
            return rows[0] if rows else None

        def execute(sql, params=()):
            s, p = _prep(sql, params)
            cur = self.conn.execute(s, p)
            self.conn.commit()
            return cur.lastrowid, cur.rowcount

        self._orig = (database.query_all, database.query_one, database.execute)
        database.query_all, database.query_one, database.execute = query_all, query_one, execute
        self.client = create_app({"server": {}, "datasource": {"database": "test"}}).test_client()

    def tearDown(self):
        database.query_all, database.query_one, database.execute = self._orig
        self.conn.close()

    # ---- допоміжні ----
    def post(self, url, body, status=201):
        r = self.client.post(url, json=body)
        self.assertEqual(r.status_code, status, r.get_data(as_text=True))
        return r.get_json()

    def get(self, url, status=200):
        r = self.client.get(url)
        self.assertEqual(r.status_code, status, r.get_data(as_text=True))
        return r.get_json()

    def make_user(self, n):
        return self.post("/api/users", {"email": f"u{n}@example.com", "phone": f"+38050000000{n}",
                                        "first_name": "Ім'я", "last_name": f"Прізвище{n}", "password": "secret123"})

    def make_world(self):
        """user1 -> object1 -> zone1 -> room1 -> device1; user2 має доступ до object1."""
        self.u1, self.u2 = self.make_user(1), self.make_user(2)
        self.obj = self.post("/api/objects", {"owner_id": self.u1["user_id"], "name": "Квартира", "address": "Львів"})
        self.zone = self.post("/api/zones", {"object_id": self.obj["object_id"], "name": "Денна зона"})
        self.room = self.post("/api/rooms", {"object_id": self.obj["object_id"], "zone_id": self.zone["zone_id"],
                                             "room_type": "room", "name": "Вітальня", "floor_number": 1, "area_m2": 24.5})
        self.dev = self.post("/api/devices", {"room_id": self.room["room_id"], "device_type": "motion",
                                              "serial_number": "AJX-1", "name": "Рух", "battery_level": 95})

    # ---- тести ----
    def test_user_crud_and_validation(self):
        u = self.make_user(1)
        self.assertNotIn("password", u)
        self.assertNotIn("password_hash", u)
        self.assertEqual(self.post("/api/users", {"email": "u1@example.com", "phone": "+380999", "first_name": "A",
                                                  "last_name": "B", "password": "secret123"}, 409)["status"], 409)
        self.assertEqual(self.post("/api/users", {"email": "bad", "phone": "1", "first_name": "A", "last_name": "B",
                                                  "password": "secret123"}, 400)["status"], 400)
        self.assertEqual(self.post("/api/users", {"email": "x@x.com"}, 400)["status"], 400)
        r = self.client.put(f"/api/users/{u['user_id']}", json={"first_name": "Олексій"})
        self.assertEqual(r.get_json()["first_name"], "Олексій")
        self.assertEqual(len(self.get("/api/users")), 1)
        self.assertEqual(len(self.get("/api/users?last_name=Прізвище1")), 1)
        self.assertEqual(len(self.get("/api/users?last_name=Ніхто")), 0)
        self.get("/api/users/999", 404)
        self.assertEqual(self.client.delete(f"/api/users/{u['user_id']}").status_code, 204)
        self.get(f"/api/users/{u['user_id']}", 404)

    def test_owner_gets_access_and_delete_rules(self):
        self.make_world()
        objs = self.get(f"/api/users/{self.u1['user_id']}/objects")
        self.assertEqual([o["object_id"] for o in objs], [self.obj["object_id"]])
        self.assertEqual(self.client.delete(f"/api/users/{self.u1['user_id']}").status_code, 409)     # власник об'єкта
        self.assertEqual(self.client.delete(f"/api/rooms/{self.room['room_id']}").status_code, 409)   # є датчики
        self.assertEqual(self.client.delete(f"/api/objects/{self.obj['object_id']}").status_code, 409)
        acc = self.get(f"/api/user-object-access?user_id={self.u1['user_id']}")[0]
        self.assertEqual(self.client.delete(f"/api/user-object-access/{acc['access_id']}").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/devices/{self.dev['device_id']}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/objects/{self.obj['object_id']}").status_code, 204)
        self.assertEqual(self.get("/api/zones"), [])     # зони видалились каскадно

    def test_room_zone_rule_and_device_validation(self):
        self.make_world()
        obj2 = self.post("/api/objects", {"owner_id": self.u2["user_id"], "name": "Офіс", "address": "Київ"})
        self.post("/api/rooms", {"object_id": obj2["object_id"], "zone_id": self.zone["zone_id"], "name": "Кімната"}, 400)
        self.post("/api/devices", {"room_id": self.room["room_id"], "device_type": "motion", "serial_number": "X",
                                   "name": "N", "battery_level": 150}, 400)
        self.post("/api/devices", {"room_id": self.room["room_id"], "device_type": "radar", "serial_number": "X",
                                   "name": "N"}, 400)
        self.post("/api/devices", {"room_id": self.room["room_id"], "device_type": "door", "serial_number": "AJX-1",
                                   "name": "N"}, 409)
        self.post("/api/devices", {"room_id": 999, "device_type": "door", "serial_number": "Y", "name": "N"}, 400)

    def test_event_creates_notifications_and_mark_read(self):
        self.make_world()
        uid, oid = self.u1["user_id"], self.obj["object_id"]
        # u2 не має доступу до об'єкта -> налаштування сповіщень заборонене
        self.post("/api/notification-settings", {"user_id": self.u2["user_id"], "object_id": oid,
                                                 "event_type": "fire_alarm", "channel": "push"}, 400)
        self.post("/api/user-object-access", {"user_id": self.u2["user_id"], "object_id": oid})
        self.post("/api/user-object-access", {"user_id": self.u2["user_id"], "object_id": oid}, 409)
        for user, channel in ((uid, "push"), (uid, "call"), (self.u2["user_id"], "sms")):
            self.post("/api/notification-settings", {"user_id": user, "object_id": oid,
                                                     "event_type": "fire_alarm", "channel": channel})
        self.post("/api/notification-settings", {"user_id": uid, "object_id": oid, "event_type": "fire_alarm",
                                                 "channel": "push"}, 409)
        # вимкнене налаштування сповіщення не створює
        self.post("/api/notification-settings", {"user_id": uid, "object_id": oid, "event_type": "fire_alarm",
                                                 "channel": "email", "is_enabled": False})
        ev = self.post("/api/device-events", {"device_id": self.dev["device_id"], "event_type": "fire_alarm",
                                              "details": "Дим"})
        self.assertEqual(len(self.get(f"/api/users/{uid}/notifications")), 2)
        self.assertEqual(len(self.get(f"/api/users/{self.u2['user_id']}/notifications")), 1)
        n = self.get(f"/api/users/{uid}/notifications")[0]
        self.assertEqual(n["event_id"], ev["event_id"])
        self.assertFalse(n["is_read"])
        r = self.client.post(f"/api/system-notifications/{n['notification_id']}/read")
        self.assertTrue(r.get_json()["is_read"])
        self.assertEqual(len(self.get(f"/api/users/{uid}/notifications?unread=true")), 1)
        self.get("/api/users/999/notifications", 404)

    def test_low_battery_event(self):
        self.make_world()
        self.post("/api/notification-settings", {"user_id": self.u1["user_id"], "object_id": self.obj["object_id"],
                                                 "event_type": "low_battery", "channel": "push"})
        r = self.client.put(f"/api/devices/{self.dev['device_id']}", json={"battery_level": 10})
        self.assertEqual(r.status_code, 200)
        events = self.get(f"/api/devices/{self.dev['device_id']}/events")
        self.assertEqual([e["event_type"] for e in events], ["low_battery"])
        self.assertEqual(len(self.get(f"/api/users/{self.u1['user_id']}/notifications")), 1)
        self.client.put(f"/api/devices/{self.dev['device_id']}", json={"battery_level": 5})   # повторно не створює
        self.assertEqual(len(self.get(f"/api/devices/{self.dev['device_id']}/events")), 1)

    def test_many_to_one_views(self):
        self.make_world()
        oid, zid, rid, did = (self.obj["object_id"], self.zone["zone_id"], self.room["room_id"], self.dev["device_id"])
        self.post("/api/device-settings", {"device_id": did, "setting_name": "sensitivity", "setting_value": "high"})
        self.post("/api/device-settings", {"device_id": did, "setting_name": "sensitivity", "setting_value": "low"}, 409)
        owt = self.get("/api/objects/with-zones")
        self.assertEqual(owt[0]["zones"][0]["name"], "Денна зона")
        zwr = self.get("/api/zones/with-rooms")
        self.assertEqual(zwr[0]["rooms"][0]["name"], "Вітальня")
        det = self.get(f"/api/objects/{oid}/details")
        self.assertEqual((len(det["zones"]), len(det["rooms"])), (1, 1))
        self.assertEqual(len(self.get(f"/api/objects/{oid}/zones")), 1)
        self.assertEqual(len(self.get(f"/api/objects/{oid}/rooms")), 1)
        self.assertEqual(len(self.get(f"/api/zones/{zid}/rooms")), 1)
        self.assertEqual(self.get(f"/api/rooms/{rid}/devices")[0]["serial_number"], "AJX-1")
        self.assertEqual(self.get(f"/api/devices/{did}/settings")[0]["setting_value"], "high")
        self.assertEqual(len(self.get("/api/devices?status=online")), 1)
        self.assertEqual(len(self.get("/api/devices?status=offline")), 0)
        self.get("/api/objects/999/details", 404)

    def test_many_to_many_views(self):
        self.make_world()
        oid, zid = self.obj["object_id"], self.zone["zone_id"]
        acc2 = self.post("/api/user-object-access", {"user_id": self.u2["user_id"], "object_id": oid})
        acc1 = self.get(f"/api/user-object-access?user_id={self.u1['user_id']}")[0]
        self.post("/api/zone-access", {"access_id": acc1["access_id"], "zone_id": zid, "access_level": "owner"})
        self.post("/api/zone-access", {"access_id": acc2["access_id"], "zone_id": zid})
        self.post("/api/zone-access", {"access_id": acc2["access_id"], "zone_id": zid}, 409)
        other = self.post("/api/objects", {"owner_id": self.u2["user_id"], "name": "Офіс", "address": "Київ"})
        other_zone = self.post("/api/zones", {"object_id": other["object_id"], "name": "Зона офісу"})
        self.post("/api/zone-access", {"access_id": acc2["access_id"], "zone_id": other_zone["zone_id"]}, 400)
        uwo = self.get("/api/users/with-objects")
        self.assertEqual({u["user_id"]: len(u["objects"]) for u in uwo},
                         {self.u1["user_id"]: 1, self.u2["user_id"]: 2})     # u2: власник "Офісу" + доступ до "Квартири"
        owu = {o["object_id"]: o for o in self.get("/api/objects/with-users")}
        self.assertEqual(len(owu[oid]["users"]), 2)
        self.assertEqual(len(self.get(f"/api/objects/{oid}/users")), 2)
        self.assertEqual(len(self.get(f"/api/users/{self.u2['user_id']}/objects")), 2)
        zu = self.get(f"/api/zones/{zid}/users")
        self.assertEqual({(u["user_id"], u["access_level"]) for u in zu},
                         {(self.u1["user_id"], "owner"), (self.u2["user_id"], "guest")})
        uz = self.get(f"/api/users/{self.u2['user_id']}/zones")
        self.assertEqual((uz[0]["zone_id"], uz[0]["access_level"]), (zid, "guest"))
        r = self.client.put(f"/api/zone-access/{uz[0]['zone_access_id']}", json={"access_level": "admin"})
        self.assertEqual(r.get_json()["access_level"], "admin")
        self.assertEqual(self.client.put(f"/api/zone-access/{uz[0]['zone_access_id']}", json={"zone_id": 999}).status_code, 400)

    def test_misc_errors(self):
        self.assertEqual(self.client.post("/api/users", data="не json").status_code, 400)
        self.assertEqual(self.client.put("/api/users/1", json={}).status_code, 404)
        self.make_world()
        self.assertEqual(self.client.put(f"/api/zones/{self.zone['zone_id']}", json={}).status_code, 400)
        self.assertEqual(self.client.put(f"/api/zones/{self.zone['zone_id']}", json={"foo": 1}).status_code, 400)
        self.assertEqual(self.client.get("/api/unknown").status_code, 404)
        self.assertEqual(self.get("/")["status"], "OK")


if __name__ == "__main__":
    unittest.main()
