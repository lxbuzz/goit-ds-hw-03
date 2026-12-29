"""Завдання 2: скрапінг усіх цитат та авторів у JSON."""

import argparse
import json
from pathlib import Path
from urllib.parse import quote, urljoin

BASE_URL = "https://quotes.toscrape.com/"
OUTPUT_DIR = Path(__file__).resolve().parent


def get_soup(session, url):
    """Завантажує HTML із тайм-аутом і перевіряє HTTP-статус."""
    from bs4 import BeautifulSoup

    response = session.get(url, timeout=20)
    response.raise_for_status()
    return BeautifulSoup(response.content, "html.parser")


def required_text(element, selector):
    """Зчитує обов'язкове текстове поле або повідомляє про зміну HTML."""
    selected = element.select_one(selector)
    if selected is None:
        raise ValueError(f"Відсутній елемент HTML: {selector}")
    return selected.get_text(strip=True)


def parse_quote_page(soup, page_url):
    """Повертає цитати з посиланнями на авторів та URL наступної сторінки."""
    records = []
    for item in soup.select("div.quote"):
        about = item.select_one("a[href*='/author/']")
        if about is None:
            raise ValueError("Не знайдено посилання на автора.")
        quote = {
            "tags": [tag.get_text(strip=True) for tag in item.select(".tags a.tag")],
            "author": required_text(item, ".author"),
            "quote": required_text(item, ".text"),
        }
        records.append((quote, urljoin(page_url, about["href"])))

    if not records:
        raise ValueError(f"Не знайдено цитат на сторінці {page_url}")

    next_link = soup.select_one("li.next a")
    next_url = urljoin(page_url, next_link["href"]) if next_link else None
    return records, next_url


def parse_author(soup):
    """Витягує чотири обов'язкові поля зі сторінки автора."""
    return {
        "fullname": required_text(soup, ".author-title"),
        "born_date": required_text(soup, ".author-born-date"),
        "born_location": required_text(soup, ".author-born-location"),
        "description": required_text(soup, ".author-description"),
    }


def scrape(session, start_url=BASE_URL):
    """Обходить пагінацію і завантажує сторінку кожного автора лише раз."""
    quotes = []
    authors_by_url = {}
    visited_pages = set()
    page_url = start_url

    while page_url:
        if page_url in visited_pages:
            raise ValueError(f"Виявлено цикл пагінації: {page_url}")
        visited_pages.add(page_url)
        soup = get_soup(session, page_url)
        records, next_url = parse_quote_page(soup, page_url)
        for quote, author_url in records:
            if author_url not in authors_by_url:
                authors_by_url[author_url] = parse_author(
                get_soup(session, author_url)
                )
            quote["author"] = authors_by_url[author_url]["fullname"]
            quotes.append(quote)
            
            '''if author_url not in authors_by_url:
                author = parse_author(get_soup(session, author_url))
                if author["fullname"] != quote["author"]:
                    raise ValueError(f"Ім'я автора не збігається: {author_url}")
                authors_by_url[author_url] = author
            quotes.append(quote)'''



            
        print(f"Сторінка {len(visited_pages)}: {len(records)} цитат.")
        page_url = next_url

    return quotes, list(authors_by_url.values())


def write_json(path, records):
    """Зберігає JSON у UTF-8, не перетворюючи Unicode на escape-послідовності."""
    temporary = path.with_suffix(".json.tmp")
    temporary.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def main():
    import requests

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR)
    args = parser.parse_args()
    try:
        with requests.Session() as session:
            session.headers["User-Agent"] = "GoIT-DataScience-Homework/1.0"
            quotes, authors = scrape(session)

        args.output_dir.mkdir(parents=True, exist_ok=True)
        # Написання qoutes — саме так, як вказано у завданні.
        write_json(args.output_dir / "qoutes.json", quotes)
        write_json(args.output_dir / "authors.json", authors)
        print(f"Готово: {len(quotes)} цитат, {len(authors)} авторів.")
    except (requests.RequestException, ValueError, OSError) as error:
        print(f"Скрапінг не виконано: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
