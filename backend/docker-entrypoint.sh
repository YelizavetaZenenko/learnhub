#!/bin/sh
# Запуск API: міграції бази, за потреби — демо-дані, потім сам застосунок.
set -e
alembic upgrade head
if [ "$SEED_DEMO" = "true" ]; then
  python -m app.seed
fi
exec "$@"
