#!/usr/bin/env python3
"""Control water and plant-food pumps based on an AI watering recommendation.

Example recommendation text from an agent:
	"Let's water with 80% water, 20% food"

This script assumes both pumps have the same flow characteristics and splits a
single total dispense duration by percentage (e.g., 80% -> 8s out of 10s).
"""

from __future__ import annotations

import argparse
import re
import time
from dataclasses import dataclass
from typing import Tuple


try:
	import RPi.GPIO as GPIO  # type: ignore

	GPIO_AVAILABLE = True
except ImportError:
	GPIO_AVAILABLE = False


class NoOpGPIO:
	"""Minimal GPIO-compatible stub for non-Raspberry Pi development."""

	BCM = "BCM"
	OUT = "OUT"

	def __init__(self) -> None:
		self._pin_state = {}

	def setwarnings(self, state: bool) -> None:
		_ = state

	def setmode(self, mode: str) -> None:
		_ = mode

	def setup(self, pin: int, mode: str) -> None:
		_ = mode
		self._pin_state[pin] = False

	def output(self, pin: int, state: bool) -> None:
		self._pin_state[pin] = state
		print(f"[GPIO STUB] pin={pin} -> {'HIGH' if state else 'LOW'}")

	def cleanup(self) -> None:
		self._pin_state.clear()


if not GPIO_AVAILABLE:
	GPIO = NoOpGPIO()  # type: ignore[assignment]


@dataclass
class PumpConfig:
	name: str
	relay_pin: int


@dataclass
class MixPlan:
	total_seconds: float
	water_pct: float
	food_pct: float

	@property
	def water_seconds(self) -> float:
		return self.total_seconds * (self.water_pct / 100.0)

	@property
	def food_seconds(self) -> float:
		return self.total_seconds * (self.food_pct / 100.0)


def parse_mix_text(mix_text: str) -> Tuple[float, float]:
	"""Parse two percentages from text such as "80% water, 20% food"."""
	matches = re.findall(r"(\d+(?:\.\d+)?)\s*%", mix_text)
	if len(matches) < 2:
		raise ValueError(
			"Could not parse two percentages from mix text. "
			"Expected format like '80% water, 20% food'."
		)
	water_pct = float(matches[0])
	food_pct = float(matches[1])
	return water_pct, food_pct


def validate_mix(water_pct: float, food_pct: float, tolerance: float = 0.01) -> None:
	if water_pct < 0 or food_pct < 0:
		raise ValueError("Percentages must be non-negative.")
	total = water_pct + food_pct
	if abs(total - 100.0) > tolerance:
		raise ValueError(
			f"Mix percentages must add to 100. Received {total:.2f} "
			f"(water={water_pct:.2f}, food={food_pct:.2f})."
		)


def gpio_write(pin: int, relay_on: bool, active_low: bool) -> None:
	"""Write relay state while supporting active-low relay boards."""
	electrical_high = not relay_on if active_low else relay_on
	GPIO.output(pin, electrical_high)


def run_pump(
	pump: PumpConfig,
	duration_seconds: float,
	active_low: bool,
	dry_run: bool,
) -> None:
	if duration_seconds < 0:
		raise ValueError(f"Duration for {pump.name} must be non-negative.")

	print(f"[{pump.name}] runtime={duration_seconds:.2f} s")

	if dry_run:
		return

	gpio_write(pump.relay_pin, relay_on=True, active_low=active_low)
	try:
		time.sleep(duration_seconds)
	finally:
		gpio_write(pump.relay_pin, relay_on=False, active_low=active_low)


def setup_gpio(water_pin: int, food_pin: int) -> None:
	GPIO.setwarnings(False)
	GPIO.setmode(GPIO.BCM)
	GPIO.setup(water_pin, GPIO.OUT)
	GPIO.setup(food_pin, GPIO.OUT)


def shutdown_gpio(active_low: bool, water_pin: int, food_pin: int, dry_run: bool) -> None:
	if dry_run:
		return
	# Always fail-safe both relays off before cleanup.
	gpio_write(water_pin, relay_on=False, active_low=active_low)
	gpio_write(food_pin, relay_on=False, active_low=active_low)
	GPIO.cleanup()


def build_mix_plan(args: argparse.Namespace) -> MixPlan:
	if args.mix_text:
		water_pct, food_pct = parse_mix_text(args.mix_text)
	else:
		if args.water_pct is None or args.food_pct is None:
			raise ValueError(
				"Provide either --mix-text or both --water-pct and --food-pct."
			)
		water_pct = args.water_pct
		food_pct = args.food_pct

	validate_mix(water_pct=water_pct, food_pct=food_pct)

	if args.total_seconds <= 0:
		raise ValueError("--total-seconds must be > 0.")

	return MixPlan(
		total_seconds=args.total_seconds,
		water_pct=water_pct,
		food_pct=food_pct,
	)


def parse_args() -> argparse.Namespace:
	parser = argparse.ArgumentParser(
		description=(
			"Pump water and plant food based on mix percentages and total runtime."
		)
	)

	parser.add_argument(
		"--mix-text",
		type=str,
		default="",
		help="Recommendation text like: '80% water, 20% food'",
	)
	parser.add_argument("--water-pct", type=float, help="Water percentage (0-100)")
	parser.add_argument("--food-pct", type=float, help="Plant food percentage (0-100)")
	parser.add_argument(
		"--total-seconds",
		type=float,
		required=True,
		help="Total dispense runtime in seconds",
	)

	parser.add_argument("--water-pin", type=int, default=17, help="GPIO pin for water relay")
	parser.add_argument("--food-pin", type=int, default=27, help="GPIO pin for food relay")

	parser.add_argument(
		"--active-low",
		action="store_true",
		help="Set this if your relay board turns ON when GPIO is LOW",
	)
	parser.add_argument(
		"--dry-run",
		action="store_true",
		help="Print actions without toggling real GPIO",
	)

	return parser.parse_args()


def main() -> int:
	args = parse_args()

	if not GPIO_AVAILABLE and not args.dry_run:
		print("RPi.GPIO not available. Use --dry-run on non-Raspberry Pi systems.")
		return 1

	try:
		mix = build_mix_plan(args)
		water_pump = PumpConfig("water", args.water_pin)
		food_pump = PumpConfig("food", args.food_pin)

		print("\nWatering plan")
		print("-------------")
		print(f"Total runtime: {mix.total_seconds:.2f} s")
		print(f"Water: {mix.water_pct:.2f}% ({mix.water_seconds:.2f} s)")
		print(f"Food:  {mix.food_pct:.2f}% ({mix.food_seconds:.2f} s)")
		print(f"Dry run: {args.dry_run}")
		print()

		setup_gpio(water_pump.relay_pin, food_pump.relay_pin)
		run_pump(
			water_pump,
			mix.water_seconds,
			active_low=args.active_low,
			dry_run=args.dry_run,
		)
		run_pump(
			food_pump,
			mix.food_seconds,
			active_low=args.active_low,
			dry_run=args.dry_run,
		)
		print("Dispense complete.")
		return 0
	except ValueError as exc:
		print(f"Input error: {exc}")
		return 2
	finally:
		shutdown_gpio(
			active_low=args.active_low,
			water_pin=args.water_pin,
			food_pin=args.food_pin,
			dry_run=args.dry_run,
		)


if __name__ == "__main__":
	raise SystemExit(main())
