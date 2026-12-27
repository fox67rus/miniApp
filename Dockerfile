FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml README.md ./
COPY app ./app
COPY alembic ./alembic
COPY alembic.ini ./
COPY docker/entrypoint-api.sh /entrypoint-api.sh

RUN pip install --no-cache-dir . \
    && chmod +x /entrypoint-api.sh

EXPOSE 8000

CMD ["/entrypoint-api.sh"]
