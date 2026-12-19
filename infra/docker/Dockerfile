FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system appgroup \
    && useradd --system --gid appgroup --create-home appuser \
    && mkdir -p /app/storage/audio \
    && chown -R appuser:appgroup /app

COPY pyproject.toml README.md ./
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./

RUN pip install --upgrade pip \
    && pip install .

USER appuser

EXPOSE 8000

CMD ["uvicorn", "francais_platform.api.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
