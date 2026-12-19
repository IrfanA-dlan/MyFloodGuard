"""Thread-safe facade around the frozen fuzzy core.

The core (``src/fuzzy_advisor.py``) owns one reusable
``ControlSystemSimulation`` and is documented as **not thread-safe**.
FastAPI runs synchronous endpoints in a worker threadpool, so every use of
the shared advisor instance goes through :class:`AdvisorEngine` and its lock.
The core itself is imported unchanged.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from pathlib import Path
import sys
import threading
from typing import TypeVar

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.fuzzy_advisor import DEFAULT_RESOLUTION, FloodRiskAdvisor, RiskResult  # noqa: E402

T = TypeVar("T")


class AdvisorEngine:
    """Serialize access to one ``FloodRiskAdvisor`` instance."""

    def __init__(self, resolution: float = DEFAULT_RESOLUTION) -> None:
        # Construction validates the frozen specification and builds the
        # membership functions, 36 rules, control system and simulation once.
        self._advisor = FloodRiskAdvisor(resolution=resolution)
        self._lock = threading.Lock()

    @property
    def advisor(self) -> FloodRiskAdvisor:
        """Underlying advisor, for read-only metadata inspection only.

        Do not call ``evaluate`` or touch ``simulation`` on this object
        directly; go through :meth:`evaluate` / :meth:`locked` instead.
        """

        return self._advisor

    def locked(self, callback: Callable[[FloodRiskAdvisor], T]) -> T:
        """Run ``callback(advisor)`` while holding the simulation lock."""

        with self._lock:
            return callback(self._advisor)

    def evaluate(
        self,
        rainfall_intensity: float,
        cumulative_rain: float,
        water_level: float,
    ) -> RiskResult:
        with self._lock:
            return self._advisor.evaluate(
                rainfall_intensity,
                cumulative_rain,
                water_level,
            )

    def evaluate_many(
        self,
        rows: Iterable[tuple[float, float, float]],
    ) -> list[RiskResult]:
        with self._lock:
            return self._advisor.evaluate_many(rows)
