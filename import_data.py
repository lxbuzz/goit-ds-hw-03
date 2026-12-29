"""Імпорт authors.json і qoutes.json у MongoDB Atlas без дублювання."""

import argparse
import json
from pathlib import Path

from db import connect_database

ROOT = Path(__file__).resolve().parent


def load_json(path, schema):
    """Завантажує непорожній масив документів та перевіряє типи полів."""
    records = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(records, list) or not records:
        raise ValueError(f"{path.name}: очікується непорожній JSON-масив.")

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict) or set(record) != set(schema):
            raise ValueError(f"{path.name}, запис {index}: неправильні поля.")
        for field, expected_type in schema.items():
            value = record[field]
            if not isinstance(value, expected_type):
                raise ValueError(f"{path.name}, запис {index}: неправильний тип {field}.")
            if expected_type is str and not value.strip():
                raise ValueError(f"{path.name}, запис {index}: порожнє поле {field}.")
        if "tags" in record and any(not isinstance(tag, str) or not tag.strip() for tag in record["tags"]):
            raise ValueError(f"{path.name}, запис {index}: неправильний список tags.")
    return records


def import_data(database, authors, quotes):
    """Створює індекси та імпортує/оновлює записи за допомогою upsert."""
    from pymongo import UpdateOne

    authors_col = database["authors"]
    quotes_col = database["qoutes"]
    authors_col.create_index("fullname", unique=True)
    quotes_col.create_index([("author", 1), ("quote", 1)], unique=True)

    author_operations = [
        UpdateOne({"fullname": author["fullname"]}, {"$set": author}, upsert=True)
        for author in authors
    ]
    quote_operations = [
        UpdateOne(
            {"author": quote["author"], "quote": quote["quote"]},
            {"$set": quote},
            upsert=True,
        )
        for quote in quotes
    ]

    authors_col.bulk_write(author_operations, ordered=False)
    quotes_col.bulk_write(quote_operations, ordered=False)

    print(f"Колекція authors: {authors_col.count_documents({})} документів.")
    print(f"Колекція qoutes: {quotes_col.count_documents({})} документів.")


def main():
    from pymongo.errors import PyMongoError

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT)
    parser.add_argument("--db", default="quotes_db", help="Назва бази MongoDB.")
    args = parser.parse_args()
    client = None
    try:
        authors = load_json(
            args.data_dir / "authors.json",
            {"fullname": str, "born_date": str, "born_location": str, "description": str},
        )
        quotes = load_json(
            args.data_dir / "qoutes.json",
            {"tags": list, "author": str, "quote": str},
        )

        author_names = {author["fullname"] for author in authors}
        if len(author_names) != len(authors):
            raise ValueError("У authors.json дублюються автори.")
        if any(quote["author"] not in author_names for quote in quotes):
            raise ValueError("Не для всіх цитат знайдено авторів.")

        client, database = connect_database(args.db)
        import_data(database, authors, quotes)
    except PyMongoError as error:
        print(f"Помилка MongoDB: {type(error).__name__}. Перевірте URI, IP-доступ і права.")
        return 1
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Помилка імпорту: {error}")
        return 1
    finally:
        if client is not None:
            client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
