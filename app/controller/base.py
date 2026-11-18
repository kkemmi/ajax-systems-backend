"""Спільні утиліти контролерів: JSON-відповіді та типові CRUD-маршрути."""
from flask import jsonify, request

from app.exceptions import ValidationError


def to_json(obj):
    """DTO / CompositeDTO / список DTO -> JSON-сумісна структура."""
    if isinstance(obj, (list, tuple)):
        return [to_json(o) for o in obj]
    return obj.to_dict()


def json_body():
    data = request.get_json(silent=True)
    if data is None:
        raise ValidationError("Тіло запиту має бути коректним JSON (Content-Type: application/json)")
    return data


def register_crud(bp, service):
    """Додає 5 стандартних маршрутів CRUD до blueprint.

    GET    /            список (з необов'язковими фільтрами ?поле=значення)
    GET    /<id>        один запис
    POST   /            створення (201)
    PUT    /<id>        оновлення (також PATCH)
    DELETE /<id>        видалення (204)
    """

    @bp.get("", strict_slashes=False)
    def list_items():
        filters = {k: v for k, v in request.args.items() if k in service.FILTERS}
        return jsonify(to_json(service.get_all(filters)))

    @bp.get("/<int:item_id>")
    def get_item(item_id):
        return jsonify(to_json(service.get_by_id(item_id)))

    @bp.post("", strict_slashes=False)
    def create_item():
        return jsonify(to_json(service.create(json_body()))), 201

    @bp.route("/<int:item_id>", methods=["PUT", "PATCH"])
    def update_item(item_id):
        return jsonify(to_json(service.update(item_id, json_body())))

    @bp.delete("/<int:item_id>")
    def delete_item(item_id):
        service.delete(item_id)
        return "", 204
