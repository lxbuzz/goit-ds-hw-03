"""Завдання 1:  CRUD для колекції котів."""

import argparse
from pprint import pprint

from db import connect_database


CAT_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["name", "age", "features"],
        "additionalProperties": False,
        "properties": {
            "_id": {"bsonType": "objectId"},
            "name": {"bsonType": "string", "minLength": 1},
            "age": {"bsonType": ["int", "long"], "minimum": 0},
            "features": {
                "bsonType": "array",
                "items": {"bsonType": "string", "minLength": 1},
            },
        },
    }
}


def init_collection(database):
    """Створює валідовану колекцію та унікальний індекс імен."""
    if "cats" not in database.list_collection_names():
        database.create_collection("cats", validator=CAT_SCHEMA)
    collection = database["cats"]
    collection.create_index("name", unique=True)
    return collection


def normalize_name(name):
    """Імена котів зберігаємо в нижньому регістрі."""
    name = name.strip().casefold()
    if not name:
        raise ValueError("Ім'я не може бути порожнім.")
    return name


def validate_age(age):
    """Вік — ціле невід'ємне число."""
    if type(age) is not int or not 0 <= age <= 9223372036854775807:
        raise ValueError("Вік має бути невід'ємним цілим числом.")
    return age


def validate_feature(feature):
    """Відхиляємо порожню характеристику."""
    feature = feature.strip()
    if not feature:
        raise ValueError("Характеристика не може бути порожньою.")
    return feature


def create_cat(collection, name, age, features):
    """Create: додає кота, MongoDB автоматично створює ObjectId."""
    document = {
        "name": normalize_name(name),
        "age": validate_age(age),
        "features": [validate_feature(feature) for feature in features],
    }
    return collection.insert_one(document)


def read_all(collection):
    """Read: повертає всі документи."""
    return list(collection.find().sort("name", 1))
    """print("Кількість записів:", collection.count_documents({}))
    return list(collection.find({}))"""


def read_by_name(collection, name):
    """Read: знаходить кота за ім'ям або повертає None."""
    return collection.find_one({"name": normalize_name(name)})


def update_age(collection, name, age):
    """Update: змінює вік, не торкаючись інших полів."""
    return collection.update_one(
        {"name": normalize_name(name)}, {"$set": {"age": validate_age(age)}}
    )


def add_feature(collection, name, feature):
    """Update: додає характеристику до масиву без дублювання."""
    return collection.update_one(
        {"name": normalize_name(name)},
        {"$addToSet": {"features": validate_feature(feature)}},
    )


def delete_by_name(collection, name):
    """Delete: видаляє один документ за ім'ям."""
    return collection.delete_one({"name": normalize_name(name)})


def delete_all(collection):
    """Delete: видаляє всі документи, залишаючи колекцію."""
    return collection.delete_many({})


def seed_example(collection):
    """Створює приклад із завдання, не перезаписуючи наявного кота."""
    return collection.update_one(
        {"name": "barsik"},
        {
            "$setOnInsert": {
                "name": "barsik",
                "age": 3,
                "features": ["ходить в капці", "дає себе гладити", "рудий"],
            }
        },
        upsert=True,
    )


MENU = """
=== База даних котів ===
1 — Додати кота
2 — Показати всіх котів
3 — Знайти кота за ім'ям
4 — Оновити вік кота
5 — Додати характеристику
6 — Видалити кота
7 — Видалити всіх котів
0 — Вихід
"""


def print_update_result(result):
    """Повідомляє, чи знайдено і змінено документ."""
    if result.matched_count == 0:
        print("Кота не знайдено.")
    elif result.modified_count == 0:
        print("Документ уже містить це значення.")
    else:
        print("Запис оновлено.")


def run_menu(collection):
    """Запускає меню та обробляє помилки введення і MongoDB."""
    from pymongo.errors import DuplicateKeyError, PyMongoError

    while True:
        print(MENU)
        try:
            choice = input("Оберіть дію: ").strip()

            if choice == "0":
                return

            if choice == "1":
                name = input("Ім'я: ")
                age = int(input("Вік: "))
                raw_features = input("Характеристики через кому: ")
                features = [part.strip() for part in raw_features.split(",") if part.strip()]
                result = create_cat(collection, name, age, features)
                print(f"Кота додано. ID: {result.inserted_id}")

            elif choice == "2":
                cats = read_all(collection)
                if not cats:
                    print("Колекція порожня.")
                for cat in cats:
                    pprint(cat, sort_dicts=False)

            elif choice == "3":
                cat = read_by_name(collection, input("Ім'я кота: "))
                if cat is None:
                    print("Кота не знайдено.")
                else:
                    pprint(cat, sort_dicts=False)

            elif choice == "4":
                name = input("Ім'я кота: ")
                age = int(input("Новий вік: "))
                print_update_result(update_age(collection, name, age))

            elif choice == "5":
                name = input("Ім'я кота: ")
                feature = input("Нова характеристика: ")
                print_update_result(add_feature(collection, name, feature))

            elif choice == "6":
                result = delete_by_name(collection, input("Ім'я кота: "))
                print("Кота видалено." if result.deleted_count else "Кота не знайдено.")

            elif choice == "7":
                if input("Видалити ВСІ записи? Введіть ТАК: ").strip() == "ТАК":
                    result = delete_all(collection)
                    print(f"Видалено записів: {result.deleted_count}")
                else:
                    print("Операцію скасовано.")

            else:
                print("Невідома команда.")
        except DuplicateKeyError:
            print("Кіт із таким ім'ям уже існує.")
        except PyMongoError as error:
            print(f"Помилка MongoDB: {type(error).__name__}. Перевірте підключення та права.")
        except ValueError as error:
            print(f"Некоректне введення: {error}")
        except (KeyboardInterrupt, EOFError):
            print("\nЗавершення роботи.")
            return


def main():
    from pymongo.errors import PyMongoError

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="store_true", help="Додати приклад barsik.")
    args = parser.parse_args()
    client = None
    try:
        client, database = connect_database("cats_db", default_local=True)
        collection = init_collection(database)
        if args.seed:
            seed_example(collection)
            print("Приклад barsik готовий.")
        run_menu(collection)
    except (PyMongoError, ValueError, RuntimeError) as error:
        print(f"Не вдалося підключитися або створити колекцію: {type(error).__name__}.")
        print("Перевірте MONGODB_URI, доступ до сервера та права користувача.")
        return 1
    finally:
        if client is not None:
            client.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
