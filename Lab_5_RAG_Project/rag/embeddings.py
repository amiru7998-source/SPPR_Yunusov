# -*- coding: utf-8 -*-
"""
Эмбеддинги — «ИИшка», которая превращает текст в вектор чисел.

Где установлена на ПК:
  после первой загрузки модель лежит в кэше HuggingFace:
  ~/.cache/huggingface/hub/
  
"""

from __future__ import annotations

import numpy as np

from config import EMBEDDING_MODEL, SEED

# Ленивая загрузка: модель поднимется только при первом вызове encode()
_model = None


def get_model():
    """Загружает модель один раз и держит в памяти."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        # seed для воспроизводимости
        np.random.seed(SEED)
        _model = SentenceTransformer(EMBEDDING_MODEL)
    return _model


def encode(texts: list[str] | str) -> np.ndarray:
    """
    Текст → вектор(ы).
    Возвращает numpy-массив shape (n, dim) или (dim,) для одного текста.
    """
    single = isinstance(texts, str)
    if single:
        texts = [texts]
    model = get_model()
    vectors = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    arr = np.asarray(vectors, dtype=np.float32)
    return arr[0] if single else arr


def cosine_top(
    query_vec: np.ndarray,
    matrix: np.ndarray,
    k: int = 8,
    min_score: float = 0.0,
) -> list[tuple[int, float]]:
    """
    Плотный (dense) поиск: косинусная близость query ко всем чанкам.
    Матрица уже нормализована → достаточно скалярного произведения.
    """
    if matrix.size == 0:
        return []
    # scores[i] = насколько чанк i похож на вопрос
    scores = matrix @ query_vec
    idx = np.argsort(-scores)[:k]
    return [(int(i), float(scores[i])) for i in idx if scores[i] > min_score]
