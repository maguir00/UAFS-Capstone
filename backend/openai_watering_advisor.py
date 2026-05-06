#!/usr/bin/env python3
"""Generate a 3-day watering schedule from OpenAI using sensor data.

This script can:
1) Read manual sensor values from CLI args, or
2) Pull one fake reading from simulate_sensors.generate_sensor_data()

It sends the sensor package to OpenAI, receives a 3-day schedule, and
optionally persists it to the MariaDB database (agent_decisions +
irrigation_events tables).
"""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timedelta
from typing import Any, Dict, List

import mariadb
from openai import OpenAI

from simulate_sensors import generate_sensor_data_for_device, PI_DEVICES

# ---------------------------------------------------------------------------
# DB helpers (mirrors app.py connection pattern)
# ---------------------------------------------------------------------------

_DB_CONFIG: Dict[str, Any] = {
    "host": os.getenv("MARIADB_HOST") or os.getenv("DB_HOST") or "127.0.0.1",
    "port": int(os.getenv("MARIADB_PORT") or os.getenv("DB_PORT") or 3306),
    "user": os.getenv("MARIADB_USER") or os.getenv("DB_USER") or "root",
    "password": os.getenv("MARIADB_PASSWORD") or os.getenv("DB_PASSWORD") or "",
    "database": os.getenv("MARIADB_DATABASE") or os.getenv("DB_NAME") or "smart_irrigation",
    "autocommit": False,
}


def _get_db() -> mariadb.Connection:
    return mariadb.connect(**_DB_CONFIG)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate a 3-day watering schedule via OpenAI and optionally save it to the DB."
    )
    parser.add_argument(
        "--use-simulated",
        action="store_true",
        help="Use one generated sensor payload from simulate_sensors.py",
    )
    parser.add_argument("--soil-moisture", type=float, help="Soil moisture percentage")
    parser.add_argument("--temperature", type=float, help="Air temperature in Fahrenheit")
    parser.add_argument("--humidity", type=float, help="Humidity percentage")
    parser.add_argument("--nitrogen", type=float, help="Nitrogen reading (N)")
    parser.add_argument("--phosphorus", type=float, help="Phosphorus reading (P)")
    parser.add_argument("--potassium", type=float, help="Potassium reading (K)")
    parser.add_argument(
        "--model",
        type=str,
        default=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        help="OpenAI model name",
    )
    parser.add_argument(
        "--print-payload",
        action="store_true",
        help="Print the exact JSON sent to the model",
    )
    parser.add_argument(
        "--save-to-db",
        action="store_true",
        help="Persist the schedule to the database (requires --garden-id and --pump-id)",
    )
    parser.add_argument(
        "--garden-id",
        type=int,
        default=None,
        help="Garden ID to associate with the schedule in the DB",
    )
    parser.add_argument(
        "--pump-id",
        type=int,
        default=None,
        help="Pump ID to associate with irrigation events in the DB",
    )
    return parser.parse_args()


def build_sensor_payload(args: argparse.Namespace) -> Dict[str, Any]:
    if args.use_simulated:
        # this just uses the first simulated device for simplicity
        payload = generate_sensor_data_for_device(PI_DEVICES[0])
        # Remove device_id so it's not sent to the agent
        payload.pop('device_id', None)
        return payload

    missing = []
    if args.soil_moisture is None:
        missing.append("--soil-moisture")
    if args.temperature is None:
        missing.append("--temperature")
    if args.humidity is None:
        missing.append("--humidity")
    if args.nitrogen is None:
        missing.append("--nitrogen")
    if args.phosphorus is None:
        missing.append("--phosphorus")
    if args.potassium is None:
        missing.append("--potassium")

    if missing:
        flags = ", ".join(missing)
        raise ValueError(
            f"Missing required manual sensor values: {flags}. "
            "Use --use-simulated to pull fake values instead."
        )

    return {
        "soil_moisture": round(args.soil_moisture, 2),
        "temperature": round(args.temperature, 2),
        "humidity": round(args.humidity, 2),
        "nitrogen": round(args.nitrogen, 2),
        "phosphorus": round(args.phosphorus, 2),
        "potassium": round(args.potassium, 2),
    }


