#!/bin/sh
set -e

echo ">> Applying database migrations..."
python manage.py migrate --noinput

echo ">> Ensuring cache table exists..."
python manage.py createcachetable

echo ">> Collecting static files..."
python manage.py collectstatic --noinput

echo ">> Ensuring default superuser exists..."
python manage.py create_default_superuser || true

case "$(echo "${SEED_DEMO_DATA:-}" | tr '[:upper:]' '[:lower:]')" in
  1|true|yes|on)
    echo ">> Seeding demo data..."
    python manage.py seed_demo_data || true
    ;;
esac

exec "$@"
