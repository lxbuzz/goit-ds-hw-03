"""Спільна функція підключення до MongoDB."""

import os


def connect_database(database_name, default_local=False):
    """Відкриває клієнт, перевіряє зв'язок і повертає базу даних."""
    from pymongo import MongoClient

    uri = os.environ.get("MONGODB_URI", "").strip()
    if not uri:
        if default_local:
            uri = "mongodb://localhost:27017/"
        else:
            raise RuntimeError("Встановіть змінну середовища MONGODB_URI.")
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
    except Exception:
        client.close()
        raise
    return client, client[database_name]
