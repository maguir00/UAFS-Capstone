#!/usr/bin/env bash
# Setup for openSUSE Tumbleweed
# - Installs Docker + Docker Compose
# - Installs Python3 + pip + PyYAML
# - Creates default .env and config files if missing
# - Runs docker/make_yaml.py
# - Starts containers:
#     flask-server, mariadb, mqtt-broker, prometheus, grafana

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

need_cmd() { command -v "$1" >/dev/null 2>&1; }

require_root_or_sudo() {
    if [ "$EUID" -ne 0 ]; then
        if ! need_cmd sudo; then
            echo "This script needs root or sudo." >&2
            exit 1
        fi
    fi
}

run_root() {
    if [ "$EUID" -ne 0 ]; then
        sudo "$@"
    else
        "$@"
    fi
}

if ! need_cmd zypper; then
    echo "This script is for openSUSE (zypper). Aborting." >&2
    exit 1
fi

require_root_or_sudo
echo "Detected openSUSE system."

# ---------- Docker ----------
if need_cmd docker; then
    echo "Docker already installed: $(docker --version)"
else
    echo "Installing Docker..."
    run_root zypper --non-interactive refresh
    run_root zypper --non-interactive install docker docker-compose
    run_root systemctl enable docker
    run_root systemctl start docker
fi

COMPOSE_CMD=""
if docker compose version >/dev/null 2>&1; then
    COMPOSE_CMD="docker compose"
elif need_cmd docker-compose; then
    COMPOSE_CMD="docker-compose"
else
    echo "Installing docker-compose..."
    run_root zypper --non-interactive install docker-compose
    COMPOSE_CMD="docker-compose"
fi

DOCKER_USER="${SUDO_USER:-$USER}"
if getent group docker >/dev/null 2>&1; then
    if id -nG "$DOCKER_USER" | grep -qw docker; then
        echo "User '$DOCKER_USER' is already in docker group."
    else
        echo "Adding '$DOCKER_USER' to docker group..."
        run_root usermod -aG docker "$DOCKER_USER"
        echo "Log out and back in for docker group changes to take effect."
    fi
else
    run_root groupadd docker || true
    run_root usermod -aG docker "$DOCKER_USER"
    echo "Added '$DOCKER_USER' to docker group. Log out and back in."
fi

# ---------- Python ----------
if ! need_cmd python3; then
    run_root zypper --non-interactive install python3
fi

if ! need_cmd pip3; then
    run_root zypper --non-interactive install python3-pip
fi

if ! python3 -c "import yaml" >/dev/null 2>&1; then
    run_root zypper --non-interactive install python3-PyYAML || run_root python3 -m pip install PyYAML
fi

# ---------- Required dirs ----------
mkdir -p ./database/init
mkdir -p ./mosquitto/config
mkdir -p ./mosquitto/data
mkdir -p ./mosquitto/log

# ---------- Mosquitto config ----------
if [ ! -f "./mosquitto/config/mosquitto.conf" ]; then
    cat > ./mosquitto/config/mosquitto.conf <<'EOF'
listener 1883
allow_anonymous true
persistence true
persistence_location /mosquitto/data/
log_dest stdout
EOF
    echo "Created default Mosquitto config at ./mosquitto/config/mosquitto.conf"
fi

# ---------- .env ----------
if [ ! -f ".env" ]; then
    cat > .env <<'EOF'
# OpenAI
OPENAI_API_KEY=sk-your-openai-key-here

# Flask
FLASK_ENV=production
FLASK_HOST_PORT=5000
FLASK_CONTAINER_PORT=5000

# MariaDB
MARIADB_HOST_PORT=3306
MARIADB_CONTAINER_PORT=3306
DB_NAME=plantpilot
DB_USER=plantpilot
DB_PASSWORD=plantpilotpass
DB_ROOT_PASSWORD=rootpass

# MQTT
MQTT_HOST_PORT=1883
MQTT_CONTAINER_PORT=1883

# Prometheus
PROMETHEUS_PORT_HOST=9090
PROMETHEUS_PORT_CONTAINER=9090

# Grafana
GRAFANA_PORT_HOST=3000
GRAFANA_PORT_CONTAINER=3000
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin
GRAFANA_ANON_ENABLED=false
GRAFANA_ANON_ROLE=Viewer
GRAFANA_DOMAIN=localhost
GRAFANA_ROOT_URL=http://localhost:3000
GRAFANA_SERVE_FROM_SUBPATH=false
EOF
    echo "Created default .env file. Update it before use."
fi

# Export .env for yaml generator
set -a
source ./.env
set +a

# To remove all containers: run_root docker compose -f docker-compose.yml down
# To fully remove containers and wipe their data: run_root docker compose -f docker-compose.yml down -v

# Generate YAML
GENERATOR="./docker/make_yaml.py"
if [ ! -f "$GENERATOR" ]; then
    echo "ERROR: $GENERATOR not found."
    exit 1
fi

echo "Running Python generator..."
python3 "$GENERATOR"

COMPOSE_FILE="./docker-compose.yml"
PROM_FILE="./prometheus.yml"

if [ ! -f "$COMPOSE_FILE" ]; then
    echo "ERROR: $COMPOSE_FILE was not generated." >&2
    exit 1
fi

if [ ! -f "$PROM_FILE" ]; then
    echo "ERROR: $PROM_FILE was not generated." >&2
    exit 1
fi

# Gives permissions to containers
run_root chown -R 1883:1883 mosquitto
run_root chmod -R 777 mosquitto

# Start containers
echo "Starting containers..."
if [ "$COMPOSE_CMD" = "docker compose" ]; then
    run_root docker compose -f "$COMPOSE_FILE" up -d --build
else
    run_root docker-compose -f "$COMPOSE_FILE" up -d --build
fi

# creates DB in the mariadb container
echo "MariaDB init script:"
run_root chmod -R 777 ./database
./database/init/setup_db.sh

echo
run_root docker ps
echo
echo "Access services:"
echo "  Flask API:   http://localhost:5000"
echo "  Prometheus:  http://localhost:9090"
echo "  Grafana:     http://localhost:3000"
echo
echo "Setup complete."
echo "Log out and back in if you were added to the docker group."