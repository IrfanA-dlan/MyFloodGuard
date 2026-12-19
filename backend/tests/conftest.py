from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    # Using TestClient as a context manager runs the lifespan startup and
    # creates the shared AdvisorEngine.
    with TestClient(app) as test_client:
        yield test_client
