# config/stack_config.py

# Project descriptors
PROJECT_NAME = "plantpilot"
NETWORK_NAME = f"{PROJECT_NAME}-net"

# Flask server
FLASK_IMAGE = f"{PROJECT_NAME}_flask-server"
FLASK_CONTAINER_NAME = "flask-server"
FLASK_METRICS_PATH = "/metrics"

# MariaDB
MARIADB_IMAGE = "mariadb:11"
MARIADB_CONTAINER_NAME = "mariadb"
MARIADB_DATA_VOLUME = f"{PROJECT_NAME}_mariadb_data"

# Database init scripts
DATABASE_INIT_DIR = "./database/init"
DATABASE_INIT_ENABLED = False

# Mosquitto broker
MQTT_IMAGE = "eclipse-mosquitto:2"
MQTT_CONTAINER_NAME = "mqtt-broker"
MQTT_CONFIG_DIR = "./mosquitto/config"
MQTT_DATA_VOLUME = f"{PROJECT_NAME}_mqtt_data"
MQTT_LOG_VOLUME = f"{PROJECT_NAME}_mqtt_log"

# Prometheus
PROMETHEUS_IMAGE = "prom/prometheus:latest"
PROMETHEUS_CONTAINER_NAME = "prometheus"
PROMETHEUS_DATA_VOLUME = f"{PROJECT_NAME}_prometheus_data"
PROMETHEUS_CONFIG_MOUNT_PATH = "/etc/prometheus/prometheus.yml"

# Optional host metrics target
HOST_METRICS_PORT = None

# Grafana
GRAFANA_IMAGE = "grafana/grafana:latest"
GRAFANA_CONTAINER_NAME = "grafana"
GRAFANA_DATA_VOLUME = f"{PROJECT_NAME}_grafana_data"