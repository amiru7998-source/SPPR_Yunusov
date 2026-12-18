# -*- coding: utf-8 -*-
"""
config.py — все настройки проекта в одном месте.
Препод может спросить: «где модель?» → см. EMBEDDING_CACHE_HINT ниже.
"""

from pathlib import Path

# Корень проекта (папка Lab_5_RAG_Project)
ROOT = Path(__file__).resolve().parent

# --- База документов (неизменяемый источник истины) ---
# Сюда кладём исходные TXT/PDF/DOCX. Меняем только загрузкой/удалением.
DB_DIR = ROOT / "db"
DOCS_DIR = DB_DIR / "documents"
METADATA_PATH = DB_DIR / "metadata.json"

# --- База знаний (производная: чанки + эмбеддинги) ---
# Пересобирается скриптом rebuild_kb.py при изменении корпуса/модели.
KB_DIR = ROOT / "kb_store"
CHUNKS_PATH = KB_DIR / "chunks.json"
EMBEDDINGS_PATH = KB_DIR / "embeddings.npy"

# --- Правила IF-THEN и история запросов ---
RULES_PATH = ROOT / "data" / "rules.json"
HISTORY_PATH = ROOT / "data" / "history.json"
GOLDEN_PATH = ROOT / "golden.json"

# --- Собственный chunking (гиперпараметры) ---
# Окно 280 символов, overlap 60 — чтобы фраза на стыке кусков не терялась.
CHUNK_SIZE = 280
CHUNK_OVERLAP = 60

# --- Модель эмбеддингов ---
# Это и есть «ИИшка» для поиска: превращает текст в вектор чисел.
# Библиотека: sentence-transformers
# Имя модели (скачивается ОДИН раз с HuggingFace):
EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

# Где лежит модель на ПК после первой загрузки:
#   macOS/Linux: ~/.cache/huggingface/hub/
#   Windows:     C:\\Users\\<Имя>\\.cache\\huggingface\\hub\\
EMBEDDING_CACHE_HINT = "~/.cache/huggingface/hub/"

# Версия модели пишем в метаданные каждого чанка (требование лабы)
EMBEDDING_MODEL_VERSION = "paraphrase-multilingual-MiniLM-L12-v2@fixed"

# --- Поиск ---
TOP_K_BM25 = 8          # сколько брать из лексического поиска
TOP_K_DENSE = 8         # сколько брать из векторного поиска
TOP_K_FINAL = 4         # сколько чанков отдать в ответ после RRF
RRF_K = 20              # константа RRF: score = 1/(k + rank)
MIN_SCORE = 0.03        # порог RRF: слабее → «Данных недостаточно»
MIN_DENSE = 0.42        # мин. косинусная близость (иначе чанк не берём)
MIN_BM25 = 1.5          # мин. BM25-оценка (иначе чанк не берём)

# Воспроизводимость (seed)
SEED = 42
