# -*- coding: utf-8 -*-
"""
Пересборка базы знаний из db/documents + metadata.json.

Запуск:
  python rebuild_kb.py

Когда запускать:
  - добавили/удалили документ
  - сменили модель эмбеддингов
  - поменяли CHUNK_SIZE / CHUNK_OVERLAP
"""

from config import SEED
import numpy as np

np.random.seed(SEED)

from rag.kb import rebuild_knowledge_base


def main() -> None:
    print("Собираю чанки и эмбеддинги... (первый раз скачает модель ~100MB)")
    chunks, matrix = rebuild_knowledge_base()
    print(f"Готово: чанков={len(chunks)}, embeddings shape={matrix.shape}")
    print("Файлы: kb_store/chunks.json и kb_store/embeddings.npy")


if __name__ == "__main__":
    main()
