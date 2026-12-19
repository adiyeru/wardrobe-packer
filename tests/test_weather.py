"""The answers here have the same structure as in the Open-Meteo documentation."""

from datetime import date, datetime, timedelta

import pytest
from helpers import make_form

import trip as trips
import weather

TODAY = date(2026, 12, 19)


class Answer:
    ok, status_code = True, 200

    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


def fake_service(calls, missing_from=None):
    def get(url, params, timeout):
        calls.append((url, params))
        if url == weather.PLACES_URL:
            return Answer({"results": [{"name": "Milan", "latitude": 45.4, "longitude": 9.2, "country": "Italy", "admin1": "Lombardy"}]}
                          if params["name"] == "Milan" else {"generationtime_ms": 0.5})
        start, end = date.fromisoformat(params["start_date"]), date.fromisoformat(params["end_date"])
        times = [datetime(start.year, start.month, start.day) + timedelta(hours=hour) for hour in range(((end - start).days + 1) * 24)]
        feels = [None if missing_from and time.date() >= missing_from else float(time.hour) for time in times]
        return Answer({"hourly": {
            "time": [time.strftime("%Y-%m-%dT%H:%M") for time in times], "apparent_temperature": feels,
            "precipitation": [1.0 if time.hour == 13 else 0.0 for time in times], "wind_gusts_10m": [20.0] * len(times)}})
    return get


def load(start, count, today=TODAY):
    form = make_form({}, 1)
    form["segments"][0].update(start=str(start), end=str(start + timedelta(days=count - 1)))
    trip = trips.read_trip(form)
    return weather.get_weather(trip, trips.list_days(trip), today)


def test_near_trip_uses_the_forecast(monkeypatch):
    calls = []
    monkeypatch.setattr(weather.requests, "get", fake_service(calls))
    day = load(TODAY + timedelta(days=15), 1)[TODAY + timedelta(days=15)]
    assert [url for url, _ in calls] == [weather.FORECAST_URL]
    assert day["morning"]["feels"] == 9.5 and len(day["afternoon"]["hours"]) == 6
    assert day["afternoon"]["wet"] and not day["evening"]["wet"]


def test_far_trip_uses_five_past_years(monkeypatch):
    calls = []
    monkeypatch.setattr(weather.requests, "get", fake_service(calls))
    result = load(date(2027, 1, 24), 2)
    assert [params["start_date"] for _, params in calls] == [f"{year}-01-21" for year in (2026, 2025, 2024, 2023, 2022)]
    part = result[date(2027, 1, 25)]["afternoon"]
    assert part["source"] == "estimate" and part["wet"] and part["hours"] == []


def test_past_years_are_really_in_the_past(monkeypatch):
    calls = []
    monkeypatch.setattr(weather.requests, "get", fake_service(calls))
    load(date(2027, 12, 18), 1)
    assert all(date.fromisoformat(params["end_date"]) < TODAY for _, params in calls)


def test_trip_can_mix_forecast_and_estimate(monkeypatch):
    calls = []
    monkeypatch.setattr(weather.requests, "get", fake_service(calls))
    result = load(TODAY + timedelta(days=14), 4)
    assert [day["morning"]["source"] for day in result.values()] == ["forecast"] * 2 + ["estimate"] * 2


def test_days_missing_from_the_forecast_are_estimated(monkeypatch):
    last = TODAY + timedelta(days=15)
    monkeypatch.setattr(weather.requests, "get", fake_service([], missing_from=last))
    # the past years are older than `last`, so only the forecast has the gap
    assert load(last, 1)[last]["morning"]["source"] == "estimate"


def test_saved_weather_works_offline(monkeypatch):
    start = TODAY + timedelta(days=3)
    online = fake_service([])
    monkeypatch.setattr(weather.requests, "get", online)
    first = load(start, 2)

    def offline(*args, **kwargs):
        raise weather.requests.ConnectionError

    monkeypatch.setattr(weather.requests, "get", offline)
    monkeypatch.setattr(weather, "FRESH", timedelta(0))
    assert load(start, 2) == first


def test_clear_messages():
    with pytest.raises(weather.WeatherError, match="internet"):
        load(TODAY + timedelta(days=2), 1)
    with pytest.raises(weather.WeatherError, match="past"):
        load(TODAY - timedelta(days=2), 1)


def test_places(monkeypatch):
    monkeypatch.setattr(weather.requests, "get", fake_service([]))
    assert weather.find_places("Milan")[0]["label"] == "Milan, Lombardy, Italy"
    assert weather.find_places("Nowhere") == []


def test_february_29():
    assert weather.move_years(date(2028, 2, 29), 1) == date(2027, 2, 28)


def test_example_weather_only_fits_the_example(example):
    trip = trips.read_trip(example)
    assert len(weather.get_weather(trip, trips.list_days(trip), TODAY)) == 6
    example["segments"][0]["place"] = "Oslo"
    trip = trips.read_trip(example)
    with pytest.raises(weather.WeatherError):  # it asks the service, and tests have no internet
        weather.get_weather(trip, trips.list_days(trip), TODAY)
