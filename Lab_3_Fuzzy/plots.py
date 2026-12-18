"""Графики для отчёта (matplotlib, сохранение в plots/)."""
import os
import matplotlib
matplotlib.use("Agg")  # рисовать в файл, без окна
import matplotlib.pyplot as plt
import numpy as np

from config import PLOTS_DIR
from fuzzy_engine import build_system
from openmeteo_data import fetch_history

plt.rcParams["font.family"] = "DejaVu Sans"


def _save(fig, name):
    """Сохраняет фигуру в plots/ и закрывает её."""
    os.makedirs(PLOTS_DIR, exist_ok=True)
    path = os.path.join(PLOTS_DIR, name)
    fig.savefig(path, dpi=130, bbox_inches="tight")
    plt.close(fig)
    return path


def plot_membership(temp_norm, city, season):
    """Рисует функции принадлежности всех переменных (2x2 графика)."""
    _, (temperature, humidity, wind, comfort) = build_system(temp_norm)

    fig, axes = plt.subplots(2, 2, figsize=(11, 7))
    for ax, var, title in [
        (axes[0, 0], temperature, f"Температура (норма {temp_norm}°C)"),
        (axes[0, 1], humidity, "Влажность"),
        (axes[1, 0], wind, "Ветер"),
        (axes[1, 1], comfort, "Комфорт"),
    ]:
        # Каждый терм переменной — отдельная кривая
        for label, term in var.terms.items():
            ax.plot(var.universe, term.mf, label=label)
        ax.set_title(title)
        ax.legend(fontsize=8)
        ax.grid(alpha=0.3)
    fig.suptitle(f"Функции принадлежности — {city}, {season}", fontsize=13)
    fig.tight_layout()
    return _save(fig, f"membership_{city}_{season}.png")


def plot_seasonal_profiles(city):
    """Среднемесячная температура за год (по архиву)."""
    df = fetch_history(city)
    monthly = df.groupby(df["date"].dt.month)["temp_mean"].mean()
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(monthly.index, monthly.values, marker="o", color="#2e7d32")
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(["Янв", "Фев", "Мар", "Апр", "Май", "Июн",
                        "Июл", "Авг", "Сен", "Окт", "Ноя", "Дек"])
    ax.set_ylabel("°C")
    ax.set_title(f"Сезонный профиль температуры — {city} (архив)")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    return _save(fig, f"season_profile_{city}.png")


def plot_current_vs_norm(results):
    """Столбцы: текущая температура против сезонной нормы по городам."""
    cities = [r["city"] for r in results]
    now = [r["temp_now"] for r in results]
    norm = [r["temp_norm"] for r in results]

    x = np.arange(len(cities))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.bar(x - 0.2, now, width=0.4, label="Сейчас", color="#ef6c00")
    ax.bar(x + 0.2, norm, width=0.4, label="Сезонная норма", color="#1565c0")
    ax.set_xticks(x)
    ax.set_xticklabels(cities)
    ax.set_ylabel("°C")
    ax.axhline(0, color="#333", lw=0.8)
    ax.legend()
    ax.set_title("Текущая температура vs сезонная норма")
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    return _save(fig, "current_vs_norm.png")


def plot_comfort(results):
    """Столбцы: итоговый индекс комфорта по городам."""
    cities = [r["city"] for r in results]
    scores = [r["comfort"] for r in results]

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(cities, scores, color=["#2e7d32", "#8e24aa", "#ef6c00"])
    ax.set_ylim(0, 100)
    ax.set_ylabel("Индекс комфорта, 0..100")
    ax.set_title("Результат нечёткого вывода (Мамдани)")
    # Подпись значения над каждым столбцом
    for b, s in zip(bars, scores):
        ax.text(b.get_x() + b.get_width() / 2, s + 2, str(s),
                ha="center", fontweight="bold")
    ax.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    return _save(fig, "comfort_by_city.png")
