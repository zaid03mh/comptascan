FROM python:3.12-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libgl1 \
    libglib2.0-0 \
    tesseract-ocr \
    tesseract-ocr-fra \
    && rm -rf /var/lib/apt/lists/*

COPY services/shared /app/services/shared
RUN pip install -e /app/services/shared

COPY services/ocr-service /app/services/ocr-service
WORKDIR /app/services/ocr-service
RUN pip install -e .

CMD ["python", "-m", "app.main"]

