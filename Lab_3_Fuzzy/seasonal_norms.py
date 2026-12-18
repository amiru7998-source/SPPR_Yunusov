"""Сезонные климатические нормы: средние по архиву за несколько лет."""
from openmeteo_data import fetch_history


def seasonal_norms(city):
    """Средняя температура и ветер по каждому сезону города.

    Возвращает: {'Зима': {'temp': -9.1, 'wind': 4.5}, 'Весна': {...}, ...}
    """
    df = fetch_history(city)
    # Группируем архив по сезонам и считаем среднее по каждому
    grouped = df.groupby("season").agg(
        temp=("temp_mean", "mean"),
        wind=("wind_mean", "mean"),
    ).round(1)
    return grouped.to_dict(orient="index")


def build_norms_table(cities):
    """Таблица норм по всем городам списком словарей (для вывода в main)."""
    table = []
    for city in cities:
        for season, v in seasonal_norms(city).items():
            table.append({
                "city": city, "season": season,
                "temp_norm": v["temp"], "wind_norm": v["wind"],
            })
    return table
