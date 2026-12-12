FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY services/shared /app/services/shared
RUN pip install -e /app/services/shared

COPY services/notification-service /app/services/notification-service
WORKDIR /app/services/notification-service
RUN pip install -e .

EXPOSE 8006


# Pas de droits root à l'exécution
RUN useradd --create-home --uid 10001 app && chown -R app /app
USER app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8006"]

