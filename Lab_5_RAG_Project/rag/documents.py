# -*- coding: utf-8 -*-
"""
Работа с базой документов (Database).

Правило лабы: исходники меняем только загрузкой/удалением,
руками текст в «БД» не правим. Метаданные — обязательны.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from config import DOCS_DIR, METADATA_PATH


def load_metadata(path: Path = METADATA_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_metadata(items: list[dict[str, Any]], path: Path = METADATA_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def read_document_text(filename: str, docs_dir: Path = DOCS_DIR) -> str:
    """Читаем TXT/ (просто). PDF/DOCX — через те же расширения при загрузке."""
    path = docs_dir / filename
    suffix = path.suffix.lower()
    data = path.read_bytes()

    if suffix == ".txt":
        return data.decode("utf-8-sig")

    if suffix == ".docx":
        from docx import Document
        from io import BytesIO
        doc = Document(BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text for c in row.cells))
        return "\n".join(parts)

    if suffix == ".pdf":
        # pypdf — простая библиотека, без лишних зависимостей
        from io import BytesIO
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(data))
        texts = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(texts)

    raise ValueError(f"Формат не поддерживается: {suffix} (нужны txt/docx/pdf)")


def add_document(
    uploaded_name: str,
    raw_bytes: bytes,
    meta: dict[str, Any],
    docs_dir: Path = DOCS_DIR,
    metadata_path: Path = METADATA_PATH,
) -> dict[str, Any]:
    """Сохраняем файл в db/documents и добавляем запись в metadata.json."""
    docs_dir.mkdir(parents=True, exist_ok=True)
    target = docs_dir / uploaded_name
    target.write_bytes(raw_bytes)

    items = load_metadata(metadata_path)
    # если файл с таким именем уже был — обновляем метаданные
    items = [x for x in items if x.get("filename") != uploaded_name]
    record = {
        "doc_id": meta.get("doc_id") or uploaded_name.rsplit(".", 1)[0],
        "filename": uploaded_name,
        "title": meta.get("title") or uploaded_name,
        "date": meta.get("date") or str(date.today()),
        "author": meta.get("author") or "unknown",
        "access_level": meta.get("access_level") or "public",
        "cluster": meta.get("cluster") or "misc",
        "version": meta.get("version") or "current",
        "format": uploaded_name.rsplit(".", 1)[-1].lower(),
        "has_table": bool(meta.get("has_table", False)),
        "is_scan": bool(meta.get("is_scan", False)),
    }
    items.append(record)
    save_metadata(items, metadata_path)
    return record


def delete_document(
    filename: str,
    docs_dir: Path = DOCS_DIR,
    metadata_path: Path = METADATA_PATH,
) -> None:
    """Удаляем файл и строку метаданных (без ручного edit текста)."""
    path = docs_dir / filename
    if path.exists():
        path.unlink()
    items = [x for x in load_metadata(metadata_path) if x.get("filename") != filename]
    save_metadata(items, metadata_path)
