#!/usr/bin/env bash

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

ENV_FILE="../../.env"
SCHEMA_FILE="./schema.sql"
SEED_FILE="./seed.sql"
CONTAINER_NAME="mariadb"

if [ ! -f "$ENV_FILE" ]; then
    echo "ERROR: $ENV_FILE not found."
    exit 1
fi

if [ ! -f "$SCHEMA_FILE" ]; then
    echo "ERROR: $SCHEMA_FILE not found."
    exit 1
fi

if [ ! -f "$SEED_FILE" ]; then
    echo "ERROR: $SEED_FILE not found."
    exit 1
fi

# Load variables from .env
set -a
source "$ENV_FILE"
set +a

# Required environment variables
: "${DB_NAME:?DB_NAME is not set in .env}"
: "${DB_ROOT_PASSWORD:?DB_ROOT_PASSWORD is not set in .env}"

echo "Creating database schema for ${DB_NAME}..."

# Create database if it doesn't exist
sudo docker exec -i "$CONTAINER_NAME" \
    mariadb -u root -p"$DB_ROOT_PASSWORD" \
    -e "CREATE DATABASE IF NOT EXISTS \`$DB_NAME\`;"

# Load schema into the database
sudo docker exec -i "$CONTAINER_NAME" \
    mariadb -u root -p"$DB_ROOT_PASSWORD" "$DB_NAME" < "$SCHEMA_FILE"

# Load seed data into the database
sudo docker exec -i "$CONTAINER_NAME" \
    mariadb -u root -p"$DB_ROOT_PASSWORD" "$DB_NAME" < "$SEED_FILE"

echo "Database setup completed successfully."