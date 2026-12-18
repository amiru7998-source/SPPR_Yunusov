# -*- coding: utf-8 -*-
"""
СВОЯ реализация нарезки текста на чанки (chunking) с overlap.

Это один из «своих» этапов, который требует лаба:
не готовый пайплайн из коробки, а наш простой алгоритм.
"""

from __future__ import annotations


def chunk_text(text: str, chunk_size: int = 280, overlap: int = 60) -> list[str]:
    """
    Режет текст на куски фиксированной длины с перекрытием.

    Пример: size=10, overlap=3
      текст: 0123456789ABCDEF
      чанк0: 0123456789
      чанк1:     789ABCDEF   ← последние 3 символа пересекаются

    Зачем overlap: чтобы предложение на границе куска не «порвалось»
    и нашлось и в одном, и в соседнем чанке.
    """
    text = (text or "").strip()
    if not text:
        return []

    # Если текст короче окна — один чанк
    if len(text) <= chunk_size:
        return [text]

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)  # на сколько сдвигаемся вперёд

    while start < len(text):
        end = min(len(text), start + chunk_size)
        piece = text[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(text):
            break
        start += step

    return chunks
