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

COPY services/extraction-service /app/services/extraction-service
WORKDIR /app/services/extraction-service
RUN pip install -e .


# Pas de droits root à l'exécution
RUN useradd --create-home --uid 10001 app && chown -R app /app
USER app

CMD ["python", "-m", "app.main"]

