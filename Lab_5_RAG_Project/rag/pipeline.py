# -*- coding: utf-8 -*-
"""
Главный пайплайн RAG: вопрос → поиск → ответ + ссылки на источники.

Схема :
  1) загружаем чанки и эмбеддинги из kb_store/
  2) применяем IF-THEN правила (например, выкидываем version=old)
  3) BM25 (слова) + dense (векторы)
  4) свой RRF склеивает два списка
  5) из топ-чанков собираем ответ; если пусто → «Данных недостаточно»
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from config import (
    HISTORY_PATH,
    MIN_BM25,
    MIN_DENSE,
    MIN_SCORE,
    RRF_K,
    TOP_K_BM25,
    TOP_K_DENSE,
    TOP_K_FINAL,
)
from rag.bm25 import BM25, tokenize
from rag.embeddings import cosine_top, encode
from rag.kb import load_chunks, load_embeddings
from rag.rrf import reciprocal_rank_fusion
from rag.rules import apply_retrieval_rules, load_rules, should_insufficient_data

INSUFFICIENT = "Данных недостаточно"


def _save_history(question: str, answer: str, sources: list[dict[str, Any]]) -> None:
    """История запросов (требование лабы)."""
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    history = []
    if HISTORY_PATH.exists():
        history = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
    history.append(
        {
            "time": datetime.now().isoformat(timespec="seconds"),
            "question": question,
            "answer": answer,
            "sources": [
                {"filename": s["filename"], "page": s["page"], "title": s["title"]}
                for s in sources
            ],
        }
    )
    HISTORY_PATH.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def load_history() -> list[dict[str, Any]]:
    if not HISTORY_PATH.exists():
        return []
    return json.loads(HISTORY_PATH.read_text(encoding="utf-8"))


def ask(question: str, user_role: str = "internal", log: bool = True) -> dict[str, Any]:
    """
    Ответ на вопрос пользователя.

    Возвращает словарь:
      answer  — текст ответа
      sources — список чанков-источников (файл, страница, фрагмент)
      debug   — служебная информация (для вкладки «как искали»)
    """
    question = (question or "").strip()
    all_chunks = load_chunks()
    embeddings = load_embeddings()
    rules = load_rules()

    if not question:
        return {"answer": INSUFFICIENT, "sources": [], "debug": {"reason": "empty_question"}}

    # 1) Правила фильтрации метаданных (ДО поиска)
    filtered = apply_retrieval_rules(all_chunks, rules, user_role=user_role)
    if not filtered:
        answer = INSUFFICIENT if should_insufficient_data([], rules) else INSUFFICIENT
        if log:
            _save_history(question, answer, [])
        return {"answer": answer, "sources": [], "debug": {"reason": "all_filtered_by_rules"}}

    # Индексы отфильтрованных чанков в полном списке (для эмбеддингов)
    id_to_full = {c["chunk_id"]: i for i, c in enumerate(all_chunks)}
    filtered_ids = [c["chunk_id"] for c in filtered]
    filtered_index = {cid: n for n, cid in enumerate(filtered_ids)}

    # 2) BM25 по отфильтрованным текстам
    bm25 = BM25([tokenize(c["text"]) for c in filtered])
    bm25_hits = bm25.top_indices(question, k=TOP_K_BM25, min_score=MIN_BM25)
    bm25_ranked = [filtered_ids[i] for i, _ in bm25_hits]

    # 3) Dense-поиск
    q_vec = encode(question)
    # берём только строки эмбеддингов отфильтрованных чанков
    rows = []
    row_map = []  # row in submatrix -> chunk_id
    for cid in filtered_ids:
        full_i = id_to_full[cid]
        if full_i < len(embeddings):
            rows.append(embeddings[full_i])
            row_map.append(cid)
    import numpy as np

    sub = np.vstack(rows) if rows else np.zeros((0, q_vec.shape[0]), dtype=np.float32)
    dense_hits = cosine_top(q_vec, sub, k=TOP_K_DENSE, min_score=MIN_DENSE)
    dense_ranked = [row_map[i] for i, _ in dense_hits]

    # Если оба поиска пустые — сразу fallback
    if not bm25_ranked and not dense_ranked:
        if log:
            _save_history(question, INSUFFICIENT, [])
        return {
            "answer": INSUFFICIENT,
            "sources": [],
            "debug": {"reason": "both_retrievers_empty"},
        }

    # 4) Свой RRF
    fused = reciprocal_rank_fusion([bm25_ranked, dense_ranked], k=RRF_K)
    top = fused[:TOP_K_FINAL]

    if not top or top[0][1] < MIN_SCORE:
        answer = INSUFFICIENT
        sources: list[dict[str, Any]] = []
        if log:
            _save_history(question, answer, sources)
        return {
            "answer": answer,
            "sources": sources,
            "debug": {
                "bm25": bm25_ranked,
                "dense": dense_ranked,
                "fused": fused[:10],
                "reason": "weak_or_empty",
            },
        }

    # 5) Собираем источники и простой extractive-ответ
    by_id = {c["chunk_id"]: c for c in filtered}
    sources = []
    for cid, score in top:
        c = by_id[cid]
        sources.append(
            {
                "chunk_id": cid,
                "filename": c["filename"],
                "title": c["title"],
                "page": c["page"],
                "text": c["text"],
                "score": score,
                "version": c.get("version"),
                "cluster": c.get("cluster"),
            }
        )

    # Ответ: берём самый релевантный фрагмент + помечаем источник
    best = sources[0]
    answer = (
        f"{best['text'].strip()}\n\n"
        f"Источник: {best['filename']}, стр./чанк {best['page']} ({best['title']})"
    )

    if log:
        _save_history(question, answer, sources)

    return {
        "answer": answer,
        "sources": sources,
        "debug": {
            "bm25": bm25_ranked,
            "dense": dense_ranked,
            "fused": [(cid, round(sc, 4)) for cid, sc in fused[:10]],
        },
    }
