# Dockerfile dla aplikacji Django bb_tech
FROM python:3.13-slim

# Ustaw zmienne środowiskowe
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Ustaw katalog roboczy
WORKDIR /app

# Zainstaluj zależności systemowe
RUN apt-get update && apt-get install -y \
    postgresql-client \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Skopiuj requirements i zainstaluj zależności Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Skopiuj kod aplikacji
COPY . .

# Stwórz katalog dla plików statycznych i media
RUN mkdir -p /app/staticfiles /app/media

# Ustaw uprawnienia
RUN chmod +x /app/entrypoint.sh || true

# Uruchom skrypt entrypoint
ENTRYPOINT ["/app/entrypoint.sh"]

# Domyślna komenda
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "3", "bb_tech.wsgi:application"]
