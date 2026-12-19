"""Historical backtest data loading and scoring.

Data contract (owned by the data/validation teammate):
  data/events.json            list of event metadata objects, each with at
                              least ``id`` (letters, digits, ``_`` or ``-``)
                              and ``title``
  data/events/<event_id>.csv  header row:
                              timestamp, rainfall_intensity, cumulative_rain,
                              water_level

Inputs must already be prepared per the core contract (trailing 3-hour sum
including the current hour; water level normalised and clipped to 0-120 %).
The backend validates every row against the core and scores it with the
frozen core, so historical results cannot drift from the model.

Set ``FLOODGUARD_DATA_DIR`` to point at another data folder.
"""

from __future__ import annotations

import csv
from functools import lru_cache
import json
import os
from pathlib import Path
import re
from typing import Any

from ..core import AdvisorEngine, PROJECT_ROOT

from src.fuzzy_advisor import TIER_CODES  # noqa: E402

DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
EVENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
REQUIRED_COLUMNS = (
    "timestamp",
    "rainfall_intensity",
    "cumulative_rain",
    "water_level",
)


class BacktestDataError(Exception):
    """Raised when historical data files exist but cannot be used."""


def data_dir() -> Path:
    override = os.environ.get("FLOODGUARD_DATA_DIR")
    return Path(override) if override else DEFAULT_DATA_DIR


def list_events() -> list[dict[str, Any]]:
    """Return event metadata from ``data/events.json`` (empty when absent)."""

    manifest = data_dir() / "events.json"
    if not manifest.exists():
        return []
    try:
        payload = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BacktestDataError(f"data/events.json could not be read: {exc}") from exc
    if not isinstance(payload, list):
        raise BacktestDataError("data/events.json must contain a JSON list of events")

    events: list[dict[str, Any]] = []
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise BacktestDataError(
                f"data/events.json entry {index} must be a JSON object"
            )
        event_id = item.get("id")
        if not isinstance(event_id, str) or not EVENT_ID_PATTERN.match(event_id):
            raise BacktestDataError(
                f"data/events.json entry {index} must have a valid 'id' "
                "(letters, digits, '_' or '-', up to 64 characters)"
            )
        if not isinstance(item.get("title"), str) or not item["title"].strip():
            raise BacktestDataError(
                f"data/events.json entry {index} must have a non-empty 'title'"
            )
        events.append(dict(item))
    return events


def _read_csv(
    csv_path: Path,
) -> tuple[list[dict[str, Any]], list[tuple[float, float, float]]]:
    try:
        handle = csv_path.open(newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise BacktestDataError(f"{csv_path.name} could not be read: {exc}") from exc

    with handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise BacktestDataError(f"{csv_path.name} is empty")
        missing = [name for name in REQUIRED_COLUMNS if name not in reader.fieldnames]
        if missing:
            raise BacktestDataError(
                f"{csv_path.name} is missing required columns: {', '.join(missing)}"
            )
        rows: list[dict[str, Any]] = []
        triples: list[tuple[float, float, float]] = []
        for line_number, raw in enumerate(reader, start=2):
            timestamp = (raw.get("timestamp") or "").strip()
            if not timestamp:
                raise BacktestDataError(
                    f"{csv_path.name} row {line_number} is missing a timestamp"
                )
            try:
                triple = (
                    float(raw["rainfall_intensity"]),
                    float(raw["cumulative_rain"]),
                    float(raw["water_level"]),
                )
            except (TypeError, ValueError) as exc:
                raise BacktestDataError(
                    f"{csv_path.name} row {line_number} has a non-numeric reading"
                ) from exc
            rows.append(
                {
                    "timestamp": timestamp,
                    "rainfall_intensity": triple[0],
                    "cumulative_rain": triple[1],
                    "water_level": triple[2],
                }
            )
            triples.append(triple)
    return rows, triples


def _summarise(
    points: list[dict[str, Any]],
    tier_counts: dict[str, int],
) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "rows": len(points),
        "first_timestamp": points[0]["timestamp"] if points else None,
        "last_timestamp": points[-1]["timestamp"] if points else None,
        "tier_counts": {code: tier_counts.get(code, 0) for code in TIER_CODES},
        "max_score": None,
        "max_score_timestamp": None,
        "max_tier": None,
    }
    if points:
        peak = max(points, key=lambda point: point["score"])
        summary["max_score"] = peak["score"]
        summary["max_score_timestamp"] = peak["timestamp"]
        summary["max_tier"] = peak["tier"]
    return summary


@lru_cache(maxsize=16)
def _score_series_cached(
    csv_path: str,
    mtime_ns: int,
    size: int,
    engine: AdvisorEngine,
) -> dict[str, Any]:
    rows, triples = _read_csv(Path(csv_path))
    try:
        results = engine.evaluate_many(triples)
    except ValueError as exc:
        raise BacktestDataError(f"invalid reading in backtest data: {exc}") from exc

    tier_counts: dict[str, int] = {code: 0 for code in TIER_CODES}
    points: list[dict[str, Any]] = []
    for row, result in zip(rows, results, strict=True):
        tier_counts[result.tier] = tier_counts.get(result.tier, 0) + 1
        points.append(
            {
                **row,
                "score": round(float(result.score), 4),
                "tier": result.tier,
            }
        )
    return {"points": points, "summary": _summarise(points, tier_counts)}


def get_event_series(
    event_id: str,
    engine: AdvisorEngine,
) -> dict[str, Any] | None:
    """Return event metadata plus scored points, or ``None`` when unknown."""

    if not EVENT_ID_PATTERN.match(event_id):
        return None
    event = next((item for item in list_events() if item.get("id") == event_id), None)
    if event is None:
        return None

    csv_path = data_dir() / "events" / f"{event_id}.csv"
    if not csv_path.exists():
        raise BacktestDataError(f"data/events/{event_id}.csv is missing")
    stat = csv_path.stat()
    scored = _score_series_cached(
        str(csv_path), stat.st_mtime_ns, stat.st_size, engine
    )
    return {"event": event, **scored}
