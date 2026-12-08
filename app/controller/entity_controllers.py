"""Web-контролери: приймають HTTP-запити, викликають сервіси, повертають DTO у JSON.

Кожен blueprint = один ресурс REST API. Стандартний CRUD додає register_crud(),
а нижче описані додаткові маршрути (вивід зв'язків M:1 та M:M).
"""
from flask import Blueprint, jsonify, request

from app.controller.base import register_crud, to_json
from app.service.device_event_service import device_event_service
from app.service.device_service import device_service
from app.service.device_setting_service import device_setting_service
from app.service.notification_setting_service import notification_setting_service
from app.service.object_service import object_service
from app.service.room_service import room_service
from app.service.system_notification_service import system_notification_service
from app.service.user_object_access_service import user_object_access_service
from app.service.user_service import user_service
from app.service.zone_access_service import zone_access_service
from app.service.zone_service import zone_service

users_bp = Blueprint("users", __name__, url_prefix="/api/users")
register_crud(users_bp, user_service)


@users_bp.get("/with-objects")                     
def users_with_objects():
    return jsonify(to_json(user_service.get_all_with_objects()))


@users_bp.get("/<int:user_id>/objects")           
def user_objects(user_id):
    return jsonify(to_json(user_service.get_objects(user_id)))


@users_bp.get("/<int:user_id>/zones")             
def user_zones(user_id):
    return jsonify(to_json(user_service.get_zones(user_id)))


@users_bp.get("/<int:user_id>/notifications")      
def user_notifications(user_id):
    unread = request.args.get("unread", "").lower() == "true"
    return jsonify(to_json(system_notification_service.get_for_user(user_id, unread)))



objects_bp = Blueprint("objects", __name__, url_prefix="/api/objects")
register_crud(objects_bp, object_service)


@objects_bp.get("/with-zones")                   
def objects_with_zones():
    return jsonify(to_json(object_service.get_all_with_zones()))


@objects_bp.get("/with-users")                     
def objects_with_users():
    return jsonify(to_json(object_service.get_all_with_users()))


@objects_bp.get("/<int:object_id>/details")       
def object_details(object_id):
    return jsonify(to_json(object_service.get_details(object_id)))


@objects_bp.get("/<int:object_id>/zones")
def object_zones(object_id):
    return jsonify(to_json(object_service.get_zones(object_id)))


@objects_bp.get("/<int:object_id>/rooms")
def object_rooms(object_id):
    return jsonify(to_json(object_service.get_rooms(object_id)))


@objects_bp.get("/<int:object_id>/users")         
def object_users(object_id):
    return jsonify(to_json(object_service.get_users(object_id)))



zones_bp = Blueprint("zones", __name__, url_prefix="/api/zones")
register_crud(zones_bp, zone_service)


@zones_bp.get("/with-rooms")                       
def zones_with_rooms():
    return jsonify(to_json(zone_service.get_all_with_rooms()))


@zones_bp.get("/<int:zone_id>/rooms")
def zone_rooms(zone_id):
    return jsonify(to_json(zone_service.get_rooms(zone_id)))


@zones_bp.get("/<int:zone_id>/users")              
def zone_users(zone_id):
    return jsonify(to_json(zone_service.get_users(zone_id)))



rooms_bp = Blueprint("rooms", __name__, url_prefix="/api/rooms")
register_crud(rooms_bp, room_service)


@rooms_bp.get("/<int:room_id>/devices")           
def room_devices(room_id):
    return jsonify(to_json(room_service.get_devices(room_id)))



access_bp = Blueprint("user_object_access", __name__, url_prefix="/api/user-object-access")
register_crud(access_bp, user_object_access_service)


zone_access_bp = Blueprint("zone_access", __name__, url_prefix="/api/zone-access")
register_crud(zone_access_bp, zone_access_service)


devices_bp = Blueprint("devices", __name__, url_prefix="/api/devices")
register_crud(devices_bp, device_service)


@devices_bp.get("/<int:device_id>/settings")       
def device_settings(device_id):
    return jsonify(to_json(device_service.get_settings(device_id)))


@devices_bp.get("/<int:device_id>/events")        
def device_events(device_id):
    return jsonify(to_json(device_service.get_events(device_id)))



device_settings_bp = Blueprint("device_settings", __name__, url_prefix="/api/device-settings")
register_crud(device_settings_bp, device_setting_service)


device_events_bp = Blueprint("device_events", __name__, url_prefix="/api/device-events")
register_crud(device_events_bp, device_event_service)


notification_settings_bp = Blueprint("notification_settings", __name__,
                                     url_prefix="/api/notification-settings")
register_crud(notification_settings_bp, notification_setting_service)


system_notifications_bp = Blueprint("system_notifications", __name__,
                                    url_prefix="/api/system-notifications")
register_crud(system_notifications_bp, system_notification_service)


@system_notifications_bp.post("/<int:notification_id>/read")     
def mark_read(notification_id):
    return jsonify(to_json(system_notification_service.mark_read(notification_id)))


ALL_BLUEPRINTS = (users_bp, objects_bp, zones_bp, rooms_bp, access_bp, zone_access_bp,
                  devices_bp, device_settings_bp, device_events_bp,
                  notification_settings_bp, system_notifications_bp)
