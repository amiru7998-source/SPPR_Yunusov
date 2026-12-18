# -*- coding: utf-8 -*-
"""
Проверка эталонного набора (golden.json).

Запуск:
  python evaluate_golden.py

Смотрим: нашёлся ли правильный файл-источник среди топ-источников.
Проверка hit@k по источникам (не RAGAS).
"""

from __future__ import annotations

import json

from config import GOLDEN_PATH, SEED
import numpy as np

np.random.seed(SEED)

from rag.pipeline import ask


def main() -> None:
    items = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    hits = 0
    print(f"Golden set: {len(items)} вопросов\n")

    for item in items:
        q = item["question"]
        want = item.get("source_file")
        result = ask(q, user_role="internal", log=False)
        sources = [s["filename"] for s in result["sources"]]
        if item.get("expect_insufficient"):
            # Правило отсекает version=old: либо fallback, либо old-файл не в источниках
            ok = ("Данных недостаточно" in result["answer"]) or (
                "cluster3_nps_reglament_v1_old.txt" not in sources
            )
        else:
            ok = want in sources
        hits += int(ok)
        mark = "OK" if ok else "MISS"
        print(f"[{mark}] #{item['id']}: {q}")
        print(f"      эталон: {want if want else 'fallback / без old'}")
        print(f"      нашли:  {sources[:3] or ['—']}")
        print(f"      ответ:  {result['answer'][:120].replace(chr(10), ' ')}...")
        print()

    print(f"Hit@top: {hits}/{len(items)} = {hits/len(items):.0%}")


if __name__ == "__main__":
    main()
