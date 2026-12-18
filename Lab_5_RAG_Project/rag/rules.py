# -*- coding: utf-8 -*-
"""
Редактор правил IF-THEN.

Правила хранятся в data/rules.json и влияют на этап retrieval:
например, исключаем устаревшие документы (version=old).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from config import RULES_PATH


def load_rules(path: Path = RULES_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def save_rules(rules: list[dict[str, Any]], path: Path = RULES_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rules, ensure_ascii=False, indent=2), encoding="utf-8")


def apply_retrieval_rules(
    chunks: list[dict[str, Any]],
    rules: list[dict[str, Any]] | None = None,
    user_role: str = "user",
) -> list[dict[str, Any]]:
    """
    Фильтруем чанки ДО поиска по правилам.

    Роли:
      user / пользователь — только access_level=public
      admin / админ / internal — все документы (кроме отсечённых правилами)

    Действия правил:
      - exclude_from_retrieval: убрать чанки (например version=old)
      - public_only_for_user: для роли user оставить только public
    """
    rules = rules if rules is not None else load_rules()
    result = list(chunks)
    role = (user_role or "user").lower()
    is_user = role in {"user", "пользователь", "guest"}

    for rule in rules:
        if not rule.get("enabled", True):
            continue
        action = (rule.get("then") or {}).get("action")
        when = rule.get("when") or {}

        if action == "exclude_from_retrieval":
            field = when.get("field", "version")
            op = when.get("op", "eq")
            value = when.get("value")
            if op == "eq":
                result = [c for c in result if c.get(field) != value]

        elif action in {"public_only_for_user", "exclude_if_guest"} and is_user:
            # пользователь видит только public
            result = [c for c in result if c.get("access_level") == "public"]

    # Даже без правила в JSON: роль user всегда ограничена public
    if is_user:
        result = [c for c in result if c.get("access_level") == "public"]

    return result


def should_insufficient_data(retrieved: list[Any], rules: list[dict[str, Any]] | None = None) -> bool:
    """Правило fallback: пустой retrieval → «Данных недостаточно»."""
    rules = rules if rules is not None else load_rules()
    if retrieved:
        return False
    for rule in rules:
        if not rule.get("enabled", True):
            continue
        if (rule.get("then") or {}).get("action") == "insufficient_data":
            return True
    # даже без явного правила: пусто = недостаточно данных
    return True
