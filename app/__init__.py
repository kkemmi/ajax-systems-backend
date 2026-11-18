"""Фабрика Flask-додатку."""
import logging

from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from app.config import load_config
from app.controller import register_blueprints
from app.database import close_connection
from app.exceptions import AppError

log = logging.getLogger(__name__)


def create_app(config=None):
    """config: словник {'server': ..., 'datasource': ...} (для тестів);
    якщо не задано, читається app.yml."""
    app = Flask(__name__)
    app.json.ensure_ascii = False        # українські літери в JSON без \uXXXX
    app.json.sort_keys = False           # зберігати порядок полів DTO

    cfg = config or load_config()
    app.config["SERVER"] = cfg.get("server", {})
    app.config["DATASOURCE"] = cfg.get("datasource", {})

    register_blueprints(app)
    app.teardown_appcontext(close_connection)
    _register_error_handlers(app)

    @app.get("/")
    def index():
        return jsonify({"service": "Ajax Systems Back-End", "status": "OK",
                        "database": app.config["DATASOURCE"].get("database")})

    return app


def _register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        body = {"error": e.message, "status": e.status}
        if e.details:
            body["details"] = e.details
        return jsonify(body), e.status

    @app.errorhandler(HTTPException)
    def handle_http_error(e):
        return jsonify({"error": e.description, "status": e.code}), e.code

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        # Помилки MySQL перетворюються на зрозумілі відповіді
        try:
            import pymysql
            if isinstance(e, pymysql.err.IntegrityError):
                code = e.args[0] if e.args else None
                msg = {1062: "Запис із такими унікальними даними вже існує",
                       1451: "Неможливо видалити: є пов'язані записи",
                       1452: "Посилання на неіснуючий запис"}.get(code, "Порушення цілісності даних")
                return jsonify({"error": msg, "status": 409}), 409
            if isinstance(e, pymysql.err.OperationalError):
                return jsonify({"error": "Немає підключення до MySQL. Перевірте app.yml і чи запущений сервер",
                                "status": 503}), 503
        except ImportError:
            pass
        log.exception("Непередбачена помилка")
        return jsonify({"error": "Внутрішня помилка сервера", "status": 500}), 500
