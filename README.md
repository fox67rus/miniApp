# miniApp

Telegram Mini App Елены Павловой: калькулятор услуг и кабинет заявок.

Этот репозиторий содержит каркас Этапа 1: правила Cursor, Docker Compose (`postgres`, `api`, `bot`, `caddy`), модели PostgreSQL, миграции Alembic, идемпотентный seed каталога, `GET /health` и публичный `GET /api/calculator/config`.

Полный деплой на VPS с HTTPS через Caddy и Let's Encrypt относится к Этапу 5. На Этапе 1 Caddy работает как локальный HTTP-прокси без сертификата.

## Требования

- Docker и Docker Compose
- Python 3.12+ (для локальных тестов без контейнера)

## Быстрый запуск через Docker Compose

1. Скопируйте пример окружения и при необходимости поправьте плейсхолдеры. Реальные токены в git не кладите.

```bash
cp .env.example .env
```

2. Поднимите стек:

```bash
docker compose up -d
```

При старте контейнер `api` сам выполняет `alembic upgrade head` и `python -m app.db.seed`.

3. Проверьте API напрямую и через локальный Caddy:

```bash
curl -sS http://127.0.0.1:8000/health
curl -sS http://127.0.0.1:8000/api/calculator/config
curl -sS http://127.0.0.1/health
curl -sS http://127.0.0.1/api/calculator/config
```

Ожидаемый ответ `/health` при доступной PostgreSQL: `{"status":"ok"}`.

`GET /api/calculator/config` на Этапе 1 публичный и не требует заголовок `X-Telegram-Init-Data`.

## Локальные проверки без Docker

Нужна PostgreSQL 16 и переменная `DATABASE_URL`.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
alembic upgrade head
python -m app.db.seed
pytest
ruff check . && ruff format --check .
```

## Переменные окружения

Имена перечислены в `.env.example`: `BOT_TOKEN`, `ADMIN_TELEGRAM_IDS`, `WEBAPP_URL`, `INIT_DATA_MAX_AGE_SECONDS`, `DATABASE_URL`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `APP_HOST`, `APP_PORT`, `DOMAIN`, `LOG_LEVEL`.

Секреты храните только в локальном `.env`. Файл `.env` в git не коммитится.

## Что ещё не входит в Этап 1

- проверка `X-Telegram-Init-Data` и роли;
- API заявок;
- бот `aiogram 3` и уведомления;
- фронт Mini App;
- боевой HTTPS на VPS.
