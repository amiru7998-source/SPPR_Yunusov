import argparse          # разбор аргументов командной строки
import json              # сохранение/чтение JSON
import random            # случайный разброс задержки (анти-бан)
import re                # регулярки для разбора текста
import sys               # sys.exit
import time              # паузы между запросами
from pathlib import Path # пути к файлам

from bs4 import BeautifulSoup, Comment, NavigableString  # разбор HTML

# Адрес сервлета ФИПС: ?DB=<реестр>&DocNumber=<номер>&TypeFile=html
BASE_URL = "https://www1.fips.ru/registers-doc-view/fips_servlet"

# Реестры: тип патента (ИЗ/ПМ), человекочитаемое имя, код по умолчанию
REGISTRIES = {
    "RUPAT": {"type": "ИЗ", "name": "Изобретение", "default_code": "C1"},
    "RUPM":  {"type": "ПМ", "name": "Полезная модель", "default_code": "U1"},
}

# Регулярка даты в русском формате ДД.ММ.ГГГГ
DATE_RE = r"(\d{2}\.\d{2}\.\d{4})"


# --------------------------------------------------------------------------
# 1. Получение HTML (Selenium)
# --------------------------------------------------------------------------
def make_driver(visible: bool):
    """Создаёт Chrome-драйвер. visible=False -> headless (без окна)."""
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options

    opts = Options()
    if not visible:
        opts.add_argument("--headless=new")          # без окна браузера
    opts.add_argument("--window-size=1280,1600")
    opts.add_argument("--lang=ru-RU")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--no-sandbox")
    return webdriver.Chrome(options=opts)             # Selenium Manager сам найдёт драйвер


def build_url(registry: str, number: int) -> str:
    """Собирает URL страницы патента по реестру и номеру."""
    return f"{BASE_URL}?DB={registry}&DocNumber={number}&TypeFile=html"


def looks_like_captcha(html: str) -> bool:
    """Эвристика: похоже ли, что сайт показал капчу вместо патента."""
    low = html.lower()
    return "captcha" in low or "капч" in low or "вы не робот" in low or "я не робот" in low


def fetch_html(driver, url: str, visible: bool) -> str:
    """Открывает URL и возвращает HTML. При капче — просит пройти вручную (visible)."""
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait

    driver.get(url)
    try:
        # Ждём до 20 с, пока появится <body> (страница загрузилась)
        WebDriverWait(driver, 20).until(lambda d: d.find_element(By.TAG_NAME, "body"))
    except Exception:
        pass                                          # не критично, берём что есть
    html = driver.page_source
    if looks_like_captcha(html):
        if visible:
            # Даём человеку пройти капчу и нажать Enter
            input("Сайт показал капчу. Пройдите её в окне браузера и нажмите Enter здесь... ")
            html = driver.page_source
        else:
            raise RuntimeError("Капча. Запустите с флагом --visible и пройдите её вручную.")
    return html


# --------------------------------------------------------------------------
# 2. Вспомогательные функции разбора
# --------------------------------------------------------------------------
def to_iso(date_ru: str) -> str:
    """ДД.ММ.ГГГГ -> ГГГГ-ММ-ДД. Пусто -> ''."""
    m = re.fullmatch(DATE_RE, (date_ru or "").strip())
    if not m:
        return ""
    d, mth, y = m.group(1).split(".")
    return f"{y}-{mth}-{d}"


def norm(s: str) -> str:
    """Нормализация текста: неразрывный пробел -> обычный, схлопнуть пробелы, strip."""
    return re.sub(r"\s+", " ", (s or "").replace("\xa0", " ")).strip()


def page_lines(soup: BeautifulSoup) -> list:
    """Весь текст страницы как список непустых строк (script/style выкидываем)."""
    for t in soup(["script", "style", "noscript"]):
        t.decompose()                                  # удаляем служебные теги
    text = soup.get_text("\n")                        # текст с переводами строк
    lines = [norm(x) for x in text.split("\n")]
    return [x for x in lines if x]                    # только непустые


