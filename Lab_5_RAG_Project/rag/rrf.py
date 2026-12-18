# -*- coding: utf-8 -*-
"""
СВОЙ Reciprocal Rank Fusion (RRF).

Склеивает два списка результатов (BM25(по слову) + векторный поиск).
Идея: чем выше место в списке — тем больше очков.
score = сумма 1 / (k + rank) по всем спискам, где rank начинается с 1.
"""

from __future__ import annotations


def reciprocal_rank_fusion(
    ranked_lists: list[list[str]],
    k: int = 20,
) -> list[tuple[str, float]]:
    """
    ranked_lists: список ранжирований, каждое — список id чанков по убыванию качества.
    Возвращает [(chunk_id, rrf_score), ...] по убыванию.
    """
    scores: dict[str, float] = {}
    for ranking in ranked_lists:
        for rank, chunk_id in enumerate(ranking, start=1):
            scores[chunk_id] = scores.get(chunk_id, 0.0) + 1.0 / (k + rank)

    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
