import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


@pytest.fixture(autouse=True)
def disable_unmocked_geoapify_requests(monkeypatch):
    monkeypatch.setenv("GEOAPIFY_API_KEY", "")
