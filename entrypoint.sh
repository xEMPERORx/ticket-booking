#!/bin/bash
set -e

echo "Running Database Migrations..."
# Run alembic migrations
alembic upgrade head

# If a command is passed (from docker-compose 'command'), run it
if [ -n "$1" ]; then
    exec "$@"
fi
