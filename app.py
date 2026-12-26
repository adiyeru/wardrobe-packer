"""Wardrobe Packer: the web page.

Start it with:  python app.py
"""

import argparse
import json
import re
import shutil
import tempfile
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

PHOTO_TYPES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}  # types that every browser can show
SAFE_NAME = re.compile(r"^[\w .()-]+$")  # letters of any language, digits, spaces and . ( ) - _

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 300 * 1024 * 1024  # 300 MB for one upload
current = {"id": None, "plan": None, "wardrobe": "example"}  # the app serves one person


def open_wardrobe(name):
    if name not in WARDROBES:
        name = "example"
    folder = DATA / name
    if name == "my" and not (folder / "wardrobe.csv").is_file():
        raise WardrobeError(["There is no wardrobe of your own yet. Copy data/example/wardrobe.csv to data/my/wardrobe.csv, "
                             "replace the rows with your own items and save it as CSV UTF-8. "
                             "Click \"How to add my wardrobe\" at the top for the steps."])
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
                           walking=trips.WALKING, styles=trips.STYLES, colors=trips.COLOR_LEVELS, bags=trips.BAGS)


@app.get("/api/wardrobe/<name>")
def wardrobe_names(name):
    return jsonify(items=[item.name for item in open_wardrobe(name)])


@app.post("/api/upload")
def upload():
    """Save an uploaded wardrobe table and its photos in data/my.

    The table is checked first. If it has problems, nothing is changed. An older table is kept
    as wardrobe_backup.csv, and a photo with the same name as an old one replaces it.
    """
    files = [file for file in request.files.getlist("files") if file.filename]
    tables, photos, problems = [], [], []
    for file in files:
        name = file.filename.replace("\\", "/").split("/")[-1]  # a browser may send a folder too
        kind = Path(name).suffix.lower()
        if kind == ".csv":
            tables.append(file)
        elif kind in (".xlsx", ".xls"):
            problems.append(f"{name} is an Excel workbook. In Excel, choose File, Save As, then CSV UTF-8.")
        elif kind not in PHOTO_TYPES:
            problems.append(f"{name}: the app can show only {', '.join(sorted(PHOTO_TYPES))} photos. "
                            "iPhone photos (.heic) can be converted with remove_background.py.")
        elif not SAFE_NAME.match(name) or name.startswith("."):
            problems.append(f"{name}: rename it with letters, digits, spaces and - _ . ( ) only.")
        else:
            photos.append((name, file))
    if len(tables) != 1:
        problems.insert(0, "Choose one wardrobe table (a .csv file), together with its photos."
                        if not tables else "Choose only one wardrobe table (.csv) at a time.")
    if problems:
        return problem(problems)

    folder = DATA / "my"
    with tempfile.TemporaryDirectory() as temporary:
        table = Path(temporary) / "wardrobe.csv"
        tables[0].save(table)
        items = load_wardrobe(table)  # raises WardrobeError, and then nothing is changed
        (folder / "photos").mkdir(parents=True, exist_ok=True)
        backup = (folder / "wardrobe.csv").is_file()
        if backup:
            shutil.copyfile(folder / "wardrobe.csv", folder / "wardrobe_backup.csv")
        shutil.copyfile(table, folder / "wardrobe.csv")
    for name, file in photos:
        file.save(folder / "photos" / name)

    no_photo = [item.name for item in items if item.photo and not (folder / "photos" / item.photo).is_file()]
    used = {item.photo for item in items}
    unused = [name for name, _ in photos if name not in used]
    plural = lambda count, word: f"{count} {word}" + ("" if count == 1 else "s")
    notes = [f"Saved {plural(len(items), 'item')} and {plural(len(photos), 'photo')}."]
    if backup:
        notes.append("Your previous table is kept as data/my/wardrobe_backup.csv.")
    if no_photo:
        notes.append(f"{plural(len(no_photo), 'item')} name a photo that is not in data/my/photos, so they get a drawing: "
                     + ", ".join(no_photo[:5]) + (" and more." if len(no_photo) > 5 else "."))
    if unused:
        notes.append(f"{plural(len(unused), 'photo')} {'is' if len(unused) == 1 else 'are'} not named in the photo column of the table: "
                     + ", ".join(unused[:5]) + (" and more." if len(unused) > 5 else "."))
    return jsonify(items=len(items), notes=notes)


@app.errorhandler(413)
def too_large(error):
    return problem("These files are larger than 300 MB together. Upload the table with fewer photos, "
                   "and add the other photos in a second upload with the same table.", 413)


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