# Теги, которые считаем границами блоков (вставляем \n)
BLOCK_TAGS = {"p", "div", "br", "tr", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6", "td"}


def between_anchors(soup: BeautifulSoup, start_name: str, end_name: str) -> str:
    """Текст между якорями <a name=start> и <a name=end> (например DeStart..DeEnd)."""
    def find_anchor(name):
        # Якорь может быть как <a href=...>, <a name=...>, так и любым id=...
        return soup.find("a", href=name) or soup.find("a", attrs={"name": name}) or soup.find(id=name)

    start, end = find_anchor(start_name), find_anchor(end_name)
    if start is None:
        return ""
    parts = []
    for el in start.next_elements:                    # идём по DOM после стартового якоря
        if end is not None and el is end:             # дошли до конечного якоря -> стоп
            break
        if isinstance(el, NavigableString):
            if not isinstance(el, Comment):           # комментарии HTML пропускаем
                parts.append(str(el))
        elif el.name in BLOCK_TAGS:                   # на блочных тегах ставим перевод строки
            parts.append("\n")
    lines = [norm(x) for x in "".join(parts).split("\n")]
    return "\n".join(x for x in lines if x)


def first(pattern: str, text: str, flags=0, group=1, raw=False) -> str:
    """Первое совпадение regex. raw=True -> без нормализации, иначе norm()."""
    m = re.search(pattern, text, flags)
    if not m:
        return ""
    return m.group(group).strip() if raw else norm(m.group(group))


def split_people(block_lines: list) -> list:
    """Делит блок авторов/владельцев на отдельных людей/организаций."""
    joined = " ".join(block_lines)
    # Убираем заголовок вида "Автор(ы):" / "Патентообладатель(и):"
    joined = re.sub(
        r"^\s*(Автор\(ы\)|Авторы?|Патентообладатель\(и\)|Патентообладатели?)\s*:?\s*",
        "", joined, flags=re.I,
    )
    # Режем по ")( " или "; " — типичные разделители между ФИО/организациями
    chunks = re.split(r"(?<=\))\s*[,;]?\s+(?=[А-ЯЁA-Z])", joined)
    if len(chunks) == 1:
        chunks = [c for c in re.split(r"\s*;\s*", joined)]
    return [norm(c).strip(",; ") for c in chunks if norm(c).strip(",; ")]


# Код МПК: раздел+класс (A01B) + группа (1/00) + опционально версия (2020.01)
IPC_CODE = re.compile(r"([A-H]\d{2}[A-Z])\s*(\d{1,4}/\d{2,6})(?:\s*\((\d{4}\.\d{2})\))?")


def parse_classes(text: str) -> list:
    """Вытаскивает коды МПК/СПК в список dict {code, version}, без дублей."""
    out, seen = [], set()
    for sec, grp, ver in IPC_CODE.findall(text):
        code = f"{sec} {grp}"
        if code not in seen:
            seen.add(code)
            out.append({"code": code, "version": ver or ""})
    return out


# Заголовки разделов описания — по ним режем описание на секции
DESC_HEADINGS = [
    "ОБЛАСТЬ ТЕХНИКИ", "УРОВЕНЬ ТЕХНИКИ", "РАСКРЫТИЕ СУЩНОСТИ",
    "СУЩНОСТЬ ПОЛЕЗНОЙ МОДЕЛИ", "СУЩНОСТЬ ИЗОБРЕТЕНИЯ",
    "КРАТКОЕ ОПИСАНИЕ ЧЕРТЕЖЕЙ", "КРАТКОЕ ОПИСАНИЕ ФИГУР",
    "ОСУЩЕСТВЛЕНИЕ ПОЛЕЗНОЙ МОДЕЛИ", "ОСУЩЕСТВЛЕНИЕ ИЗОБРЕТЕНИЯ",
    "ПОДРОБНОЕ ОПИСАНИЕ", "ПРИМЕРЫ ОСУЩЕСТВЛЕНИЯ",
    "ПРОМЫШЛЕННАЯ ПРИМЕНИМОСТЬ", "ТЕХНИЧЕСКИЙ РЕЗУЛЬТАТ",
]


def split_description(text: str) -> list:
    """Режет описание на секции по заголовкам DESC_HEADINGS."""
    if not text:
        return []
    sections, cur_title, cur_buf, num = [], "", [], 0

    def flush():
        # Сохраняем накопленную секцию (если есть текст или заголовок)
        nonlocal num
        body = norm(" ".join(cur_buf))
        if body or cur_title:
            num += 1
            sections.append({"num": str(num), "title": cur_title or "Описание", "text": body})

    for line in text.split("\n"):
        up = line.upper().strip(" .:")
        # Если строка похожа на заголовок раздела (и не слишком длинная) -> новая секция
        if any(up.startswith(h) for h in DESC_HEADINGS) and len(line) < 80:
            flush()
            cur_title, cur_buf = line.strip(" .:").capitalize(), []
        else:
            cur_buf.append(line)                      # обычная строка -> в текущую секцию
    flush()                                           # сохранить последнюю секцию
    return sections


# --------------------------------------------------------------------------
# 3. Главная функция разбора одной страницы
# --------------------------------------------------------------------------
def parse_patent_html(html: str, number: int, registry: str):
    """Из HTML страницы патента собирает dict со всеми полями."""
    # Пустая/битая страница -> None (патент не найден)
    if "Не получена БД документа" in html or len(html) < 500:
        return None

    soup = BeautifulSoup(html, "lxml")
    # Быстрые якоря по id/name — если есть, берём текст оттуда
    title_tag = soup.find(id="B542")                  # (54) название
    abs_tag = soup.find(id="Abs")                     # (57) реферат
    anchor_desc = between_anchors(soup, "DeStart", "DeEnd")        # описание
    anchor_claims = between_anchors(soup, "ClStart", "ClEnd")      # формула
    anchor_abs = between_anchors(soup, "AbStart", "AbEnd")         # реферат (альтернатива)

    lines = page_lines(BeautifulSoup(html, "lxml"))   # весь текст строками
    text = "\n".join(lines)
    reg = REGISTRIES[registry]

    # --- Название: из id=B542 или после "(54)" ---
    title = norm(title_tag.get_text(" ")) if title_tag else first(r"\(54\)\s*(.+)", text)
    title = re.sub(r"^\(54\)\s*", "", title)

    # --- Реферат: id=Abs -> якорь AbStart -> regex после "(57)" ---
    abstract = norm(abs_tag.get_text(" ")) if abs_tag else norm(anchor_abs)
    if not abstract:
        abstract = first(r"\(57\)\s*(?:Реферат\s*:?)?\s*(.+?)(?=\n\(\d{2}\)|\Z)", text, re.S)
    abstract = re.sub(r"^\(57\)\s*(Реферат\s*:?)?\s*", "", abstract).strip()

    # --- Номер заявки: regex "Заявка: 123456" или <p>Заявка<a>...</a></p> ---
    app_number = first(r"(?:Заявка|Номер заявки)\s*:?\s*(\d{6,})", text)
    if not app_number:
        p = soup.find("p", string=re.compile("Заявка"))
        if p and p.find("a"):
            app_number = norm(p.find("a").get_text())

    # --- Даты: подача, регистрация, публикация, бюллетень ---
    app_date = (first(r"Дата подачи заявки\s*:?\s*" + DATE_RE, text)
                or first(r"Заявка\s*:?\s*\d{6,}\s*,?\s*" + DATE_RE, text))
    reg_date = first(r"Дата регистрации\s*:?\s*" + DATE_RE, text)
    if not reg_date:
        p = soup.find("p", string=re.compile("Дата регистрации"))
        if p and p.find("b"):
            reg_date = norm(p.find("b").get_text())

    pub_date = first(r"Опубликовано\s*:?\s*" + DATE_RE, text)
    pub_bull = first(r"Опубликовано\s*:?\s*" + DATE_RE + r"\s*,?\s*Бюл\.?\s*(?:№|N)?\s*(\d+)", text, group=2)

    # --- Статус и дата последнего изменения ---
    status = first(r"Статус\s*:?\s*([^\n(]+)", text)
    last_change = first(r"Дата последнего изменения статуса\s*:?\s*" + DATE_RE, text)

    # --- Блоки МПК и СПК (до следующего "(NN)" или раздела) ---
    ipc_block = first(r"(?:\(51\)\s*)?МПК\s*:?(.*?)(?=\nСПК|\n\(52\)|\n\(54\)|\Z)", text, re.S)
    cpc_block = first(r"(?:\(52\)\s*)?СПК\s*:?(.*?)(?=\n\(54\)|\n\(56\)|\n\(57\)|\Z)", text, re.S)

    # --- Авторы (72) и патентообладатели (73) ---
    inv_block = first(r"\(72\)\s*Автор\(ы\)\s*:?(.*?)(?=\n\(73\)|\n\(\d{2}\)|\Z)", text, re.S) \
        or first(r"Автор\(ы\)\s*:?(.*?)(?=\nПатентообладатель|\n\(73\)|\Z)", text, re.S)
    own_block = first(r"\(73\)\s*Патентообладатель\(и\)\s*:?(.*?)(?=\n\(\d{2}\)|\Z)", text, re.S) \
        or first(r"Патентообладатель\(и\)\s*:?(.*?)(?=\n\(\d{2}\)|\nАдрес|\Z)", text, re.S)

    # --- Адрес для переписки (98) ---
    correspondence = first(r"(?:\(98\)\s*)?Адрес для переписки\s*:?\s*(.+)", text)

    # --- Описание: из якоря DeStart..DeEnd, иначе regex ---
    description_text = anchor_desc
    if not description_text:
        description_text = first(
            r"ОПИСАНИЕ (?:ПОЛЕЗНОЙ МОДЕЛИ|ИЗОБРЕТЕНИЯ)[^\n]*\n(.*?)(?=\nФОРМУЛА|\nОТЧЕТ О ПОИСКЕ|\Z)",
            text, re.S, raw=True,
        )
    # --- Формула: из якоря ClStart..ClEnd, иначе regex ---
    claims = anchor_claims or first(
        r"ФОРМУЛА (?:ПОЛЕЗНОЙ МОДЕЛИ|ИЗОБРЕТЕНИЯ)\s*\n(.*?)(?=\nОТЧЕТ О ПОИСКЕ|\nОПИСАНИЕ|\Z)",
        text, re.S, raw=True,
    )
    # --- Отчёт о поиске: от "ОТЧЕТ О ПОИСКЕ" до конца ---
    search_report = first(r"(ОТЧ[ЕЁ]Т О ПОИСКЕ.*)", text, re.S)

    # --- Код документа (13): например C1/U1; если нет — из реестра ---
    code = first(r"\(13\)\s*([A-Z]\d)", text) or reg["default_code"]
    number_full = f"RU {number} {code}"

    # --- Итоговый dict (та же структура, что читает анализатор) ---
    return {
        "patent_id": str(number),
        "patent_type": reg["type"],                   # ИЗ / ПМ
        "patent_type_code": code,                     # C1 / U1
        "patent_number_full": number_full,            # "RU 240900 U1"
        "title": title,
        "status_info": {"status": status, "last_change": to_iso(last_change)},
        "application_details": {
            "application_number": app_number,
            "application_date": to_iso(app_date),
            "registration_date": to_iso(reg_date),
            "publication_date": to_iso(pub_date),
            "publication_bulletin_number": pub_bull,
        },
        "ipc": parse_classes(ipc_block),              # [{"code": "...", "version": "..."}]
        "cpc": parse_classes(cpc_block),
        "inventors": split_people(inv_block.split("\n")) if inv_block else [],
        "owners": split_people(own_block.split("\n")) if own_block else [],
        "correspondence_address": correspondence,
        "abstract": abstract,
        "claims": norm(re.sub(r"^ФОРМУЛА (?:ПОЛЕЗНОЙ МОДЕЛИ|ИЗОБРЕТЕНИЯ)\s*", "", claims)),
        "description_sections": split_description(description_text),  # разбито по заголовкам
        "search_report": norm(search_report),
        "url": build_url(registry, number),
    }


# --------------------------------------------------------------------------
# 4. Контроль качества
# --------------------------------------------------------------------------
def fill_report(patents: list) -> None:
    """Печатает, сколько патентов имеют заполненное поле (для проверки селекторов)."""
    if not patents:
        return
    n = len(patents)

    def cnt(fn):
        return sum(1 for p in patents if fn(p))

    # Для каждого поля — лямбда «поле непустое?»
    checks = {
        "title": lambda p: p["title"],
        "abstract": lambda p: p["abstract"],
        "inventors": lambda p: p["inventors"],
        "owners": lambda p: p["owners"],
        "ipc": lambda p: p["ipc"],
        "registration_date": lambda p: p["application_details"]["registration_date"],
        "application_date": lambda p: p["application_details"]["application_date"],
        "application_number": lambda p: p["application_details"]["application_number"],
        "publication_date": lambda p: p["application_details"]["publication_date"],
        "claims": lambda p: p["claims"],
        "description_sections": lambda p: p["description_sections"],
        "status": lambda p: p["status_info"]["status"],
    }
    print("\nЗаполненность полей (из {} патентов):".format(n))
    for name, fn in checks.items():
        c = cnt(fn)
        # Если заполнено <90% — предупреждаем: возможно, селектор устарел
        flag = "" if c >= 0.9 * n else "   <-- ПРОВЕРЬТЕ селектор / откройте html_cache"
        print(f"  {name:<22}{c:>6} / {n}{flag}")

    # Проверка: не попал ли заголовок "ОПИСАНИЕ" в авторов/владельцев
    bad = cnt(lambda p: any("ОПИСАНИЕ" in x.upper() for x in p["inventors"] + p["owners"]))
    if bad:
        print(f"  ВНИМАНИЕ: у {bad} патентов в авторах/владельцах попал заголовок страницы")


# --------------------------------------------------------------------------
# 5. main
# --------------------------------------------------------------------------
def main():
    # --- Аргументы командной строки ---
    ap = argparse.ArgumentParser(description="Сбор патентов ФИПС в JSON")
    ap.add_argument("--registry", choices=list(REGISTRIES), default="RUPM")  # RUPAT/RUPM
    ap.add_argument("--start", type=int, required=True)   # начальный номер
    ap.add_argument("--end", type=int, required=True)     # конечный номер
    ap.add_argument("--out", default=None)                # выходной JSON
    ap.add_argument("--delay", type=float, default=2.0)   # пауза между запросами, с
    ap.add_argument("--visible", action="store_true")     # показать окно браузера
    ap.add_argument("--offline", action="store_true")     # только из html_cache
    ap.add_argument("--debug", action="store_true")       # печать JSON каждого патента
    args = ap.parse_args()

    out_file = Path(args.out or f"{args.start}-{args.end}.json")
    cache_dir = Path("html_cache")                        # кэш HTML-страниц
    cache_dir.mkdir(exist_ok=True)

    # --- Догрузка: если выходной файл уже есть, читаем собранное ---
    done = {}
    if out_file.exists():
        try:
            done = {p["patent_id"]: p for p in json.loads(out_file.read_text(encoding="utf-8"))}
            print(f"Найден {out_file}, уже собрано {len(done)} патентов — продолжаю.")
        except Exception:
            pass

    # --- Драйвер: только если не offline ---
    driver = None if args.offline else make_driver(args.visible)
    missing = []                                          # номера, которые не удалось собрать
    total = args.end - args.start + 1
    t0 = time.time()

    try:
        for i, number in enumerate(range(args.start, args.end + 1), 1):
            # Уже собран — пропускаем (кроме offline, где хотим перечитать кэш)
            if str(number) in done and not args.offline:
                continue
            cache_file = cache_dir / f"{args.registry}_{number}.html"

            # --- Откуда берём HTML: кэш -> offline(missing) -> сеть ---
            if cache_file.exists():
                html = cache_file.read_text(encoding="utf-8")
            elif args.offline:
                missing.append(number)
                continue
            else:
                try:
                    html = fetch_html(driver, build_url(args.registry, number), args.visible)
                except Exception as e:
                    print(f"[{number}] ошибка загрузки: {e}")
                    missing.append(number)
                    continue
                cache_file.write_text(html, encoding="utf-8")   # кэшируем HTML
                time.sleep(args.delay * random.uniform(0.7, 1.3))  # пауза ±30%

            # --- Разбор HTML -> dict патента ---
            patent = parse_patent_html(html, number, args.registry)
            if patent is None:
                print(f"[{number}] данных нет")
                missing.append(number)
                continue
            done[patent["patent_id"]] = patent
            print(f"[{number}] ({i}/{total}) {patent['title'][:60]}")
            if args.debug:
                print(json.dumps(patent, ensure_ascii=False, indent=2)[:1800])

            # --- Промежуточное сохранение каждые 25 патентов ---
            if len(done) % 25 == 0:
                out_file.write_text(json.dumps(list(done.values()), ensure_ascii=False, indent=2), encoding="utf-8")
    finally:
        if driver:
            driver.quit()                                 # закрыть браузер в любом случае

    # --- Финальное сохранение: сортировка по номеру ---
    patents = sorted(done.values(), key=lambda p: int(p["patent_id"]))
    out_file.write_text(json.dumps(patents, ensure_ascii=False, indent=2), encoding="utf-8")
    if missing:
        # Список ненайденных/ошибочных номеров — в отдельный txt
        Path(out_file.stem + "_missing.txt").write_text("\n".join(map(str, missing)), encoding="utf-8")

    print(f"\nГотово: {len(patents)} патентов, не найдено/ошибок: {len(missing)}. Файл: {out_file}")
    print(f"Время: {(time.time() - t0) / 60:.1f} мин.")
    fill_report(patents)                                  # отчёт о заполненности


if __name__ == "__main__":
    sys.exit(main())                                      # код возврата из main