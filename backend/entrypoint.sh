#!/bin/sh
# Runs on every backend container start. Migrations are applied here rather
# than as a separate SSH step so the schema always matches the image that is
# actually running — a deploy cannot half-apply and leave the two out of sync.
set -e

echo "[entrypoint] Applying database migrations..."
alembic upgrade head

echo "[entrypoint] Migrations applied. Starting API..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
