#!/usr/bin/env python3
import os
import sys
import requests

GRAFANA_URL = os.getenv("GRAFANA_URL", "http://grafana:3000")
GRAFANA_USER = os.getenv("GRAFANA_USER", "admin")
GRAFANA_PASSWORD = os.getenv("GRAFANA_PASSWORD", "admin")
GRAFANA_DATASOURCE_NAME = os.getenv("GRAFANA_DATASOURCE", "prometheus")

DASHBOARD_UID = os.getenv("GRAFANA_DASHBOARD_UID", "plantpilot-live")
DASHBOARD_TITLE = os.getenv("GRAFANA_DASHBOARD_TITLE", "PlantPilot Live Sensors")


def grafana_get(path: str):
    url = f"{GRAFANA_URL}{path}"
    response = requests.get(
        url,
        auth=(GRAFANA_USER, GRAFANA_PASSWORD),
        timeout=20,
        headers={"Content-Type": "application/json"},
    )
    response.raise_for_status()
    return response.json()


def grafana_post(path: str, payload: dict):
    url = f"{GRAFANA_URL}{path}"
    response = requests.post(
        url,
        auth=(GRAFANA_USER, GRAFANA_PASSWORD),
        json=payload,
        timeout=20,
        headers={"Content-Type": "application/json"},
    )
    response.raise_for_status()
    return response.json()


def get_prometheus_datasource():
    """
    Fetch datasource by name and return the uid + type.
    """
    try:
        data = grafana_get(f"/api/datasources/name/{GRAFANA_DATASOURCE_NAME}")
    except requests.HTTPError as exc:
        print(
            f"Could not find Grafana datasource named '{GRAFANA_DATASOURCE_NAME}'.",
            file=sys.stderr,
        )
        print("Create the Prometheus datasource first, then rerun this script.", file=sys.stderr)
        raise exc

    ds_uid = data.get("uid")
    ds_type = data.get("type")

    if not ds_uid:
        raise RuntimeError("Grafana datasource response did not include a uid.")

    if ds_type != "prometheus":
        raise RuntimeError(
            f"Datasource '{GRAFANA_DATASOURCE_NAME}' exists, but its type is '{ds_type}', not 'prometheus'."
        )

    return {"uid": ds_uid, "type": ds_type, "name": data.get("name")}


def panel_common(panel_id: int, title: str, expr: str, unit: str, y: int, ds: dict):
    return {
        "id": panel_id,
        "title": title,
        "type": "timeseries",
        "datasource": {
            "type": ds["type"],
            "uid": ds["uid"],
        },
        "gridPos": {"h": 8, "w": 24, "x": 0, "y": y},
        "targets": [
            {
                "refId": "A",
                "datasource": {
                    "type": ds["type"],
                    "uid": ds["uid"],
                },
                "expr": expr,
                "legendFormat": title,
                "range": True,
            }
        ],
        "fieldConfig": {
            "defaults": {
                "unit": unit,
            },
            "overrides": [],
        },
        "options": {
            "legend": {
                "displayMode": "list",
                "placement": "bottom",
            },
            "tooltip": {
                "mode": "single",
            },
        },
    }


def build_dashboard(ds: dict):
    return {
        "dashboard": {
            "id": None,
            "uid": DASHBOARD_UID,
            "title": DASHBOARD_TITLE,
            "timezone": "browser",
            "schemaVersion": 39,
            "version": 1,
            "refresh": "5s",
            "panels": [
                panel_common(
                    panel_id=1,
                    title="Soil Moisture (%)",
                    expr="soil_moisture_percent",
                    unit="percent",
                    y=0,
                    ds=ds,
                ),
                panel_common(
                    panel_id=2,
                    title="Temperature (°F)",
                    expr="temperature_fahrenheit",
                    unit="fahrenheit",
                    y=8,
                    ds=ds,
                ),
                panel_common(
                    panel_id=3,
                    title="Humidity (%)",
                    expr="humidity_percent",
                    unit="percent",
                    y=16,
                    ds=ds,
                ),
            ],
            "templating": {
                "list": []
            },
        },
        "folderId": 0,
        "overwrite": True,
    }


def main():
    try:
        ds = get_prometheus_datasource()
        print(f"Using datasource: {ds['name']} (uid={ds['uid']})")

        payload = build_dashboard(ds)
        data = grafana_post("/api/dashboards/db", payload)

        print("Dashboard created/updated successfully.")
        print(f"UID: {data.get('uid', DASHBOARD_UID)}")
        print(f"URL: {data.get('url')}")
        print("Panel IDs: 1, 2, 3")

    except requests.RequestException as exc:
        print(f"Grafana API error: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()