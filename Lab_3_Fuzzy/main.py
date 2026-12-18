"""
Лабораторная работа №3 — нечёткая экспертная система анализа погоды
(алгоритм Мамдани). Города: Казань, Москва, Санкт-Петербург.

Что делает программа:
  1. Берёт текущую погоду по городам (Open-Meteo API, ключ не нужен)
  2. Считает сезонные климатические нормы по многолетнему архиву
  3. Строит нечёткую систему с учётом сезонной нормы города
  4. Считает индекс комфорта 0..100, находит аномалии, даёт рекомендации
  5. Сохраняет графики (plots/) и таблицу results.csv

Запуск:  python3 main.py

Модули проекта:
  config.py         — города, сезоны, константы
  openmeteo_data.py — загрузка погоды из API (текущая + архив)
  seasonal_norms.py — расчёт сезонных норм из архива
  fuzzy_engine.py   — нечёткая система Мамдани (индекс комфорта)
  analysis.py       — сравнение с нормой, аномалии, рекомендации
  plots.py          — графики
"""
import pandas as pd

from config import CITIES
from openmeteo_data import fetch_current
from analysis import analyze_city
from seasonal_norms import build_norms_table
import plots


def main():
    """Главная функция: нормы -> анализ каждого города -> графики и отчёт."""
    print("=" * 70)
    print("Нечёткая экспертная система анализа погоды (Мамдани)")
    print("=" * 70)

    # --- 1. Сезонные нормы из архива (таблица город x сезон) ---
    norms_df = pd.DataFrame(build_norms_table(CITIES.keys()))
    print("\nКлиматические нормы (архив Open-Meteo):")
    print(norms_df.pivot(index="city", columns="season",
                         values="temp_norm").to_string())

    # --- 2. Анализ текущей погоды по каждому городу ---
    results = []
    for city in CITIES:
        print(f"\n>>> {city}: получаю текущую погоду...")
        current = fetch_current(city)      # температура, влажность, ветер из API
        row = analyze_city(current)        # сравнение с нормой + индекс комфорта
        results.append(row)

        print(f"    сезон: {row['season']}, норма: {row['temp_norm']}°C")
        print(f"    сейчас: {row['temp_now']}°C, влажность {row['humidity']}%, "
              f"ветер {row['wind']} м/с")
        print(f"    отклонение от нормы: {row['delta']}°C, аномалия: {row['anomaly']}")
        print(f"    индекс комфорта: {row['comfort']}/100 ({row['comfort_word']})")
        print(f"    рекомендация: {row['recommendation']}")

        # графики функций принадлежности и сезонного профиля по городу
        plots.plot_membership(row["temp_norm"], city, row["season"])
        plots.plot_seasonal_profiles(city)

    # --- 3. Общие графики и таблица результатов ---
    plots.plot_current_vs_norm(results)
    plots.plot_comfort(results)

    df = pd.DataFrame(results)
    df.to_csv("results.csv", index=False, encoding="utf-8-sig")  # sig — чтобы Excel видел кириллицу
    print("\n" + "=" * 70)
    print(df[["city", "season", "temp_now", "temp_norm", "delta",
              "comfort", "anomaly"]].to_string(index=False))
    print("\nГотово: графики в папке plots/, таблица — results.csv")


if __name__ == "__main__":
    main()
