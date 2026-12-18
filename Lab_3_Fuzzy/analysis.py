"""Анализ: сравнение текущей погоды с нормой, аномалии, рекомендации."""
from config import SEASON_BY_MONTH, ANOMALY_DELTA
from seasonal_norms import seasonal_norms
from fuzzy_engine import comfort_index


def comfort_word(score):
    """Переводит числовой индекс в слово."""
    if score >= 75: return "отличный"
    if score >= 55: return "хороший"
    if score >= 35: return "средний"
    return "плохой"


def make_recommendation(delta, hum, wind, score):
    """Собирает текстовую рекомендацию из замеченных факторов."""
    tips = []
    if delta <= -ANOMALY_DELTA:      # намного холоднее нормы
        tips.append(f"аномально холодно для сезона ({delta:+.1f}°C к норме) — одевайтесь теплее обычного")
    elif delta >= ANOMALY_DELTA:     # намного теплее нормы
        tips.append(f"аномально тепло для сезона ({delta:+.1f}°C к норме) — можно одеться легче")
    if wind >= 10:
        tips.append("сильный ветер — застегните куртку, будьте осторожны")
    if hum >= 80:
        tips.append("высокая влажность — ощущается холоднее/душнее, чем показывает термометр")
    if not tips:                     # ничего особенного
        tips.append("погода в пределах климатической нормы")
    tips.append(f"комфорт {score}/100 ({comfort_word(score)})")
    return "; ".join(tips).capitalize() + "."


def analyze_city(current):
    """Полный анализ одного города -> словарь-строка для отчёта."""
    city = current["city"]
    season = SEASON_BY_MONTH[current["month"]]      # сезон по текущему месяцу
    norm = seasonal_norms(city)[season]             # норма этого сезона

    delta = current["temp"] - norm["temp"]          # отклонение от нормы
    # Главный расчёт: индекс комфорта от нечёткой системы (Мамдани)
    score = comfort_index(current["temp"], current["humidity"], current["wind"],
                          norm["temp"])

    return {
        "city": city,
        "season": season,
        "temp_now": current["temp"],
        "temp_norm": norm["temp"],
        "delta": round(delta, 1),
        "humidity": current["humidity"],
        "wind": current["wind"],
        "comfort": score,
        "comfort_word": comfort_word(score),
        "anomaly": "ДА" if abs(delta) >= ANOMALY_DELTA else "нет",
        "recommendation": make_recommendation(delta, current["humidity"],
                                              current["wind"], score),
    }
