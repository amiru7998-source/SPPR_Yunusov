# -*- coding: utf-8 -*-
"""
Интерфейс Streamlit. Запуск: streamlit run app.py

Роли:
  пользователь — только чат (ищет по public-документам) + история + о системе
  админ — всё: документы, правила, пересборка базы, поиск по всем документам
"""

from __future__ import annotations

from datetime import date

import streamlit as st

from config import CHUNK_OVERLAP, CHUNK_SIZE, EMBEDDING_CACHE_HINT, EMBEDDING_MODEL
from rag.documents import add_document, delete_document, load_metadata
from rag.kb import rebuild_knowledge_base
from rag.pipeline import ask, load_history
from rag.rules import load_rules, save_rules

st.set_page_config(page_title="ЛР5 RAG", layout="wide")
st.title("ЛР5 — RAG")

# --- Роль ---
role_label = st.sidebar.selectbox("Роль", ["пользователь", "админ"], index=0)
is_admin = role_label == "админ"
# в пайплайне: admin видит все уровни доступа, user — только public
pipeline_role = "admin" if is_admin else "user"

st.sidebar.caption(
    "Админ: документы, правила, все уровни доступа.\n"
    "Пользователь: только чат по public-документам."
)

menu = ["Чат", "История", "О системе"]
if is_admin:
    menu = ["Чат", "Документы", "Правила", "История", "О системе"]

section = st.sidebar.radio("Раздел", menu)

# ---------- ЧАТ ----------
if section == "Чат":
    st.caption(f"Роль: **{role_label}** → поиск как `{pipeline_role}`")
    with st.form("ask_form"):
        q = st.text_input("Вопрос", placeholder="Какие поля есть у карточки изобретения ФИПС?")
        go = st.form_submit_button("Спросить")
    if go and q.strip():
        with st.spinner("Поиск..."):
            st.session_state["last"] = ask(q.strip(), user_role=pipeline_role, log=True)

    if "last" in st.session_state:
        result = st.session_state["last"]
        st.subheader("Ответ")
        st.write(result["answer"])
        st.subheader("Источники")
        if not result["sources"]:
            st.info("Данных недостаточно")
        for i, s in enumerate(result["sources"]):
            with st.expander(f'{i+1}. {s["filename"]} · стр. {s["page"]}', expanded=(i == 0)):
                st.write(s["text"])

# ---------- ДОКУМЕНТЫ (только админ) ----------
elif section == "Документы":
    if not is_admin:
        st.warning("Доступ только у админа")
        st.stop()

    meta = load_metadata()
    st.dataframe(meta, use_container_width=True)

    st.subheader("Загрузить")
    with st.form("upload"):
        f = st.file_uploader("Файл", type=["txt", "pdf", "docx"])
        title = st.text_input("Название")
        version = st.selectbox("Версия", ["current", "old"])
        access = st.selectbox("Доступ", ["public", "internal"])
        ok = st.form_submit_button("Сохранить")
    if ok:
        if f and title.strip():
            add_document(
                f.name,
                f.getvalue(),
                {
                    "title": title,
                    "author": "Комаров Г.",
                    "cluster": "misc",
                    "version": version,
                    "access_level": access,
                    "date": str(date.today()),
                },
            )
            st.success("Сохранено. Нажмите «Пересобрать базу».")
        else:
            st.error("Нужны файл и название.")

    names = [m["filename"] for m in meta]
    if names:
        st.subheader("Удалить")
        victim = st.selectbox("Файл", names)
        if st.button("Удалить"):
            delete_document(victim)
            st.success("Удалён. Пересоберите базу.")
            st.rerun()

    st.subheader("Пересобрать базу")
    st.caption(f"chunk={CHUNK_SIZE}, overlap={CHUNK_OVERLAP}")
    if st.button("Пересобрать"):
        with st.spinner("Считаю эмбеддинги..."):
            chunks, matrix = rebuild_knowledge_base()
        st.success(f"Готово: {len(chunks)} чанков")

# ---------- ПРАВИЛА (только админ) ----------
elif section == "Правила":
    if not is_admin:
        st.warning("Доступ только у админа")
        st.stop()

    rules = load_rules()
    for i, rule in enumerate(rules):
        enabled = st.checkbox(
            rule.get("description", rule.get("id")),
            value=rule.get("enabled", True),
            key=f"en_{i}",
        )
        rules[i]["enabled"] = enabled
    if st.button("Сохранить"):
        save_rules(rules)
        st.success("Сохранено")

# ---------- ИСТОРИЯ ----------
elif section == "История":
    hist = load_history()
    if not hist:
        st.info("Пока пусто")
    else:
        st.dataframe(hist[::-1], use_container_width=True)

# ---------- О СИСТЕМЕ ----------
else:
    st.markdown(
        f"""
**Роли**
- **пользователь** — чат только по документам `public`
- **админ** — документы, правила, пересборка; поиск по всем документам

**Где модель на ПК**
- Модель: `{EMBEDDING_MODEL}`
- Библиотека: `sentence-transformers`
- Кэш: `{EMBEDDING_CACHE_HINT}`
- Работает локально на CPU (не облако)

**Платформа**
- Локально на вашем ПК: Python + Streamlit (`http://localhost:8501`)
- Не AWS / не сервер в интернете

Если ничего не найдено → **«Данных недостаточно»**
"""
    )
