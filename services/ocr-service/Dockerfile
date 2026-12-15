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
# PaddleOCR est optionnel (image bien plus lourde) ; sinon repli sur Tesseract
ARG INSTALL_PADDLEOCR=false
RUN if [ "$INSTALL_PADDLEOCR" = "true" ]; then pip install -e ".[paddle]"; else pip install -e .; fi

# Pas de droits root à l'exécution
RUN useradd --create-home --uid 10001 app && mkdir -p /data/factures && chown -R app /app /data
USER app

CMD ["python", "-m", "app.main"]

