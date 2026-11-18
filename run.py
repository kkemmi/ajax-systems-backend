"""Точка входу: запуск Flask-додатку (аналог головного класу Spring Boot)."""
from app import create_app

app = create_app()

if __name__ == "__main__":
    server = app.config["SERVER"]
    app.run(host=server.get("host", "0.0.0.0"),
                            port=int(server.get("port", 5001)),
            debug=bool(server.get("debug", False)))
                            
