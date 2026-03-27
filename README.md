# Warehouse NFC Backend

Базовий FastAPI бекенд для системи складського обліку товарів з NFC-мітками.

## Запуск локально

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

## Запуск через Docker

```bash
docker compose up --build
```

## Тести

```bash
pytest
```

## Demo user

За замовчуванням у `local` і `docker` середовищі застосунок може автоматично створити demo-користувача:

- email: `demo@example.com`
- password: `demo123`

Це керується env-змінними `SEED_DEMO_USER`, `DEMO_USER_EMAIL`, `DEMO_USER_PASSWORD`.

## Структура

```text
.
├── alembic
│   ├── env.py
│   └── versions
│       └── 0001_baseline.py
├── app
│   ├── api
│   │   ├── router.py
│   │   └── v1
│   │       └── endpoints
│   │           └── health.py
│   ├── core
│   │   └── config.py
│   ├── db
│   │   └── session.py
│   ├── models
│   │   ├── inventory_event.py
│   │   ├── nfc_tag.py
│   │   ├── product.py
│   │   ├── tag_usage.py
│   │   └── user.py
│   ├── schemas
│   │   ├── auth.py
│   │   └── user.py
│   └── services
│       ├── inventory.py
│       └── users.py
│   └── main.py
├── tests
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_inventory_models.py
│   ├── test_inventory_services.py
│   ├── test_migrations.py
│   └── test_health.py
├── alembic.ini
├── .env.example
├── docker-compose.yml
├── Dockerfile
└── pyproject.toml
```

### Чому структура саме така

- `app/api` ізолює HTTP-рівень: роутери та версіонування API.
- `app/core` зберігає конфігурацію та інші загальні налаштування застосунку.
- `app/db` відповідає за підключення до PostgreSQL і роботу із сесіями.
- `app/models` містить ORM-моделі, а `app/schemas` - API-схеми, щоб не змішувати базу й HTTP-контракти.
- `app/services` тримає доменну логіку на кшталт автентифікації та руху товарів по NFC-мітках.
- `alembic` містить версіоновані міграції, тому схема БД не залежить від автогенерації на старті застосунку.
- `tests` відокремлені від бізнес-коду, тому зручно нарощувати покриття.
- Docker-файли лежать у корені, бо це точка входу для локального запуску й CI.
