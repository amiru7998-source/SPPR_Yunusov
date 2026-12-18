
REQUIRED_QUERIES = [
    ("Математический расчет", "integrate x^2 sin^3 x dx"),
    ("Фактологический запрос", "population of Russia 2024"),
    ("Химический расчет", "molar mass of H2SO4"),
    ("Физический расчет", "kinetic energy of 5kg object at 10m/s"),
    ("Географический запрос", "distance between Moscow and Saint Petersburg"),
    ("Финансовый запрос", "100 USD to RUB"),
    ("Временной запрос", "current time in Kazan"),
    ("Астрономический запрос", "distance to Mars"),
    ("Медицинский расчет", "body mass index 180cm 75kg"),
    ("Лингвистический запрос", "translate hello to Russian"),
]

# Свои 5 запросов 
CUSTOM_QUERIES = [
    ("Математика: решение уравнения", "solve x^3 - 6x^2 + 11x - 6 = 0"),
    ("Дата и календарь", "how many days since January 1 2000"),
    ("Химия: свойства элемента", "density of gold"),
    ("География: столица", "capital of Australia"),
    ("Инженерный расчет", "ohm's law 12 volts 4 ohms"),
]

# Общий список:
ALL_QUERIES = REQUIRED_QUERIES + CUSTOM_QUERIES
