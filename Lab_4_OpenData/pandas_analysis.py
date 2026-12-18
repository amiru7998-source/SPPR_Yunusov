import json                                   # чтение JSON-файла
import re                                     # регулярки (вытащить год из даты)
from collections import Counter               # счётчик для топов (МПК, владельцы)
from pathlib import Path                      # пути к файлам

import pandas as pd                           # таблицы и статистика


# --- Пути: считаем от папки, где лежит сам скрипт ---
ROOT = Path(__file__).resolve().parent         # папка скрипта (не зависит от cwd)
INPUT = ROOT / "data" / "patents_variant_2.json"      # входной JSON
OUTPUT_CSV = ROOT / "data" / "patents_analysis.csv"   # выходная таблица


# --- 1. Читаем готовый JSON (список патентов) ---
with open(INPUT, "r", encoding="utf-8") as f:
    data = json.load(f)                        # data = list[dict], один dict = один патент


# --- 2. Разворачиваем вложенные поля в плоские строки для таблицы ---
rows = []
for p in data:
    app = p.get("application_details", {})     # блок заявки (может отсутствовать)
    status = p.get("status_info", {}) or {}    # блок статуса; or {} — если пришёл None

    rows.append({
        # Идентификация патента
        "patent_id": p.get("patent_id", ""),
        "patent_type": p.get("patent_type", ""),
        "patent_number_full": p.get("patent_number_full", ""),
        "title": p.get("title", ""),

        # Статус
        "status": status.get("status", ""),
        "last_change": status.get("last_change", ""),

        # Даты и номер заявки
        "application_number": app.get("application_number", ""),
        "application_date": app.get("application_date", ""),
        "registration_date": app.get("registration_date", ""),
        "publication_date": app.get("publication_date", ""),
        "publication_bulletin_number": app.get("publication_bulletin_number", ""),

        # Классификаторы: список dict -> склеиваем коды через "; "
        "ipc_codes": "; ".join(x.get("code", "") for x in p.get("ipc", [])),
        "cpc_codes": "; ".join(x.get("code", "") for x in p.get("cpc", [])),

        # Количественные признаки (длины/числа) — удобно для статистики
        "inventors_count": len(p.get("inventors", []) or []),   # or [] — если None
        "owners_count": len(p.get("owners", []) or []),
        "abstract_len": len(p.get("abstract", "") or ""),       # длина реферата
        "claims_len": len(p.get("claims", "") or ""),           # длина формулы
        "sections_count": len(p.get("description_sections", []) or []),

        # Булев признак: есть ли отчёт о поиске (bool от непустой строки)
        "has_search_report": bool(p.get("search_report", "")),

        # Прочее
        "correspondence_address": p.get("correspondence_address", ""),
        "url": p.get("url", ""),
    })

df = pd.DataFrame(rows)                        # плоская таблица: строки = патенты


# --- 3. Общая статистика по датасету ---
print("=" * 60)
print("ОБЩАЯ СТАТИСТИКА (вариант 2)")
print("=" * 60)
print(f"Файл:                      {INPUT.name}")
print(f"Всего патентов:            {len(df)}")
# Сколько патентов каждого типа (value_counts)
print(f"По типам:\n{df['patent_type'].value_counts().to_string()}")
print(f"Уникальных названий:       {df['title'].nunique()}")   # уникальные title
# Уникальные владельцы/авторы: set по всем патентам (owners/inventors — строки)
print(f"Уникальных владельцев:     {len(set(o for p in data for o in (p.get('owners') or [])))}")
print(f"Уникальных авторов:        {len(set(i for p in data for i in (p.get('inventors') or [])))}")
print(f"Патентов с отчётом поиска: {int(df['has_search_report'].sum())}")  # сумма True


# --- 4. Вытаскиваем год из ISO-даты "YYYY-MM-DD" ---
def year(date_iso: str) -> str:
    m = re.match(r"(\d{4})-\d{2}-\d{2}", date_iso or "")  # первые 4 цифры + месяц-день
    return m.group(1) if m else ""                        # нет даты -> пустая строка


df["pub_year"] = df["publication_date"].apply(year)       # год публикации
df["reg_year"] = df["registration_date"].apply(year)      # год регистрации

# Публикации по годам (пустые годы отбрасываем, сортируем по возрастанию)
print("\nПубликация по годам:")
pub = df[df["pub_year"] != ""]["pub_year"].value_counts().sort_index()
print(pub.to_string() if len(pub) else "  (нет дат)")

# Регистрации по годам — аналогично
print("\nРегистрация по годам:")
reg = df[df["reg_year"] != ""]["reg_year"].value_counts().sort_index()
print(reg.to_string() if len(reg) else "  (нет дат)")


# --- 5. ТОП разделов МПК (первый уровень, до пробела) ---
ipc_counter = Counter()
for p in data:
    for cls in p.get("ipc", []) or []:
        code = cls.get("code", "")
        # "A01B 1/00" -> берём "A01B" (раздел/класс); если пробела нет — код целиком
        ipc_counter[code.split()[0] if " " in code else code] += 1

print("\nТОП-10 разделов МПК (первый уровень):")
for code, cnt in ipc_counter.most_common(10):             # 10 самых частых
    print(f"  {code:<12}{cnt}")                          # выравнивание по ширине 12


# --- 6. ТОП полных кодов МПК (как есть, целиком) ---
ipc_full = Counter()
for p in data:
    for cls in p.get("ipc", []) or []:
        ipc_full[cls.get("code", "")] += 1

print("\nТОП-10 полных кодов МПК:")
for code, cnt in ipc_full.most_common(10):
    print(f"  {code:<20}{cnt}")


# --- 7. Заполненность ключевых полей (сколько непустых из всех) ---
print("\nЗаполненность полей:")
for col in ["title", "status", "application_number", "application_date",
            "publication_date", "registration_date", "ipc_codes",
            "correspondence_address"]:
    # astype(str) — чтобы None не ломал .str.len(); >0 = поле заполнено
    filled = (df[col].astype(str).str.len() > 0).sum()
    print(f"  {col:<28}{filled:>6} / {len(df)}")


# --- 8. Распределение числа авторов на патент ---
print("\nРаспределение числа авторов на патент:")
print(df["inventors_count"].value_counts().sort_index().to_string())


# --- 9. ТОП патентообладателей (по всем owners во всех патентах) ---
owner_counter = Counter()
for p in data:
    for o in p.get("owners", []) or []:
        owner_counter[o] += 1

print("\nТОП-10 патентообладателей:")
for owner, cnt in owner_counter.most_common(10):
    print(f"  {cnt:>3}  {owner[:80]}")                   # обрезаем длинные имена до 80


# --- 10. Сохраняем итоговую таблицу в CSV ---
# utf-8-sig — BOM, чтобы Excel корректно открыл кириллицу
df.to_csv(OUTPUT_CSV, index=False, encoding="utf-8-sig")
print(f"\nФайл {OUTPUT_CSV} сохранён (utf-8-sig, Excel).")