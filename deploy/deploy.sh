#!/bin/sh
# Розгортання нової версії на сервері: ./deploy.sh <tag>
# Якщо після запуску /health/ready не відповідає — повертається попередній тег.
set -e
cd "$(dirname "$0")"
NEW_TAG="$1"
OLD_TAG="$(cat .current_tag 2>/dev/null || echo latest)"
COMPOSE="docker compose -f docker-compose.prod.yml"

echo "Розгортання $NEW_TAG (попередній: $OLD_TAG)"
TAG="$NEW_TAG" $COMPOSE pull api nginx worker
TAG="$NEW_TAG" $COMPOSE up -d --no-deps --wait api worker nginx

for i in $(seq 1 30); do
  if curl -fsS http://localhost/health/ready > /dev/null; then
    echo "$NEW_TAG" > .current_tag
    echo "Готово: $NEW_TAG"
    exit 0
  fi
  sleep 2
done

echo "Перевірка не пройшла — відкат на $OLD_TAG"
TAG="$OLD_TAG" $COMPOSE up -d --no-deps api worker nginx
exit 1
