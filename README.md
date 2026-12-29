# GoIT Data Science — домашнє завдання 03 Oleksiy Bakun

Python + PyMongo (CRUD), скрапінг сайту Quotes to Scrape та імпорт у MongoDB Atlas.

## Структура проєкту

| Файл | Призначення |
|---|---|
| `main.py` | Завдання 1: консольне меню CRUD для котів |
| `db.py` | Спільна функція підключення до MongoDB |
| `scraper.py` | Завдання 2: скрапінг усіх сторінок цитат і сторінок авторів |
| `import_data.py` | Імпорт даних із JSON у MongoDB Atlas |
| `requirements.txt` | Залежності |
| `tests/test_homework.py` | Модульні тести |
| `authors.json` | Генерується скрапером |
| `qoutes.json` | Генерується скрапером; назва за вимогами ДЗ |

## 1. Встановлення

Відкрийте PowerShell у папці проєкту.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Далі використовуйте Python із віртуального середовища:

` .\.venv\Scripts\python.exe `

## 2. Завдання 1 — CRUD

### Варіант A: локальний MongoDB через Docker

Запустіть Docker Desktop, після чого виконайте:

```powershell
docker run --name goit-mongo -d -p 127.0.0.1:27017:27017 -v goit-mongo-data:/data/db mongo:8
```

Якщо контейнер уже створено і зупинено, виконайте `docker start goit-mongo`.

Скрипт підключається до `mongodb://localhost:27017/`, якщо не встановлено змінної `MONGODB_URI`. Якщо перед цим ви працювали з Atlas, можна прибрати змінну лише в цьому вікні PowerShell:

```powershell
Remove-Item Env:MONGODB_URI -ErrorAction SilentlyContinue
```

### Варіант B: MongoDB Atlas

Підготуйте кластер і встановіть рядок підключення, як описано у розділі 4.

### Запуск

```powershell
.\.venv\Scripts\python.exe main.py --seed
```

Параметр `--seed` додає початковий запис, якщо кота barsik ще немає. Без параметра скрипт запускає меню без додавання прикладу.

База даних: `cats_db`; колекція: `cats`. При першому запуску створюється колекція із JSON Schema-валідатором та унікальним індексом за іменем.

Приклад документа в MongoDB:

```javascript
{
    "_id": ObjectId("60d24b783733b1ae668d4a77"),
    "name": "barsik",
    "age": 3,
    "features": ["ходить в капці", "дає себе гладити", "рудий"]
}
```

Фактичний `_id` створюється автоматично. Імена нормалізуються до нижнього регістру, кожне ім'я унікальне.

| Пункт меню | CRUD-операція | Метод PyMongo |
|---|---|---|
| 1 — Додати кота | Create | insert_one |
| 2 — Усі коти | Read | find |
| 3 — Знайти кота | Read | find_one |
| 4 — Оновити вік | Update | update_one + $set |
| 5 — Додати характеристику | Update | update_one + $addToSet |
| 6 — Видалити кота | Delete | delete_one |
| 7 — Видалити всіх котів | Delete | delete_many |

Операція видалення всіх записів потребує підтвердження `ТАК`. Використовуйте її тільки на тестовій колекції.

Для перевірки: покажіть усіх котів (2), знайдіть barsik (3), змініть його вік (4), додайте характеристику (5), перегляньте результат, створіть другого кота (1), видаліть його (6). За потреби перевірте видалення всіх записів (7) та повторно запустіть із `--seed`.

## 3. Завдання 2 — скрапінг

```powershell
.\.venv\Scripts\python.exe scraper.py
```

Скрипт використовує Requests та BeautifulSoup, переходить за посиланням Next до останньої сторінки, зчитує цитати й теги, завантажує сторінку кожного унікального автора один раз. Після успішного завершення створює в папці проєкту:

- `qoutes.json`: масив об'єктів із полями `tags`, `author`, `quote`.
- `authors.json`: масив об'єктів із полями `fullname`, `born_date`, `born_location`, `description`.

Файли записуються у UTF-8. У разі помилки HTTP, тайм-ауту або відсутності необхідного HTML-елемента скрипт повертає код 1 і повідомлення про помилку. Повторний запуск замінює файли.

Перевірка

```powershell
(Get-Content -Raw qoutes.json | ConvertFrom-Json).Count
(Get-Content -Raw authors.json | ConvertFrom-Json).Count
```

## 4. MongoDB Atlas — імпорт

1. Увійдіть у [MongoDB Atlas](https://www.mongodb.com/atlas/database) та створіть проєкт і кластер (наприклад, безкоштовний, якщо доступний).
2. Створіть користувача бази даних із правами читання та запису для потрібних баз.
3. У налаштуваннях Network Access дозвольте доступ із вашої поточної публічної IP-адреси. Не відкривайте доступ усім IP-адресам (`0.0.0.0/0`).
4. У кластері оберіть Connect, потім Drivers, та скопіюйте URI для Python. Замініть placeholders на дані користувача бази. Якщо пароль містить спеціальні символи, кодуйте їх відповідно до формату URI.
5. У цьому ж вікні PowerShell встановіть рядок підключення (приклад із placeholders):

```powershell
$env:MONGODB_URI = 'mongodb+srv://USERNAME:PASSWORD@YOUR-CLUSTER.mongodb.net/?retryWrites=true&w=majority'
```

Не додавайте справжній пароль або URI до коду, GitHub чи ZIP.

6. Після виконання скрапінгу запустіть імпорт:

```powershell
.\.venv\Scripts\python.exe import_data.py
```

Скрипт створює базу `quotes_db` та колекції `authors` і `qoutes`. Перевіряє структуру JSON та відповідність імен авторів. Для запобігання дублюванню застосовує унікальні індекси, `bulk_write` та `upsert=True`. Повторний запуск оновлює наявні документи, не видаляючи сторонніх записів.

У Atlas відкрийте перегляд колекцій (Browse Collections / Data Explorer), перевірте наявність `quotes_db.authors` та `quotes_db.qoutes` і кількість документів. - Див Screenshot*.png