"""Generate the cached control-surface slices served by ``GET /api/fis/surface``.

Run from the project root:

    .\\.venv\\Scripts\\python.exe backend\\scripts\\precompute_surface.py
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.core import AdvisorEngine  # noqa: E402
from backend.app.services.surfaces import (  # noqa: E402
    SURFACE_CACHE_PATH,
    compute_surfaces,
)


def main() -> int:
    started = time.perf_counter()
    engine = AdvisorEngine()
    payload = compute_surfaces(engine)
    SURFACE_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SURFACE_CACHE_PATH.write_text(
        json.dumps(payload, separators=(",", ":")),
        encoding="utf-8",
    )
    elapsed = time.perf_counter() - started
    points = sum(
        len(surface["x"]["values"]) * len(surface["y"]["values"])
        for surface in payload["surfaces"]
    )
    print(
        f"Wrote {SURFACE_CACHE_PATH.relative_to(PROJECT_ROOT)} "
        f"({len(payload['surfaces'])} surfaces, {points} evaluations) "
        f"in {elapsed:.1f} s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
