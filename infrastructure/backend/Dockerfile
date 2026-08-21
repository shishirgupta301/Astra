# ============================================
# Django backend image
# Build context is the REPO ROOT (see docker-compose.yml):
#   docker build -f infrastructure/backend/Dockerfile -t boilerplate-backend .
# ============================================
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DJANGO_SETTINGS_MODULE=config.settings

WORKDIR /app

# Install dependencies first — cached layer as long as requirements.txt
# does not change.
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY backend/ .

# Entrypoint (strip Windows CRLF line endings defensively)
COPY infrastructure/backend/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN sed -i 's/\r$//' /usr/local/bin/entrypoint.sh \
    && chmod +x /usr/local/bin/entrypoint.sh

# Non-root runtime user.
# /staticfiles = STATIC_ROOT, /db = legacy sqlite dir created by settings.py.
RUN addgroup --system django \
    && adduser --system --ingroup django django \
    && mkdir -p /staticfiles /db \
    && chown -R django:django /app /staticfiles /db

USER django

EXPOSE 8000

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60", "--access-logfile", "-"]
