"""Нечёткая система Мамдани (scikit-fuzzy).

Входы:  температура, влажность, ветер.
Выход:  индекс комфорта 0..100.

Главная идея: функции принадлежности температуры строятся
ОТНОСИТЕЛЬНО СЕЗОННОЙ НОРМЫ города — "комфортно" зимой и летом
означает разные диапазоны температур.
"""
import numpy as np
import skfuzzy as fuzz
from skfuzzy import control as ctrl


def build_system(temp_norm):
    """Строит систему нечёткого вывода под сезонную норму температуры."""

    # Шкалы (вселенные) входных и выходной переменных
    temperature = ctrl.Antecedent(np.arange(-35, 41, 1), "temperature")
    humidity    = ctrl.Antecedent(np.arange(0, 101, 1), "humidity")
    wind        = ctrl.Antecedent(np.arange(0, 26, 1), "wind")
    comfort     = ctrl.Consequent(np.arange(0, 101, 1), "comfort")

    # Температура: термы "привязаны" к норме n — центр "комфортно" = норма сезона.
    # trimf — треугольная функция, trapmf — трапециевидная
    n = temp_norm
    temperature["холодно"]   = fuzz.trapmf(temperature.universe, [-35, -35, n - 10, n - 4])
    temperature["прохладно"] = fuzz.trimf(temperature.universe, [n - 8, n - 3, n + 1])
    temperature["комфортно"] = fuzz.trimf(temperature.universe, [n - 2, n + 2, n + 6])
    temperature["жарко"]     = fuzz.trapmf(temperature.universe, [n + 3, n + 8, 41, 41])

    # Влажность, %
    humidity["сухо"]      = fuzz.trapmf(humidity.universe, [0, 0, 20, 40])
    humidity["нормально"] = fuzz.trimf(humidity.universe, [30, 55, 75])
    humidity["влажно"]    = fuzz.trapmf(humidity.universe, [65, 80, 100, 100])

    # Ветер, м/с
    wind["слабый"]    = fuzz.trapmf(wind.universe, [0, 0, 3, 6])
    wind["умеренный"] = fuzz.trimf(wind.universe, [4, 8, 12])
    wind["сильный"]   = fuzz.trapmf(wind.universe, [10, 15, 25, 25])

    # Выход: индекс комфорта 0..100
    comfort["плохо"]   = fuzz.trapmf(comfort.universe, [0, 0, 15, 35])
    comfort["средне"]  = fuzz.trimf(comfort.universe, [25, 45, 65])
    comfort["хорошо"]  = fuzz.trimf(comfort.universe, [55, 75, 85])
    comfort["отлично"] = fuzz.trapmf(comfort.universe, [75, 88, 100, 100])

    # База нечётких правил (экспертные знания).
    # & = И (минимум), | = ИЛИ (максимум)
    rules = [
        ctrl.Rule(temperature["комфортно"] & humidity["нормально"] & wind["слабый"],    comfort["отлично"]),
        ctrl.Rule(temperature["комфортно"] & humidity["нормально"] & wind["умеренный"], comfort["хорошо"]),
        ctrl.Rule(temperature["комфортно"] & (humidity["влажно"] | wind["сильный"]),    comfort["средне"]),

        ctrl.Rule(temperature["прохладно"] & wind["слабый"],    comfort["хорошо"]),
        ctrl.Rule(temperature["прохладно"] & wind["умеренный"], comfort["средне"]),
        ctrl.Rule(temperature["прохладно"] & wind["сильный"],   comfort["плохо"]),

        ctrl.Rule(temperature["холодно"] & wind["слабый"],                        comfort["средне"]),
        ctrl.Rule(temperature["холодно"] & (wind["умеренный"] | wind["сильный"]), comfort["плохо"]),

        ctrl.Rule(temperature["жарко"] & humidity["сухо"] & (wind["слабый"] | wind["умеренный"]), comfort["средне"]),
        ctrl.Rule(temperature["жарко"] & (humidity["влажно"] | wind["сильный"]), comfort["плохо"]),
    ]

    # ControlSystem собирает правила в систему, Simulation — движок расчёта
    return ctrl.ControlSystemSimulation(ctrl.ControlSystem(rules)), \
           (temperature, humidity, wind, comfort)


def comfort_index(temp, hum, wind_speed, temp_norm):
    """Считает индекс комфорта 0..100 для заданных условий."""
    sim, _ = build_system(temp_norm)
    sim.input["temperature"] = temp
    sim.input["humidity"] = hum
    sim.input["wind"] = wind_speed
    sim.compute()  # фаззификация -> правила -> агрегация -> дефаззификация
    return round(float(sim.output["comfort"]), 1)
