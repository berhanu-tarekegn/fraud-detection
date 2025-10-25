#!/bin/bash
set -e

echo "Extracting database connection details from DATABASE_URL..."
# Extract host from DATABASE_URL
DB_HOST=$(echo $DATABASE_URL | sed -n 's/.*@\([^:]*\):.*/\1/p')
DB_PORT=$(echo $DATABASE_URL | sed -n 's/.*:\([0-9]*\)\/.*/\1/p')
DB_USER=$(echo $DATABASE_URL | sed -n 's/.*:\/\/\([^:]*\):.*/\1/p')

echo "Database Host: $DB_HOST"
echo "Database Port: $DB_PORT"
echo "Database User: $DB_USER"

echo "Waiting for PostgreSQL to be ready..."
MAX_RETRIES=30
RETRY_COUNT=0

while ! pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" > /dev/null 2>&1; do
  if [ $RETRY_COUNT -ge $MAX_RETRIES ]; then
    echo "WARNING: Could not connect to PostgreSQL after $MAX_RETRIES attempts."
    echo "Starting application without database connection..."
    break
  fi
  echo "Waiting for PostgreSQL connection to $DB_HOST:$DB_PORT... (attempt $((RETRY_COUNT + 1))/$MAX_RETRIES)"
  sleep 2
  RETRY_COUNT=$((RETRY_COUNT + 1))
done

if pg_isready -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" > /dev/null 2>&1; then
  echo "PostgreSQL is ready!"
  echo "Running database migrations..."
  alembic upgrade head
else
  echo "Skipping database migrations due to connection failure"
fi

echo "Starting application..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8000

