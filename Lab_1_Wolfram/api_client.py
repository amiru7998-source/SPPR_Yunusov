"""Клиент Wolfram Alpha API: отправка запроса и обработка ошибок сети."""
import logging
import requests 


def ask(question, cfg):
    """Отправляет запрос в Wolfram Alpha. Возвращает dict с ответом или None при ошибке."""
    log = logging.getLogger("wolfram")
    # Параметры GET-запроса: вопрос, наш ключ, формат ответа
    params = {"input": question, "appid": cfg["appid"], "output": "json"}

    try:
        log.info("HTTP GET %s | input=%r", cfg["base_url"], question)
        resp = requests.get(cfg["base_url"], params=params, timeout=cfg["timeout_sec"])
        resp.raise_for_status()  # бросит исключение при HTTP-ошибке (4xx/5xx)
        data = resp.json()       # текст ответа -> Python-словарь
    except requests.RequestException as exc:
        log.error("Сбой сети/API для запроса %r: %s", question, exc)
        return None
    except ValueError:
        log.error("Ответ не является JSON для запроса %r", question)
        return None

    result = data.get("queryresult", {})  # всё полезное лежит в "queryresult"
    if not result.get("success", False):  # success=false -> ответа в базе нет
        log.warning("Wolfram не смог ответить на запрос %r", question)
    return result
