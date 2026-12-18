# -*- coding: utf-8 -*-
"""
Простой BM25 — лексический (словесный) поиск.
Ищем по совпадению слов, без нейросети.
"""

from __future__ import annotations

import math
import re
from collections import Counter


def tokenize(text: str) -> list[str]:
    """Разбиваем текст на токены: буквы/цифры, нижний регистр."""
    return re.findall(r"[a-zA-Zа-яА-ЯёЁ0-9_]+", (text or "").lower())


class BM25:
    """
    Классический BM25 Okapi.
    Документы = наши чанки. Чем чаще слово в чанке и реже во всём корпусе —
    тем выше оценка.
    """

    def __init__(self, corpus_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.corpus = corpus_tokens
        self.n_docs = len(corpus_tokens)
        self.doc_len = [len(doc) for doc in corpus_tokens]
        self.avgdl = (sum(self.doc_len) / self.n_docs) if self.n_docs else 0.0

        # df[слово] = в скольких документах оно встречается
        self.df: Counter = Counter()
        for doc in corpus_tokens:
            for term in set(doc):
                self.df[term] += 1

    def idf(self, term: str) -> float:
        """Обратная документная частота (редкие слова важнее)."""
        n = self.df.get(term, 0)
        # стандартная сглаженная формула BM25
        return math.log(1 + (self.n_docs - n + 0.5) / (n + 0.5))

    def score(self, query: str) -> list[float]:
        """Оценка BM25 для каждого документа корпуса относительно query."""
        q_terms = tokenize(query)
        scores = [0.0] * self.n_docs
        if not q_terms or self.n_docs == 0:
            return scores

        for i, doc in enumerate(self.corpus):
            tf = Counter(doc)
            dl = self.doc_len[i] or 1
            s = 0.0
            for term in q_terms:
                if term not in tf:
                    continue
                freq = tf[term]
                denom = freq + self.k1 * (1 - self.b + self.b * dl / (self.avgdl or 1))
                s += self.idf(term) * (freq * (self.k1 + 1)) / denom
            scores[i] = s
        return scores

    def top_indices(
        self, query: str, k: int = 8, min_score: float = 0.0
    ) -> list[tuple[int, float]]:
        """Топ-k индексов чанков [(idx, score), ...] с отсечением слабых."""
        scores = self.score(query)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)
        return [(i, s) for i, s in ranked[:k] if s > min_score]
