#!/usr/bin/env python3
"""Get a watering recommendation from OpenAI using sensor data.

This script can:
1) Read manual sensor values from CLI args, or
2) Pull one fake reading from simulate_sensors.generate_sensor_data()

It sends the sensor package to OpenAI and prints the returned recommendation.
"""

from __future__ import annotations

import argparse
import json
import os
from typing import Any, Dict

from openai import OpenAI

from simulate_sensors import generate_sensor_data


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Send sensor values to OpenAI and receive a watering recommendation."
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
    return parser.parse_args()


def build_sensor_payload(args: argparse.Namespace) -> Dict[str, Any]:
    if args.use_simulated:
        return generate_sensor_data()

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


def build_prompt(sensor_payload: Dict[str, Any]) -> str:
    return (
        "You are a greenhouse irrigation advisor. "
        "Given sensor values, including soil moisture, temperature, humidity, and NPK, "
        "output ONLY valid JSON with this exact schema: "
        "{\"water_pct\": number, \"food_pct\": number, "
        "\"total_seconds\": number, \"reason\": string}. "
        "Rules: water_pct + food_pct must equal 100. "
        "total_seconds should be between 1 and 30. "
        "No markdown, no extra keys.\n\n"
        f"Sensor data:\n{json.dumps(sensor_payload, indent=2)}"
    )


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


def get_watering_recommendation(model: str, sensor_payload: Dict[str, Any]) -> Dict[str, Any]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    client = OpenAI(api_key=api_key)
    prompt = build_prompt(sensor_payload)

    response = client.responses.create(
        model=model,
        input=prompt,
        temperature=0.2,
    )

    response_text = extract_response_text(response)

    try:
        recommendation = json.loads(response_text)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            "Model response was not valid JSON. "
            f"Raw response: {response_text}"
        ) from exc

    water_pct = recommendation.get("water_pct")
    food_pct = recommendation.get("food_pct")
    if not isinstance(water_pct, (int, float)) or not isinstance(food_pct, (int, float)):
        raise RuntimeError("Response is missing numeric water_pct/food_pct fields.")

    if abs((float(water_pct) + float(food_pct)) - 100.0) > 0.01:
        raise RuntimeError(
            "Response percentages do not add to 100. "
            f"water_pct={water_pct}, food_pct={food_pct}"
        )

    return recommendation


def main() -> int:
    args = parse_args()

    try:
        sensor_payload = build_sensor_payload(args)
    except ValueError as exc:
        print(f"Input error: {exc}")
        return 2

    print("Sensor payload:")
    print(json.dumps(sensor_payload, indent=2))

    if args.print_payload:
        print("\nPrompt sent to OpenAI:")
        print(build_prompt(sensor_payload))

    try:
        recommendation = get_watering_recommendation(args.model, sensor_payload)
    except RuntimeError as exc:
        print(f"API error: {exc}")
        return 1

    print("\nOpenAI recommendation:")
    print(json.dumps(recommendation, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
