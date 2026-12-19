"""Weather for each part of each day, from Open-Meteo.

Up to 16 days ahead we use the forecast. For later dates we use the same dates in the
last five years. Answers are saved in data/my/weather, so a trip also works offline.

Check the connection from the terminal:
    python weather.py Milan
"""

import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean

import requests

DATA = Path(__file__).parent / "data"
CACHE = DATA / "my" / "weather"
EXAMPLE = DATA / "example" / "weather.json"

PLACES_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY = "apparent_temperature,precipitation,wind_gusts_10m"

PARTS = {"morning": range(8, 12), "afternoon": range(12, 18), "evening": range(18, 24)}
FORECAST_DAYS = 16
YEARS = 5
DAYS_AROUND = 3  # for estimates, also look at the three days before and after
WET = 0.5  # millimeters in one part of the day that count as rain
RAIN_LIKELY = 0.3  # share of past days with rain that makes rain likely
FRESH = timedelta(hours=3)


class WeatherError(Exception):
    """A sentence for the user."""


def ask(url, params):
    try:
        answer = requests.get(url, params=params, timeout=20)
        data = answer.json()
    except requests.RequestException as error:
        raise WeatherError("Cannot reach the weather service. Check your internet connection and try again.") from error
    except ValueError as error:
        raise WeatherError("The weather service sent an answer that the app cannot read. Try again later.") from error
    if not answer.ok or (isinstance(data, dict) and data.get("error")):
        raise WeatherError(f"The weather service said: {data.get('reason', answer.status_code)}")
    return data


def find_places(name):
    """Places with this name: a list of dictionaries with a label, latitude and longitude."""
    data = ask(PLACES_URL, {"name": name, "count": 6, "language": "en", "format": "json"})
    places = []
    for found in data.get("results", []):
        label = ", ".join(dict.fromkeys(found[key] for key in ("name", "admin1", "country") if found.get(key)))
        places.append({"name": found["name"], "label": label,
                       "latitude": found["latitude"], "longitude": found["longitude"]})
    return places


def get_weather(trip, days, today=None):
    """Return {date: {part: weather}} for all the days of the trip.

    The weather of a part has: feels, rain (mm), gust (km/h), wet, source, loaded and hours.
    """
    if trip.example:
        places, saved = load_example()
        if all(places.get(day.date) == day.place for day in days):  # not after a change of place or dates
            return {day.date: saved[day.date] for day in days}
    today = today or date.today()
    if days[0].date < today:
        raise WeatherError("The trip starts in the past. Choose dates from today on.")
    weather = {}
    for index, segment in enumerate(trip.segments):
        dates = [day.date for day in days if day.segment == index]
        soon = [day for day in dates if (day - today).days < FORECAST_DAYS]
        if soon:
            weather.update(get_forecast(segment, soon))
        later = [day for day in dates if day not in weather]
        if later:
            weather.update(get_estimate(segment, later, today))
    return weather


def get_forecast(segment, dates):
    params = {"latitude": segment.latitude, "longitude": segment.longitude, "hourly": HOURLY, "timezone": "auto",
              "start_date": dates[0].isoformat(), "end_date": dates[-1].isoformat()}
    data, loaded = ask_or_load(FORECAST_URL, params, FRESH)
    hours = read_hours(data)
    weather = {}
    for day in dates:
        parts = {}
        for part, part_hours in PARTS.items():
            rows = [hours[day, hour] for hour in part_hours if (day, hour) in hours]
            if rows:
                parts[part] = summarize(rows, "forecast", loaded)
        if len(parts) == len(PARTS):  # the last days can be missing, and then we estimate them
            weather[day] = parts
    return weather


