import logging  # логирование процесса выполнения (по заданию)
import sys      # для sys.exit при отсутствии ключа

import settings
import queries
import api_client
import parser
import storage

# лог пишется в консоль с указанием времени
logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("wolfram")


def main():
    """Главная функция: по очереди выполняет все запросы и сохраняет результаты."""
    cfg = settings.load_config()  # читаем настройки и ключ

    out_dir = storage.prepare_dir(cfg["output_dir"])  # папка output/
    log.info("Запросов к выполнению: %d", len(queries.ALL_QUERIES))

    summary_lines = []  # тексты ответов для итогового отчёта
    # enumerate(..., 1) — i = номер запроса, начиная с 1
    for i, (qtype, question) in enumerate(queries.ALL_QUERIES, start=1):
        log.info("--- Запрос %d/%d: %s", i, len(queries.ALL_QUERIES), qtype)

        result = api_client.ask(question, cfg)      # 1) спрашиваем API
        answer = parser.format_answer(result)       # 2) делаем читаемый текст
        storage.save_raw_json(result, out_dir, i)   # 3) сохраняем полный JSON

        block = f"Запрос №{i}\nТип: {qtype}\nЗапрос: {question}\nОтвет:\n{answer}"
        summary_lines.append(block)
        print("\n" + block + "\n")

    storage.append_summary(summary_lines, out_dir)  # итоговый summary.txt
    log.info("Готово. Результаты в папке %s", out_dir)


# Точка входа: main() запускается, только когда файл запущен напрямую
if __name__ == "__main__":
    main()
