# Warehouse NFC Backend

Базовий FastAPI бекенд для системи складського обліку товарів з NFC-мітками.

## Запуск локально

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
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

## Структура

```text
.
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
│   │   └── user.py
│   ├── schemas
│   │   ├── auth.py
│   │   └── user.py
│   └── services
│       └── users.py
│   └── main.py
├── tests
│   ├── conftest.py
│   ├── test_auth.py
│   └── test_health.py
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
- `app/services` тримає просту бізнес-логіку на кшталт пошуку користувача й автентифікації.
- `tests` відокремлені від бізнес-коду, тому зручно нарощувати покриття.
- Docker-файли лежать у корені, бо це точка входу для локального запуску й CI.
