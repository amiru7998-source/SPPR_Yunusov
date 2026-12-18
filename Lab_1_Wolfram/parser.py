def format_answer(queryresult):
    """Превращает JSON-ответ Wolfram в читаемую строку для консоли и отчёта."""
    if queryresult is None:  # None = ошибка сети/API (поймал api_client)
        return "НЕТ ОТВЕТА (ошибка запроса)"

    rows = []
    # Перебираем все блоки ответа; .get("pods", []) — чтобы не упасть, если блоков нет
    for pod in queryresult.get("pods", []):
        title = pod.get("title", "").strip()          # заголовок блока, например "Result"

        # Собираем весь текст из подблоков этого блока
        texts = []
        for sub in pod.get("subpods", []):
            plain = (sub.get("plaintext") or "").strip()  # текст ответа
            if plain:
                texts.append(plain)

        # Берём блок только если есть и заголовок, и текст
        if title and texts:
            rows.append(f"{title}: {chr(10).join(texts)}")

    if not rows:  # ни одного блока — Wolfram не нашёл ответа
        return "Wolfram Alpha не нашёл ответа на этот запрос."

    # Блоков бывает 10+, берём 5 первых (самые содержательные) и склеиваем в строку
    return "\n".join(rows[:5])
