"""Minimal executable usage example and self-check for the fuzzy core.

Run from the project root:

    python examples/core_usage.py

This developer smoke check evaluates nine
representative scenarios, compares their tiers to the calibrated expectations,
and measures a 1,000-row batch.
"""

from __future__ import annotations

from pathlib import Path
import sys
import time

# Allow running directly from a source checkout without installing a package.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.fuzzy_advisor import FloodRiskAdvisor  # noqa: E402

SCENARIOS = (
    ("Dry day, normal drains", 0.0, 0.0, 10.0, "SAFE"),
    ("Light rain, normal drains", 5.0, 15.0, 25.0, "SAFE"),
    ("Watch boundary", 10.0, 30.0, 45.0, "WATCH"),
    ("Light rain, high water below danger", 5.0, 15.0, 90.0, "ALERT"),
    ("Light rain, critical drains", 5.0, 15.0, 100.0, "WARNING"),
    ("Moderate rain, critical drains", 20.0, 60.0, 95.0, "WARNING"),
    ("Prolonged moderate, elevated", 25.0, 90.0, 70.0, "WARNING"),
    ("Cloudburst, normal drains", 85.0, 60.0, 20.0, "SEVERE"),
    ("All inputs at maximum", 100.0, 150.0, 120.0, "SEVERE"),
)


def main() -> int:
    advisor = FloodRiskAdvisor()
    print("Urban Flash Flood Risk Advisor - core smoke check")
    print(f"Rules: {len(advisor.rules)} | resolution: {advisor.resolution:g}")
    print()
    header = (
        f"{'Scenario':<32} {'Rain':>5} {'Cum':>5} {'Water':>5} "
        f"{'Score':>7} {'Tier':<8} {'Time(ms)':>9}  Status"
    )
    print(header)
    print("-" * len(header))

    failures = 0
    for name, rainfall, cumulative, water, expected_tier in SCENARIOS:
        started = time.perf_counter()
        result = advisor.evaluate(rainfall, cumulative, water)
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        ok = result.tier == expected_tier
        failures += 0 if ok else 1
        print(
            f"{name:<32} {rainfall:>5.0f} {cumulative:>5.0f} {water:>5.0f} "
            f"{result.score:>7.2f} {result.tier:<8} {elapsed_ms:>9.1f}  "
            f"{'OK' if ok else 'UNEXPECTED (expected ' + expected_tier + ')'}"
        )

    print()
    print("Example advisory (first scenario):")
    first = advisor.evaluate(0.0, 0.0, 10.0)
    print(f"  {first.as_dict()}")

    batch_rows = [
        (
            float((index * 37) % 101),
            float((index * 53) % 151),
            float((index * 29) % 121),
        )
        for index in range(1000)
    ]
    started = time.perf_counter()
    batch_results = advisor.evaluate_many(batch_rows)
    batch_seconds = time.perf_counter() - started
    assert len(batch_results) == len(batch_rows)
    assert all(0.0 <= item.score <= 100.0 for item in batch_results)

    print()
    print(
        f"Batch check: {len(batch_results)} rows evaluated without error in "
        f"{batch_seconds:.2f} s ({batch_seconds * 1000.0 / len(batch_results):.2f} ms/row)."
    )
    print(f"Scenario tier failures: {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
