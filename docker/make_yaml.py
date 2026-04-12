#!/usr/bin/env python3
"""
Generate docker-compose.yml and prometheus.yml in the project root
from config/stack_config.py and environment variables loaded from .env / shell.

Secrets are validated at generation time, but are written to docker-compose.yml
as Compose variable references like ${OPENAI_API_KEY} instead of literal values.
"""

from pathlib import Path
import os
import sys
import yaml

THIS_FILE = Path(__file__).resolve()
DOCKER_DIR = THIS_FILE.parent
PROJECT_ROOT = DOCKER_DIR.parent
CONFIG_DIR = PROJECT_ROOT / "config"

if str(CONFIG_DIR) not in sys.path:
    sys.path.insert(0, str(CONFIG_DIR))

try:
    import stack_config as cfg
except ModuleNotFoundError as e:
    raise SystemExit(
        f"Could not import stack_config from {CONFIG_DIR}. "
        f"Make sure config/stack_config.py exists.\n"
        f"Original error: {e}"
    )


def cget(name, default):
    return getattr(cfg, name, default)


def getenv_required(name: str) -> str:
    value = os.getenv(name)
    if value is None or value == "":
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def getenv_default(name: str, default):
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value


def env_ref(name: str) -> str:
    """Return a literal Compose environment reference like ${NAME}."""
    return f"${{{name}}}"


def validate_required_env() -> None:
    """
    Validate required env vars exist, without writing their literal values
    into the generated docker-compose.yml.
    """
    required = [
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
        "DB_ROOT_PASSWORD",
        "GRAFANA_ADMIN_USER",
        "GRAFANA_ADMIN_PASSWORD",
        "OPENAI_API_KEY",
    ]
    for name in required:
        getenv_required(name)


