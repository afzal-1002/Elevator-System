FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends libjpeg62-turbo zlib1g \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml alembic.ini ./
COPY app ./app
COPY alembic ./alembic
COPY entrypoint.sh ./
RUN pip install --no-cache-dir . \
    && chmod +x entrypoint.sh

RUN mkdir -p /data/uploads

EXPOSE 8000

ENTRYPOINT ["./entrypoint.sh"]
