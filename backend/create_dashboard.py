#!/usr/bin/env python3
import os
import sys
import requests

GRAFANA_URL = os.getenv("GRAFANA_URL", "http://grafana:3000")
GRAFANA_USER = os.getenv("GRAFANA_USER", "admin")
GRAFANA_PASSWORD = os.getenv("GRAFANA_PASSWORD", "admin")
GRAFANA_DATASOURCE_NAME = os.getenv("GRAFANA_DATASOURCE", "prometheus")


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


def panel_common(panel_id: int, title: str, expr: str, unit: str, y: int, ds: dict, garden_id: int):
    # Filter expression by garden_id
    filtered_expr = f'{expr}{{garden_id="{garden_id}"}}'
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
                "expr": filtered_expr,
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


def soil_readings_panel(panel_id: int, title: str, y: int, ds: dict, garden_id: int):
    """Create a soil readings panel with multiple metrics (moisture, N, P, K)."""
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
                "expr": f'soil_moisture_percent{{garden_id="{garden_id}"}}',
                "legendFormat": "Soil Moisture (%)",
                "range": True,
            },
            {
                "refId": "B",
                "datasource": {
                    "type": ds["type"],
                    "uid": ds["uid"],
                },
                "expr": f'soil_nitrogen_ppm{{garden_id="{garden_id}"}}',
                "legendFormat": "Nitrogen (PPM)",
                "range": True,
            },
            {
                "refId": "C",
                "datasource": {
                    "type": ds["type"],
                    "uid": ds["uid"],
                },
                "expr": f'soil_phosphorus_ppm{{garden_id="{garden_id}"}}',
                "legendFormat": "Phosphorus (PPM)",
                "range": True,
            },
            {
                "refId": "D",
                "datasource": {
                    "type": ds["type"],
                    "uid": ds["uid"],
                },
                "expr": f'soil_potassium_ppm{{garden_id="{garden_id}"}}',
                "legendFormat": "Potassium (PPM)",
                "range": True,
            },
        ],
        "fieldConfig": {
            "defaults": {
                "unit": "short",
            },
            "overrides": [],
        },
        "options": {
            "legend": {
                "displayMode": "table",
                "placement": "bottom",
            },
            "tooltip": {
                "mode": "multi",
            },
        },
    }


def build_dashboard(ds: dict, dashboard_uid: str, dashboard_title: str, garden_id: int):
    return {
        "dashboard": {
            "id": None,
            "uid": dashboard_uid,
            "title": dashboard_title,
            "timezone": "browser",
            "schemaVersion": 39,
            "version": 1,
            "refresh": "5s",
            "editable": False,
            "panels": [
                soil_readings_panel(
                    panel_id=1,
                    title="Soil Readings",
                    y=0,
                    ds=ds,
                    garden_id=garden_id,
                ),
                panel_common(
                    panel_id=2,
                    title="Temperature (°F)",
                    expr="temperature_fahrenheit",
                    unit="fahrenheit",
                    y=8,
                    ds=ds,
                    garden_id=garden_id,
                ),
                panel_common(
                    panel_id=3,
                    title="Humidity (%)",
                    expr="humidity_percent",
                    unit="percent",
                    y=16,
                    ds=ds,
                    garden_id=garden_id,
                ),
            ],
            "templating": {
                "list": []
            },
        },
        "folderId": 0,
        "overwrite": True,
    }


def create_garden_dashboard(garden_id: int, garden_name: str):
    dashboard_uid = f"garden_{garden_id}"
    dashboard_title = f"{garden_name} Dashboard"
    try:
        ds = get_prometheus_datasource()
        print(f"Using datasource: {ds['name']} (uid={ds['uid']})")

        payload = build_dashboard(ds, dashboard_uid, dashboard_title, garden_id)
        data = grafana_post("/api/dashboards/db", payload)

        print("Dashboard created/updated successfully.")
        print(f"UID: {data.get('uid', dashboard_uid)}")
        print(f"URL: {data.get('url')}")
        print("Panel IDs: 1, 2, 3")
        return dashboard_uid

    except requests.RequestException as exc:
        print(f"Grafana API error: {exc}", file=sys.stderr)
        raise
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        raise


def main():
    if len(sys.argv) != 3:
        print("Usage: python create_dashboard.py <garden_id> <garden_name>", file=sys.stderr)
        sys.exit(1)
    garden_id = int(sys.argv[1])
    garden_name = sys.argv[2]
    create_garden_dashboard(garden_id, garden_name)


if __name__ == "__main__":
    main()