"""Завантаження конфігурації з app.yml."""
import os
import yaml

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.yml")


def load_config(path=None):
    """Читає YAML-файл. Шлях можна задати змінною середовища APP_CONFIG."""
    path = path or os.environ.get("APP_CONFIG", DEFAULT_PATH)
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)