def get_estimate(segment, dates, today):
    """The usual weather on these dates, from the last five years."""
    first, last = dates[0] - timedelta(days=DAYS_AROUND), dates[-1] + timedelta(days=DAYS_AROUND)
    newest = 1
    while move_years(last, newest) > today - timedelta(days=7):  # the archive is a few days behind
        newest += 1
    years, loaded = [], None
    for back in range(newest, newest + YEARS):
        params = {"latitude": segment.latitude, "longitude": segment.longitude, "hourly": HOURLY, "timezone": "auto",
                  "start_date": move_years(first, back).isoformat(), "end_date": move_years(last, back).isoformat()}
        data, loaded = ask_or_load(ARCHIVE_URL, params, timedelta(days=3650))
        years.append((back, read_hours(data)))

    weather = {}
    for day in dates:
        weather[day] = {}
        for part, part_hours in PARTS.items():
            samples = []
            for back, hours in years:
                for shift in range(-DAYS_AROUND, DAYS_AROUND + 1):
                    past = move_years(day + timedelta(days=shift), back)
                    rows = [hours[past, hour] for hour in part_hours if (past, hour) in hours]
                    if rows:
                        samples.append(summarize(rows, "estimate", loaded))
            if not samples:
                raise WeatherError(f"No past weather was found for {segment.place}.")
            chance = mean(sample["wet"] for sample in samples)
            weather[day][part] = {
                "feels": mean(sample["feels"] for sample in samples), "rain": mean(sample["rain"] for sample in samples),
                "gust": mean(sample["gust"] for sample in samples), "wet": chance >= RAIN_LIKELY,
                "chance": round(chance * 100), "source": "estimate", "loaded": loaded, "hours": []}
    return weather


def move_years(day, back):
    try:
        return day.replace(year=day.year - back)
    except ValueError:  # February 29
        return day.replace(year=day.year - back, day=28)


def read_hours(data):
    """{(date, hour): (feels like, rain, gust)}. Hours without a temperature are left out."""
    hourly = data.get("hourly") or {}
    columns = [hourly.get(name) or [] for name in ("time", *HOURLY.split(","))]
    hours = {}
    for time, feels, rain, gust in zip(*columns):
        if feels is not None:
            moment = datetime.fromisoformat(time)
            hours[moment.date(), moment.hour] = (moment.hour, feels, rain or 0, gust or 0)
    return hours


def summarize(rows, source, loaded):
    rain = sum(row[2] for row in rows)
    return {"feels": mean(row[1] for row in rows), "rain": rain, "gust": max(row[3] for row in rows),
            "wet": rain >= WET, "source": source, "loaded": loaded,
            "hours": [{"hour": row[0], "feels": row[1], "rain": row[2], "gust": row[3]} for row in rows]}


def ask_or_load(url, params, fresh):
    """Use the saved answer while it is fresh, or when there is no internet. Returns (data, when it was loaded)."""
    kind = "past" if url == ARCHIVE_URL else "forecast"
    name = f"{kind}_{params['latitude']:.2f}_{params['longitude']:.2f}_{params['start_date']}_{params['end_date']}.json"
    path = CACHE / name
    saved = None
    if path.is_file():
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
            if datetime.now() - datetime.fromisoformat(saved["loaded"]) < fresh:
                return saved["data"], saved["loaded"]
        except (ValueError, KeyError):
            saved = None
    try:
        data = ask(url, params)
    except WeatherError:
        if saved:
            return saved["data"], saved["loaded"]
        raise
    loaded = datetime.now().isoformat(timespec="minutes")
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"loaded": loaded, "data": data}), encoding="utf-8")
    return data, loaded


def load_example():
    """The made-up weather of the example trip: ({date: place}, {date: weather})."""
    data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    weather = {}
    for day, hours in data["days"].items():
        rows = {int(hour): (int(hour), *values) for hour, values in hours.items()}
        weather[date.fromisoformat(day)] = {
            part: summarize([rows[hour] for hour in part_hours], "example", None) for part, part_hours in PARTS.items()}
    return {date.fromisoformat(day): place for day, place in data["places"].items()}, weather


def main():
    """Try the three services that the app uses and show what came back."""
    from trip import Segment

    name = " ".join(sys.argv[1:]) or "Milan"
    try:
        places = find_places(name)
        if not places:
            sys.exit(f"No place called {name} was found.")
        place = places[0]
        print(f"Place: {place['label']}")
        segment = Segment(place["label"], place["latitude"], place["longitude"], None, None, "plane", {})
        today = date.today()
        tomorrow, later = today + timedelta(days=1), today + timedelta(days=60)
        for title, day, weather in (("Forecast", tomorrow, get_forecast(segment, [tomorrow])),
                                    ("Estimate", later, get_estimate(segment, [later], today))):
            for part, values in weather[day].items():
                rain = "rain" if values["wet"] else "dry"
                print(f"{title} for {day}, {part}: feels like {values['feels']:.0f} °C, {rain}, gusts {values['gust']:.0f} km/h")
    except WeatherError as error:
        sys.exit(str(error))
    print("The weather service works.")


if __name__ == "__main__":
    main()