def build_prompt(sensor_payload: Dict[str, Any], now: datetime) -> str:
    current_time_str = now.strftime("%Y-%m-%d %H:%M")
    return (
        "You are a greenhouse irrigation advisor. "
        "Given current sensor values and the current date/time, produce a 3-day watering schedule. "
        f"The current date and time is {current_time_str}. "
        "Output ONLY a valid JSON array of watering events with NO markdown and NO extra keys. "
        "Each element must follow this exact schema:\n"
        '  {"day": <int 0-2>, "time": "<HH:MM 24h>", "duration_seconds": <int 1-120>, '
        '"water_pct": <number>, "food_pct": <number>, "reason": <string>}\n'
        "Rules:\n"
        "- day 0 = today, day 1 = tomorrow, day 2 = the day after.\n"
        "- Include 2 to 3 events per day, spaced at least 4 hours apart.\n"
        "- water_pct + food_pct must equal 100 for every event.\n"
        "- duration_seconds must be between 1 and 120.\n"
        "- If crop_type is present in the sensor data, tailor the plan to that crop's typical watering needs.\n"
        "- Adjust frequency and duration based on sensor conditions "
        "(dry soil → more/longer events; wet soil → fewer/shorter events).\n\n"
        f"Sensor data:\n{json.dumps(sensor_payload, indent=2)}"
    )


# ---------------------------------------------------------------------------
# Schedule validation helpers
# ---------------------------------------------------------------------------

def _validate_schedule(schedule: Any) -> List[Dict[str, Any]]:
    """Raise RuntimeError if the model response is not a valid schedule list."""
    if not isinstance(schedule, list) or len(schedule) == 0:
        raise RuntimeError("Model response is not a non-empty JSON array.")

    for i, event in enumerate(schedule):
        for key in ("day", "time", "duration_seconds", "water_pct", "food_pct", "reason"):
            if key not in event:
                raise RuntimeError(f"Event #{i} is missing required key '{key}'.")

        if event["day"] not in (0, 1, 2):
            raise RuntimeError(f"Event #{i} has invalid day={event['day']}. Must be 0, 1, or 2.")

        try:
            datetime.strptime(event["time"], "%H:%M")
        except ValueError:
            raise RuntimeError(f"Event #{i} has invalid time '{event['time']}'. Expected HH:MM.")

        w = float(event["water_pct"])
        f = float(event["food_pct"])
        if abs((w + f) - 100.0) > 0.1:
            raise RuntimeError(
                f"Event #{i} water_pct + food_pct = {w + f}, expected 100."
            )

    return schedule


def build_event_datetimes(schedule: List[Dict[str, Any]], now: datetime) -> List[Dict[str, Any]]:
    """Attach a resolved started_at/ended_at datetime to each scheduled event."""
    enriched = []
    base_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
    for event in schedule:
        event_date = base_date + timedelta(days=int(event["day"]))
        h, m = map(int, event["time"].split(":"))
        started_at = event_date.replace(hour=h, minute=m)
        ended_at = started_at + timedelta(seconds=int(event["duration_seconds"]))
        enriched.append({**event, "started_at": started_at, "ended_at": ended_at})
    return enriched


def extract_response_text(response: Any) -> str:
    text = getattr(response, "output_text", None)
    if isinstance(text, str) and text.strip():
        return text.strip()

    # Fallback for SDK versions that do not expose output_text directly.
    output = getattr(response, "output", None)
    if isinstance(output, list):
        chunks = []
        for item in output:
            contents = getattr(item, "content", None)
            if not isinstance(contents, list):
                continue
            for content_item in contents:
                value = getattr(content_item, "text", None)
                if isinstance(value, str) and value:
                    chunks.append(value)
        if chunks:
            return "\n".join(chunks).strip()

    raise RuntimeError("Could not extract text from OpenAI response.")


