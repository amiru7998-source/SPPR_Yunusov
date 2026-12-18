"""Настройки подключения к Wolfram Alpha API."""
import json  # чтение config.json
import os    # работа с путями файлов

# Путь к config.json — всегда рядом с этим файлом
CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def load_config():
    """Читает настройки (ключ, адрес API, таймаут) из config.json."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)  # JSON сразу превращается в Python-словарь
