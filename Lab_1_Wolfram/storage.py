"""Сохранение результатов: полные JSON-ответы и итоговый текстовый файл."""
import json     # сериализация словаря в JSON-файл
import logging  # пишем в лог факт сохранения
import os       # создание папок и склейка путей


def prepare_dir(path):
    """Создаёт папку для результатов (если есть, не создаем)."""
    os.makedirs(path, exist_ok=True)
    return path


def save_raw_json(queryresult, out_dir, index):
    """Сохраняет полный ответ API в отдельный файл raw_XX.json (01, 02, ... 15)."""
    path = os.path.join(out_dir, f"raw_{index:02d}.json")  # :02d — номер с ведущим нулём
    with open(path, "w", encoding="utf-8") as f:
        # indent=2 —  отступы; ensure_ascii=False — кириллица как есть
        json.dump(queryresult, f, ensure_ascii=False, indent=2)
    return path


def append_summary(lines, out_dir):
    """Записывает сводный человекочитаемый отчёт по всем запросам в summary.txt."""
    path = os.path.join(out_dir, "summary.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n\n".join(lines))  # блоки ответов разделяем пустой строкой
    logging.getLogger("wolfram").info("Сводный отчёт записан: %s", path)
    return path