def get_watering_schedule(
    model: str, sensor_payload: Dict[str, Any], now: datetime
) -> List[Dict[str, Any]]:
    """Ask OpenAI for a 3-day watering schedule and return it as a validated list."""
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    client = OpenAI(api_key=api_key)
    prompt = build_prompt(sensor_payload, now)

    response = client.responses.create(
        model=model,
        input=prompt,
        temperature=0.2,
    )

    response_text = extract_response_text(response)

    try:
        raw = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Model response was not valid JSON. "
            f"Raw response: {response_text}"
        ) from exc

    schedule = _validate_schedule(raw)
    return build_event_datetimes(schedule, now)


# ---------------------------------------------------------------------------
# DB persistence
# ---------------------------------------------------------------------------

def save_schedule_to_db(
    schedule: List[Dict[str, Any]],
    sensor_payload: Dict[str, Any],
    garden_id: int,
    pump_id: int,
) -> int:
    """Insert one agent_decisions row and N irrigation_events rows.

    Returns the new decision_id.
    """
    conn = _get_db()
    try:
        cur = conn.cursor()

        # Strip the extra datetime fields for JSON output storage
        output_events = [
            {k: v for k, v in e.items() if k not in ("started_at", "ended_at")}
            for e in schedule
        ]

        cur.execute(
            """
            INSERT INTO agent_decisions
                (garden_id, input_data, output_data, reasoning, confidence, decided_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                garden_id,
                json.dumps(sensor_payload),
                json.dumps(output_events),
                "3-day watering schedule generated by OpenAI advisor",
                None,
                datetime.now(),
            ),
        )
        decision_id = cur.lastrowid

        for event in schedule:
            fertilizer_ratio = round(float(event["food_pct"]) / 100.0, 4)
            cur.execute(
                """
                INSERT INTO irrigation_events
                    (garden_id, pump_id, agent_decision_id, event_type,
                     reason,
                     water_amount_ml, fertilizer_amount_ml, fertilizer_ratio,
                     duration_seconds, triggered_by, started_at, ended_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    garden_id,
                    pump_id,
                    decision_id,
                    "scheduled",
                    str(event.get("reason", "")).strip() or None,
                    0.0,
                    0.0,
                    fertilizer_ratio,
                    int(event["duration_seconds"]),
                    "ai_advisor",
                    event["started_at"],
                    event["ended_at"],
                ),
            )

        conn.commit()
        return decision_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main() -> int:
    args = parse_args()
    now = datetime.now()

    try:
        sensor_payload = build_sensor_payload(args)
    except ValueError as exc:
        print(f"Input error: {exc}")
        return 2

    print("Sensor payload:")
    print(json.dumps(sensor_payload, indent=2))

    if args.print_payload:
        print("\nPrompt sent to OpenAI:")
        print(build_prompt(sensor_payload, now))

    try:
        schedule = get_watering_schedule(args.model, sensor_payload, now)
    except RuntimeError as exc:
        print(f"API error: {exc}")
        return 1

    print(f"\n3-day watering schedule ({len(schedule)} events):")
    for event in schedule:
        print(
            f"  Day {event['day']}  {event['started_at'].strftime('%Y-%m-%d %H:%M')}"
            f"  {event['duration_seconds']}s"
            f"  water={event['water_pct']}%  food={event['food_pct']}%"
            f"  — {event['reason']}"
        )

    if args.save_to_db:
        if args.garden_id is None or args.pump_id is None:
            print("Error: --garden-id and --pump-id are required when using --save-to-db.")
            return 2
        try:
            decision_id = save_schedule_to_db(
                schedule, sensor_payload, args.garden_id, args.pump_id
            )
            print(f"\nSaved to DB. agent_decisions.decision_id = {decision_id}")
        except Exception as exc:
            print(f"DB error: {exc}")
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())