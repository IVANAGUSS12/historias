# syntax=docker/dockerfile:1
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
 && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

# Collect static at build time (Cloud Run)
ENV DJANGO_SETTINGS_MODULE=gestor_historias.settings
RUN python manage.py collectstatic --noinput || true

EXPOSE 8080
CMD gunicorn gestor_historias.wsgi:application --bind 0.0.0.0:${PORT:-8080} --workers 2 --threads 8 --timeout 120
