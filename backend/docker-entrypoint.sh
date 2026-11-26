#!/bin/sh
set -e

# Wait for PostgreSQL (compose also gates on a healthcheck; this covers manual runs).
python - <<'PY'
import os, sys, time
import psycopg
for _ in range(60):
    try:
        psycopg.connect(
            dbname=os.environ.get("DB_NAME", "landtrack"), user=os.environ.get("DB_USER", "landtrack"),
            password=os.environ.get("DB_PASSWORD", ""), host=os.environ.get("DB_HOST", "db"),
            port=os.environ.get("DB_PORT", "5432"), connect_timeout=3,
        ).close()
        sys.exit(0)
    except Exception as exc:
        print("Waiting for database...", exc, flush=True)
        time.sleep(2)
sys.exit("Database never became available")
PY

python manage.py migrate --noinput
python manage.py setup_groups
python manage.py collectstatic --noinput -v 0

if [ "${SEED_DEMO_DATA:-true}" = "true" ]; then
    python manage.py seed_demo_data
fi

exec "$@"
