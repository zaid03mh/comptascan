FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_TRUSTED_HOST="pypi.org files.pythonhosted.org"

COPY services/shared /app/services/shared
RUN pip install -e /app/services/shared

COPY services/invoice-service /app/services/invoice-service
WORKDIR /app/services/invoice-service
RUN pip install -e .

EXPOSE 8003


# Pas de droits root à l'exécution
RUN useradd --create-home --uid 10001 app && chown -R app /app
USER app

CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8003"]

