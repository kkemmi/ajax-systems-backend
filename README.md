# Ajax Systems: Back-End (Flask + Python + MySQL)

Лабораторна робота «Реалізація Back-End проекту». REST API для бази даних **«Ajax Systems»**
(система охорони об'єктів), спроєктованої в лабораторних №1 та №2: 11 таблиць, повний CRUD,
шарова архітектура **Controller → Service → DAO → MySQL** з DTO.

## Технології
Python 3.10+, Flask 3, PyMySQL (прямі SQL-запити), PyYAML (конфігурація `app.yml`), MySQL 8.

## Структура проєкту

```
ajax-systems-backend/
├── app.yml                     # налаштування сервера та підключення до MySQL
├── requirements.txt            # залежності
├── run.py                      # запуск додатку
├── sql/ajax_systems_lab2.sql   # скрипт створення БД + тестові дані (лаб. №2)
├── postman/AjaxSystems.postman_collection.json   # готова колекція запитів
├── tests/test_api.py           # автотест (необов'язковий, без MySQL)
└── app/
    ├── __init__.py             # create_app(): збірка додатку, обробка помилок
    ├── config.py               # читання app.yml
    ├── database.py             # підключення до MySQL (query_all / query_one / execute)
    ├── exceptions.py           # ValidationError (400), NotFoundError (404), ConflictError (409)
    ├── controller/             # WEB-шар: маршрути REST API
    │   ├── base.py             #   стандартні CRUD-маршрути (register_crud)
    │   └── entity_controllers.py  # 11 ресурсів + маршрути для зв'язків M:1 та M:M
    ├── service/                # БІЗНЕС-ЛОГІКА (по сервісу на таблицю)
    │   ├── base_service.py     #   CRUD + хуки before/after create/update/delete
    │   ├── event_notifier.py   #   розсилка сповіщень при події датчика
    │   └── user_service.py, object_service.py, zone_service.py, room_service.py,
    │       user_object_access_service.py, zone_access_service.py, device_service.py,
    │       device_setting_service.py, device_event_service.py,
    │       notification_setting_service.py, system_notification_service.py
    ├── dao/                    # ДОСТУП ДО БД (SQL)
    │   ├── base_dao.py         #   універсальні find_all / find_by_id / insert / update / delete
    │   └── entity_daos.py      #   DAO для кожної таблиці + специфічні JOIN-запити
    └── dto/                    # ОБ'ЄКТИ ПЕРЕДАЧІ ДАНИХ
        ├── base_dto.py         #   валідація вхідного JSON, серіалізація, CompositeDTO
        └── entities.py         #   DTO всіх таблиць та DTO для виводу зв'язків
```

## Архітектура: як проходить запит

```
Postman ──HTTP/JSON──► Controller ──► Service ──► DAO ──SQL──► MySQL
                          │              │          │
                          │              │          └─ рядки БД (словники)
                          │              └─ перевіряє бізнес-правила, перетворює рядки в DTO
                          └─ приймає/віддає JSON, код відповіді (200/201/204/4xx)
```

| Шар | Що робить | Чого НЕ робить |
|---|---|---|
| **Controller** | приймає HTTP, бере JSON, викликає сервіс, повертає DTO як JSON | не містить SQL і бізнес-правил |
| **Service** | перевіряє бізнес-правила (існування зв'язків, унікальність, межі значень), викликає DAO, повертає DTO | не знає про HTTP |
| **DAO** | виконує SQL (`SELECT/INSERT/UPDATE/DELETE`, `JOIN`) | не перевіряє правил |
| **DTO** | описує, які поля повертаються клієнту і які приймаються; валідує формат даних | |

Приклад `POST /api/devices`: контролер → `DeviceDTO.parse_request()` (формат: типи, enum, 0–100) →
`DeviceService.before_create()` (приміщення існує, серійний номер унікальний) → `DeviceDao.insert()` → `INSERT INTO devices ...` →
сервіс читає створений рядок і повертає `DeviceDTO` → контролер відповідає `201 Created` + JSON.

## Запуск

1. **Створіть базу даних.** У MySQL Workbench відкрийте `sql/ajax_systems_lab2.sql` і виконайте (⚡).
   З'явиться база `ajax_systems_lab2` з 11 таблицями та даними.
2. **Налаштуйте `app.yml`:** у розділі `datasource` вкажіть `user`, `password`, `database`, `host`, `port`.
3. **Встановіть залежності** (у папці проєкту):

   macOS / Linux:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```
   Windows (PowerShell):
   ```powershell
   py -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
4. **Запустіть:** `python run.py` (на macOS: `python3 run.py`, якщо `python` не знайдено).
5. **Перевірте:** відкрийте http://localhost:5000/ , має з'явитися `{"service": "Ajax Systems Back-End", "status": "OK", ...}`.

## Ресурси API (префікс `/api`)

Для кожного ресурсу діють стандартні маршрути:
`GET /ресурс` (список, фільтри `?поле=значення`), `GET /ресурс/{id}`, `POST /ресурс`, `PUT /ресурс/{id}` (або `PATCH`), `DELETE /ресурс/{id}`.

| Ресурс | Таблиця | Фільтри списку |
|---|---|---|
| `/users` | users | last_name, email |
| `/objects` | objects | owner_id |
| `/zones` | zones | object_id |
| `/rooms` | rooms | object_id, zone_id, room_type |
| `/user-object-access` | user_object_access (стикувальна M:M) | user_id, object_id |
| `/zone-access` | zone_access | access_id, zone_id, access_level |
| `/devices` | devices | room_id, device_type, status |
| `/device-settings` | device_settings | device_id |
| `/device-events` | device_events | device_id, event_type |
| `/notification-settings` | notification_settings | user_id, object_id, event_type, channel |
| `/system-notifications` | system_notifications | user_id, object_id, channel, is_read |

### Вивід зв'язків

| Тип | Запит | Результат |
|---|---|---|
| M:1 | `GET /api/objects/with-zones` | для кожного об'єкта його зони |
| M:1 | `GET /api/zones/with-rooms` | для кожної зони її приміщення |
| M:1 | `GET /api/objects/{id}/details` | об'єкт + зони + приміщення |
| M:1 | `GET /api/objects/{id}/zones`, `/rooms` | зони / приміщення об'єкта |
| M:1 | `GET /api/zones/{id}/rooms` | приміщення зони |
| M:1 | `GET /api/rooms/{id}/devices` | датчики приміщення |
| M:1 | `GET /api/devices/{id}/settings`, `/events` | налаштування / події датчика |
| M:1 | `GET /api/users/{id}/notifications[?unread=true]` | сповіщення користувача |
| M:M | `GET /api/users/with-objects` | для кожного користувача всі його об'єкти |
| M:M | `GET /api/objects/with-users` | для кожного об'єкта всі його користувачі |
| M:M | `GET /api/users/{id}/objects`, `GET /api/objects/{id}/users` | те саме для одного запису |
| M:M | `GET /api/zones/{id}/users`, `GET /api/users/{id}/zones` | користувачі зони / зони користувача з рівнями доступу |

Додатково: `POST /api/system-notifications/{id}/read` позначає сповіщення прочитаним.

## Бізнес-правила (шар Service)

- **users:** пароль зберігається лише як хеш і ніколи не повертається; перевірка email; унікальні email і телефон; не можна видалити власника об'єктів.
- **objects:** власник автоматично отримує доступ до свого об'єкта; не можна видалити об'єкт, у якому є датчики.
- **rooms:** зона має належати тому ж об'єкту; не можна видалити приміщення з датчиками.
- **user-object-access:** доступ не можна видати двічі; не можна відкликати доступ власника.
- **zone-access:** зона має належати об'єкту, до якого виданий доступ.
- **devices:** заряд 0–100, унікальний серійний номер; коли заряд падає до 15% або нижче, автоматично створюється подія `low_battery`.
- **device-events:** нова подія створює записи в `system_notifications` для всіх користувачів, у яких увімкнене відповідне налаштування сповіщень.
- **notification-settings, system-notifications:** користувач має мати доступ до об'єкта.

## Тестування в Postman

1. Postman → **Import** → оберіть `postman/AjaxSystems.postman_collection.json`.
2. Змінна колекції `base_url` = `http://localhost:5000` (змінюється на вкладці Variables).
3. Запускайте запити по черзі або всю колекцію: **Run collection** (всі 86 запитів мають пройти зелено).
   `POST`-запити зберігають id створеного запису у змінну, `PUT`/`DELETE` його використовують, тому тестові дані прибираються самі.
4. Папки колекції: 1–11 — по таблицях (вивід, вставка, оновлення, видалення + зв'язки M:1 і M:M), 12 — негативні тести (400/404/409).

Помилки повертаються у форматі `{"error": "...", "status": 409}`.

## Автотест (необов'язково)

```bash
python -m unittest discover -s tests -v
```
Тест не потребує MySQL (використовує SQLite у пам'яті) і перевіряє CRUD, бізнес-правила та зв'язки.

## GitHub

```bash
git init
git add .
git commit -m "Ajax Systems back-end: Flask + MySQL (Controller/Service/DAO/DTO)"
git branch -M main
git remote add origin https://github.com/<ваш-логін>/ajax-systems-backend.git
git push -u origin main
```
Спочатку створіть порожній репозиторій на github.com (**New repository**, без README). **Не публікуйте реальний пароль:** перед `git add` у `app.yml` має стояти `YOUR_PASSWORD`.

## Типові помилки

| Повідомлення | Причина / що робити |
|---|---|
| `Немає підключення до MySQL` (503) | Не запущений MySQL, неправильні `host/port/user/password/database` у `app.yml` |
| `Access denied for user` | Неправильний пароль у `app.yml` |
| `Unknown database 'ajax_systems_lab2'` | Не виконано `sql/ajax_systems_lab2.sql` |
| `'cryptography' package is required` | Не встановлені залежності: `pip install -r requirements.txt` |
| `Address already in use` | Порт 5000 зайнятий (на macOS часто AirPlay): змініть `port` в `app.yml` на 5001 |
