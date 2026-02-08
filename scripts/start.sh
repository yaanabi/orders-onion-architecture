#!/usr/bin/env bash
set -e

attempts=20
until alembic upgrade head; do
  attempts=$((attempts - 1))
  if [ "$attempts" -le 0 ]; then
    echo "alembic upgrade failed after retries"
    exit 1
  fi
  echo "waiting for database... retrying"
  sleep 2
done

exec uvicorn app.main:app --host 0.0.0.0 --port 8000
