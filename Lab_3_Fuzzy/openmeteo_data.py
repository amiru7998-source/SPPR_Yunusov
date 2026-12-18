"""Получение погоды из Open-Meteo API (ключ не требуется)."""
import os
import datetime as dt
import pandas as pd
import requests

from config import CITIES, HISTORY_YEARS, SEASON_BY_MONTH, DATA_DIR

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"          # текущая погода
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"    # многолетний архив


def fetch_current(city):
    """Текущая погода в городе -> dict(temp, humidity, wind, month)."""
    p = CITIES[city]
    params = {
        "latitude": p["lat"],
        "longitude": p["lon"],
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
        "wind_speed_unit": "ms",   # ветер в м/с
        "timezone": "auto",
    }
    r = requests.get(FORECAST_URL, params=params, timeout=20)
    r.raise_for_status()           # ошибка HTTP -> исключение
    cur = r.json()["current"]
    return {
        "city": city,
        "temp": float(cur["temperature_2m"]),
        "humidity": float(cur["relative_humidity_2m"]),
        "wind": float(cur["wind_speed_10m"]),
        "month": dt.datetime.now().month,  # месяц нужен, чтобы узнать сезон
    }


def fetch_history(city):
    """Дневной архив погоды за годы из config -> DataFrame.

    Колонки: date, temp_mean, wind_mean, season.
    Архив кэшируется в data/history_Город.csv — при повторном запуске
    скачивание не нужно, читаем файл.
    """
    path = os.path.join(DATA_DIR, f"history_{city}.csv")
    if os.path.exists(path):       # кэш есть -> просто читаем
        return pd.read_csv(path, parse_dates=["date"])

    # Кэша нет -> скачиваем архив из API
    p = CITIES[city]
    y0, y1 = HISTORY_YEARS
    params = {
        "latitude": p["lat"],
        "longitude": p["lon"],
        "start_date": f"{y0}-01-01",
        "end_date": f"{y1}-12-31",
        "daily": "temperature_2m_mean,wind_speed_10m_mean",
        "wind_speed_unit": "ms",
        "timezone": "auto",
    }
    r = requests.get(ARCHIVE_URL, params=params, timeout=60)
    r.raise_for_status()
    d = r.json()["daily"]

    # Собираем таблицу и добавляем колонку сезона по месяцу
    df = pd.DataFrame({
        "date": pd.to_datetime(d["time"]),
        "temp_mean": d["temperature_2m_mean"],
        "wind_mean": d["wind_speed_10m_mean"],
    })
    df["season"] = df["date"].dt.month.map(SEASON_BY_MONTH)

    os.makedirs(DATA_DIR, exist_ok=True)
    df.to_csv(path, index=False)   # сохраняем кэш
    return df
