# -*- coding: utf-8 -*-
"""
База знаний (Knowledge Base): чанки + эмбеддинги на диске.

Пересобирается из Database (db/), когда меняется корпус или модель.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from config import (
    CHUNKS_PATH,
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    DOCS_DIR,
    EMBEDDING_MODEL_VERSION,
    EMBEDDINGS_PATH,
    KB_DIR,
    METADATA_PATH,
)
from rag.chunking import chunk_text
from rag.documents import load_metadata, read_document_text
from rag.embeddings import encode


def load_chunks(path: Path = CHUNKS_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def load_embeddings(path: Path = EMBEDDINGS_PATH) -> np.ndarray:
    if not path.exists():
        return np.zeros((0, 1), dtype=np.float32)
    return np.load(path)


def rebuild_knowledge_base(
    metadata_path: Path = METADATA_PATH,
    docs_dir: Path = DOCS_DIR,
) -> tuple[list[dict[str, Any]], np.ndarray]:
    """
    Полный цикл: документы → чанки (свой chunking) → эмбеддинги → сохранение.
    """
    KB_DIR.mkdir(parents=True, exist_ok=True)
    meta_list = load_metadata(metadata_path)
    chunks: list[dict[str, Any]] = []

    for meta in meta_list:
        filename = meta["filename"]
        text = read_document_text(filename, docs_dir)
        pieces = chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
        for i, piece in enumerate(pieces):
            chunks.append(
                {
                    "chunk_id": f"{meta['doc_id']}::{i}",
                    "doc_id": meta["doc_id"],
                    "filename": filename,
                    "title": meta.get("title", filename),
                    "cluster": meta.get("cluster", ""),
                    "version": meta.get("version", "current"),
                    "access_level": meta.get("access_level", "public"),
                    "chunk_index": i,
                    "text": piece,
                    "embedding_model_version": EMBEDDING_MODEL_VERSION,
                    # «страница» для txt: номер куска + 1 (для ссылки в ответе)
                    "page": i + 1,
                }
            )

    if chunks:
        matrix = encode([c["text"] for c in chunks])
    else:
        matrix = np.zeros((0, 384), dtype=np.float32)

    CHUNKS_PATH.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    np.save(EMBEDDINGS_PATH, matrix)
    return chunks, matrix
