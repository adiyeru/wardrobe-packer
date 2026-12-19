"""Wardrobe Packer: the web page.

Start it with:  python app.py
"""

import argparse
import json
import uuid
from pathlib import Path

from flask import Flask, abort, jsonify, render_template, request, send_from_directory

import packing
import trip as trips
import weather as forecasts
from wardrobe import WardrobeError, load_wardrobe

DATA = Path(__file__).parent / "data"
LAST_TRIP = DATA / "my" / "last_trip.json"
WARDROBES = {"example": "Example wardrobe", "my": "My wardrobe"}

app = Flask(__name__)
current = {"id": None, "plan": None, "wardrobe": "example"}  # the app serves one person


def open_wardrobe(name):
    if name not in WARDROBES:
        name = "example"
    folder = DATA / name
    if name == "my" and not (folder / "wardrobe.csv").is_file():
        raise WardrobeError(["There is no wardrobe of your own yet. Copy data/example/wardrobe.csv to data/my/wardrobe.csv "
                             "and replace the rows with your own items. The README explains each column."])
    return load_wardrobe(folder / "wardrobe.csv", folder / "photos")


def problem(messages, status=400):
    return jsonify(problems=messages if isinstance(messages, list) else [messages]), status


@app.errorhandler(WardrobeError)
@app.errorhandler(trips.TripError)
@app.errorhandler(packing.PlanError)
def show_problems(error):
    return problem(error.problems)


@app.errorhandler(forecasts.WeatherError)
def show_weather_problem(error):
    return problem(str(error), 502)


@app.get("/")
def home():
    options = {
        "groups": [{"title": title, "kind": kind, "options": list(names.items())} for title, kind, names in trips.GROUPS],
        "kinds": trips.KINDS, "labels": trips.LABELS, "maxPlaces": trips.MAX_PLACES,
        "types": [{"key": key, "label": label, "activities": chosen} for key, (label, chosen) in trips.TRIP_TYPES.items()],
        "travel": list(trips.TRAVEL.items()),
    }
    return render_template("index.html", options=options, wardrobes=WARDROBES, last=LAST_TRIP.is_file(),
                           walking=trips.WALKING, styles=trips.STYLES, colors=trips.COLOR_LEVELS)


@app.get("/api/wardrobe/<name>")
def wardrobe_names(name):
    return jsonify(items=[item.name for item in open_wardrobe(name)])


@app.get("/api/places")
def places():
    name = request.args.get("name", "").strip()
    return jsonify(places=forecasts.find_places(name) if len(name) > 1 else [])


@app.get("/api/trip/<name>")
def saved_trip(name):
    path = {"example": DATA / "example" / "trip.json", "last": LAST_TRIP}.get(name)
    if path is None or not path.is_file():
        abort(404)
    return jsonify(json.loads(path.read_text(encoding="utf-8")))


@app.post("/api/days")
def suggest_days():
    """Step 3 of the form: which activity on which day."""
    trip = trips.read_trip(request.get_json())
    weather = forecasts.get_weather(trip, trips.list_days(trip))
    days, notes = trips.suggest_days(trip, weather)
    rows = []
    for day in days:
        chosen = trip.segments[day.segment].activities
        wet = sum(part["wet"] for part in weather[day.date].values())
        rows.append({
            "date": day.date.isoformat(), "label": f"{day.date:%A} {day.date.day} {day.date:%B}, {day.place}",
            "weather": "Rain likely" if wet else "Mostly dry", "daytime": day.daytime, "evening": day.evening,
            "daytimes": ["city"] + [key for key in chosen if trips.KINDS[key] == "day"],
            "evenings": ["free"] + [key for key in chosen if trips.KINDS[key] == "evening"]})
    return jsonify(days=rows, notes=notes)


@app.post("/api/plan")
def plan():
    form = request.get_json()
    wardrobe = open_wardrobe(form.get("wardrobe"))
    trip = trips.read_trip(form)
    weather = forecasts.get_weather(trip, trips.list_days(trip))
    days, notes = trips.suggest_days(trip, weather)
    if form.get("days"):
        trips.apply_changes(days, form["days"])
        notes = []
    current.update(id=uuid.uuid4().hex, wardrobe=form.get("wardrobe") or "example",
                   plan=packing.make_plan(trip, days, weather, wardrobe, notes))
    if any(part["source"] != "example" for day in weather.values() for part in day.values()):
        form["example"] = False
        LAST_TRIP.parent.mkdir(parents=True, exist_ok=True)
        LAST_TRIP.write_text(json.dumps(form, ensure_ascii=False, indent=1), encoding="utf-8")
    return show_plan()


@app.post("/api/swap")
def swap():
    data = request.get_json()
    if current["plan"] is None or data.get("id") != current["id"]:
        return problem("This plan is not open any more. Click Plan my trip again.", 409)
    number = data.get("number")
    if number not in current["plan"].looks:
        abort(404)
    return show_plan(packing.swap(current["plan"], number))


def show_plan(message=""):
    made = current["plan"]
    html = render_template(
        "plan.html", plan=made, days=packing.day_views(made), rows=packing.packing_list(made),
        missing=packing.missing_list(made), basics=packing.basics(made), on_the_way=packing.wear_on_the_way(made),
        wardrobe=current["wardrobe"], sources={part["source"] for day in made.weather.values() for part in day.values()})
    return jsonify(id=current["id"], html=html, message=message)


@app.get("/photo/<name>/<path:photo>")
def photo(name, photo):
    if name not in WARDROBES:
        abort(404)
    return send_from_directory((DATA / name / "photos").resolve(), photo)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Wardrobe Packer")
    parser.add_argument("--port", type=int, default=5000)
    app.run(host="127.0.0.1", port=parser.parse_args().port)
