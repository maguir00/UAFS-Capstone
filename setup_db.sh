#!/usr/bin/env bash

DB_NAME="smart_irrigation"
DB_USER="root"
SCHEMA_FILE="schema.sql"

echo "Creating database schema for ${DB_NAME}..."

if [ ! -f "$SCHEMA_FILE" ]; then
    echo "Error: $SCHEMA_FILE not found."
    exit 1
fi

mysql -u "$DB_USER" -p < "$SCHEMA_FILE"

if [ $? -eq 0 ]; then
    echo "Database setup completed successfully."
else
    echo "Database setup failed."
    exit 1
fi
