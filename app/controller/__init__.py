"""Реєстрація всіх контролерів у Flask-додатку."""
from app.controller.entity_controllers import ALL_BLUEPRINTS


def register_blueprints(app):
    for bp in ALL_BLUEPRINTS:
        app.register_blueprint(bp)