def build_docker_compose() -> dict:
    network_name = cget("NETWORK_NAME", "project-net")

    # Validate required env vars exist
    validate_required_env()

    # Non-secret environment values
    flask_env = getenv_default("FLASK_ENV", "production")
    flask_host_port = int(getenv_default("FLASK_HOST_PORT", 5000))
    flask_container_port = int(getenv_default("FLASK_CONTAINER_PORT", 5000))

    mariadb_host_port = int(getenv_default("MARIADB_HOST_PORT", 3306))
    mariadb_container_port = int(getenv_default("MARIADB_CONTAINER_PORT", 3306))

    mqtt_host_port = int(getenv_default("MQTT_HOST_PORT", 1883))
    mqtt_container_port = int(getenv_default("MQTT_CONTAINER_PORT", 1883))

    prometheus_host_port = int(getenv_default("PROMETHEUS_PORT_HOST", 9090))
    prometheus_container_port = int(getenv_default("PROMETHEUS_PORT_CONTAINER", 9090))

    grafana_host_port = int(getenv_default("GRAFANA_PORT_HOST", 3000))
    grafana_container_port = int(getenv_default("GRAFANA_PORT_CONTAINER", 3000))
    grafana_anon_enabled = str(getenv_default("GRAFANA_ANON_ENABLED", "false")).lower()
    grafana_anon_role = getenv_default("GRAFANA_ANON_ROLE", "Viewer")
    grafana_domain = getenv_default("GRAFANA_DOMAIN", "localhost")
    grafana_root_url = getenv_default("GRAFANA_ROOT_URL", f"http://localhost:{grafana_host_port}")
    grafana_serve_from_subpath = str(getenv_default("GRAFANA_SERVE_FROM_SUBPATH", "false")).lower()

    # Config values
    flask_image = cget("FLASK_IMAGE", "flask-server:latest")
    flask_container_name = cget("FLASK_CONTAINER_NAME", "flask-server")

    mariadb_image = cget("MARIADB_IMAGE", "mariadb:11")
    mariadb_container_name = cget("MARIADB_CONTAINER_NAME", "mariadb")
    mariadb_data_volume = cget("MARIADB_DATA_VOLUME", "mariadb_data")

    mqtt_image = cget("MQTT_IMAGE", "eclipse-mosquitto:2")
    mqtt_container_name = cget("MQTT_CONTAINER_NAME", "mqtt-broker")
    mqtt_data_volume = cget("MQTT_DATA_VOLUME", "mqtt_data")
    mqtt_log_volume = cget("MQTT_LOG_VOLUME", "mqtt_log")

    prometheus_image = cget("PROMETHEUS_IMAGE", "prom/prometheus:latest")
    prometheus_container_name = cget("PROMETHEUS_CONTAINER_NAME", "prometheus")
    prometheus_data_volume = cget("PROMETHEUS_DATA_VOLUME", "prometheus_data")

    grafana_image = cget("GRAFANA_IMAGE", "grafana/grafana:latest")
    grafana_container_name = cget("GRAFANA_CONTAINER_NAME", "grafana")
    grafana_data_volume = cget("GRAFANA_DATA_VOLUME", "grafana_data")

    database_init_enabled = cget("DATABASE_INIT_ENABLED", False)

    # Paths relative to docker-compose.yml
    database_init_dir = "./database/init"
    prometheus_config_file = "./prometheus.yml"
    flask_build_context = "./backend"

    mariadb_volumes = [
        f"{mariadb_data_volume}:/var/lib/mysql",
    ]

    if database_init_enabled:
        mariadb_volumes.append(f"{database_init_dir}:/docker-entrypoint-initdb.d:ro")

    services = {
        "mqtt-broker": {
            "image": mqtt_image,
            "container_name": mqtt_container_name,
            "ports": [f"{mqtt_host_port}:{mqtt_container_port}"],
            "volumes": [
                "./mosquitto/config:/mosquitto/config:Z",
                "./mosquitto/config/mosquitto.conf:/mosquitto/config/mosquitto.conf:Z",
                f"{mqtt_data_volume}:/mosquitto/data",
                f"{mqtt_log_volume}:/mosquitto/log",
            ],
            "restart": "unless-stopped",
        },
        "mariadb": {
            "image": mariadb_image,
            "container_name": mariadb_container_name,
            # Remove this in production if DB should not be publicly reachable
            "ports": [f"{mariadb_host_port}:{mariadb_container_port}"],
            "environment": {
                "MARIADB_DATABASE": env_ref("DB_NAME"),
                "MARIADB_USER": env_ref("DB_USER"),
                "MARIADB_PASSWORD": env_ref("DB_PASSWORD"),
                "MARIADB_ROOT_PASSWORD": env_ref("DB_ROOT_PASSWORD"),
            },
            "volumes": mariadb_volumes,
            "healthcheck": {
                "test": [
                    "CMD-SHELL",
                    'mariadb-admin ping -h 127.0.0.1 -uroot -p"$$MARIADB_ROOT_PASSWORD" || exit 1'
                ],
                "interval": "10s",
                "timeout": "5s",
                "retries": 20,
                "start_period": "30s",
            },
            "restart": "unless-stopped",
        },
        "flask-server": {
            "image": flask_image,
            "build": {"context": flask_build_context},
            "container_name": flask_container_name,
            "ports": [f"{flask_host_port}:{flask_container_port}"],
            "environment": {
                "FLASK_ENV": flask_env,
                "FLASK_RUN_HOST": "0.0.0.0",
                "FLASK_RUN_PORT": str(flask_container_port),
                "MQTT_HOST": "mqtt-broker",
                "MQTT_PORT": str(mqtt_container_port),
                "DB_HOST": "mariadb",
                "DB_PORT": str(mariadb_container_port),
                "DB_NAME": env_ref("DB_NAME"),
                "DB_USER": env_ref("DB_USER"),
                "DB_PASSWORD": env_ref("DB_PASSWORD"),
                "OPENAI_API_KEY": env_ref("OPENAI_API_KEY"),
                "PROMETHEUS_MULTIPROC_DIR": "/tmp",
            },
            "depends_on": {
                "mariadb": {"condition": "service_healthy"},
                "mqtt-broker": {"condition": "service_started"},
            },
            "restart": "unless-stopped",
        },
        "prometheus": {
            "image": prometheus_image,
            "container_name": prometheus_container_name,
            # Remove this in production if Prometheus should not be public
            "ports": [f"{prometheus_host_port}:{prometheus_container_port}"],
            "command": [
                "--config.file=/etc/prometheus/prometheus.yml",
                "--storage.tsdb.path=/prometheus",
                "--web.enable-lifecycle",
            ],
            "volumes": [
                f"{prometheus_config_file}:/etc/prometheus/prometheus.yml:Z",
                f"{prometheus_data_volume}:/prometheus",
            ],
            "depends_on": {
                "flask-server": {"condition": "service_started"},
            },
            "extra_hosts": {
                "host.docker.internal": "host-gateway"
            },
            "restart": "unless-stopped",
        },
        "grafana": {
            "image": grafana_image,
            "container_name": grafana_container_name,
            "ports": [f"{grafana_host_port}:{grafana_container_port}"],
            "environment": {
                "GF_SECURITY_ADMIN_USER": env_ref("GRAFANA_ADMIN_USER"),
                "GF_SECURITY_ADMIN_PASSWORD": env_ref("GRAFANA_ADMIN_PASSWORD"),
                "GF_AUTH_ANONYMOUS_ENABLED": grafana_anon_enabled,
                "GF_AUTH_ANONYMOUS_ORG_ROLE": grafana_anon_role,
                "GF_SECURITY_ALLOW_EMBEDDING": "true",
                "GF_SERVER_HTTP_ADDR": "0.0.0.0",
                "GF_SERVER_DOMAIN": grafana_domain,
                "GF_SERVER_ROOT_URL": grafana_root_url,
                "GF_SERVER_SERVE_FROM_SUB_PATH": grafana_serve_from_subpath,
                "GF_EXPLORE_ENABLED": "false",
            },
            "volumes": [
                f"{grafana_data_volume}:/var/lib/grafana",
            ],
            "depends_on": {
                "prometheus": {"condition": "service_started"},
            },
            "restart": "unless-stopped",
        },
    }

    for svc in services.values():
        svc["networks"] = [network_name]

    return {
        "services": services,
        "networks": {
            network_name: {"driver": "bridge"}
        },
        "volumes": {
            mariadb_data_volume: {},
            mqtt_data_volume: {},
            mqtt_log_volume: {},
            prometheus_data_volume: {},
            grafana_data_volume: {},
        },
    }


def build_prometheus_config() -> dict:
    flask_metrics_target = f"flask-server:{int(getenv_default('FLASK_CONTAINER_PORT', 5000))}"
    flask_metrics_path = cget("FLASK_METRICS_PATH", "/metrics")

    scrape_configs = [
        {
            "job_name": "flask-server",
            "metrics_path": flask_metrics_path,
            "static_configs": [
                {"targets": [flask_metrics_target]}
            ],
        }
    ]

    host_metrics_port = cget("HOST_METRICS_PORT", None)
    if host_metrics_port:
        scrape_configs.append(
            {
                "job_name": "host-services",
                "static_configs": [
                    {"targets": [f"host.docker.internal:{host_metrics_port}"]}
                ],
            }
        )

    return {
        "global": {
            "scrape_interval": "5s",
            "evaluation_interval": "5s",
        },
        "scrape_configs": scrape_configs,
    }


def write_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        yaml.safe_dump(data, f, sort_keys=False, default_flow_style=False)
    print(f"Wrote {path}")


def main():
    write_yaml(PROJECT_ROOT / "docker-compose.yml", build_docker_compose())
    write_yaml(PROJECT_ROOT / "prometheus.yml", build_prometheus_config())


if __name__ == "__main__":
    main()