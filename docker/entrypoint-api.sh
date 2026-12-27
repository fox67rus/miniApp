#!/bin/sh
set -eu

alembic upgrade head
python -m app.db.seed

exec uvicorn app.api.main:app --host "${APP_HOST:-0.0.0.0}" --port "${APP_PORT:-8000}"
