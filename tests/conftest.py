import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def wardrobe():
    from wardrobe import load_wardrobe
    return load_wardrobe(ROOT / "data" / "example" / "wardrobe.csv")


@pytest.fixture
def example():
    import json
    return json.loads((ROOT / "data" / "example" / "trip.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def stay_in_test_folder(monkeypatch, tmp_path):
    """Tests never touch data/my and never use the internet."""
    import app
    import weather

    def no_internet(*args, **kwargs):
        raise weather.requests.ConnectionError("no internet in tests")

    monkeypatch.setattr(weather, "CACHE", tmp_path / "weather")
    monkeypatch.setattr(app, "LAST_TRIP", tmp_path / "my" / "last_trip.json")
    monkeypatch.setattr(weather.requests, "get", no_internet)
