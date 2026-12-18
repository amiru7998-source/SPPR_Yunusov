# СППР — лабораторные работы

**Студент:** Юнусов Амир Шамилевич
**Группа:** 09-302
**Предмет:** СППР (системы поддержки принятия решений)

## Работы

| Папка | Тема |
| --- | --- |
| `Lab_1_Wolfram` | Интеграция с экспертной системой Wolfram Alpha: 15 запросов, разбор ответа и сохранение отчёта |
| `Lab_2_Prolog` | Экспертные системы на Prolog: советы по погоде и учёт нарушений ПДД |
| `Lab_3_Fuzzy` | Нечёткая экспертная система анализа погоды (алгоритм Мамдани) по данным Open-Meteo |
| `Lab_4_OpenData` | Открытые данные ФИПС: сбор патентов (вариант 2) и анализ в Pandas |
| `Lab_5_RAG_Project` | RAG-система: поиск по документам (BM25 и эмбеддинги) и интерфейс Streamlit |

Отчёты по первым трём работам лежат в корне:

- `лаб 1 wolfram.docx`
- `лаб 2 prolog.docx`
- `лаб 3 fuzzy.docx`

Отчёты по 4-й и 5-й работам лежат в папках этих лабораторных.

## Как запустить

**Лабораторная 1.** Скопируйте `Lab_1_Wolfram/config.example.json` в `Lab_1_Wolfram/config.json` и вставьте свой AppID Wolfram Alpha. Затем из папки `Lab_1_Wolfram`:

```
python main.py
```

Ключ API в репозиторий не входит.

**Лабораторная 2.** В SWI-Prolog:

```
?- [weather].
?- advice_for('Казань', A).
?- [violations].
?- show_all.
```

**Лабораторная 3.** Из папки `Lab_3_Fuzzy`:

```
pip install -r requirements.txt
python main.py
```

Программа скачивает погоду через Open-Meteo (ключ не нужен), считает сезонные нормы, индекс комфорта и сохраняет графики в `plots/` и таблицу `results.csv`.

**Лабораторная 4.** Из папки `Lab_4_OpenData`:

```
pip install -r requirements.txt
python pandas_analysis.py
```

Парсер карточек ФИПС запускается через `parser_fips.py` (нужен Chrome). Готовый набор патентов уже лежит в `data/patents_variant_2.json`.

**Лабораторная 5.** Из папки `Lab_5_RAG_Project`:

```
pip install -r requirements.txt
streamlit run app.py
```

Виртуальное окружение `.venv` в репозиторий не входит: зависимости ставятся из `requirements.txt`.
