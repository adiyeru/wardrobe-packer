"""Trip types, activities and the day-by-day plan."""

from dataclasses import dataclass, field
from datetime import date, timedelta

MAX_PLACES = 5
MAX_DAYS = 21

# How an activity enters the plan:
#   any      fits into every day in that place
#   day      takes the daytime of a day, so we ask how many times
#   evening  takes an evening, so we ask how many times
#   extra    needs its own clothes but no day of its own
GROUPS = [
    ("City day", "any", {
        "walking_tour": "Walking tour", "museum": "Museum or gallery", "street_market": "Street market",
        "farmers_market": "Farmers' market", "shopping": "Shopping and sales", "cafe": "Café",
        "food_tour": "Food tour or cooking class", "park": "Park or garden", "zoo": "Zoo or theme park"}),
    ("Churches and holy places", "any", {
        "church": "Church, cathedral or monastery", "synagogue": "Synagogue", "mosque": "Mosque"}),
    ("Day trip", "day", {
        "nearby_town": "Nearby town", "countryside": "Countryside", "vineyard": "Vineyard",
        "winery": "Winery or wine tasting", "bike_tour": "Bike tour", "boat_trip": "Boat trip"}),
    ("Evening out", "evening", {
        "restaurant": "Restaurant", "fine_dining": "Fine dining or Michelin star", "drinks": "Drinks or aperitivo", "theater": "Theater",
        "opera": "Opera or ballet", "concert": "Concert", "club": "Club or party"}),
    ("Nature", "day", {
        "easy_walk": "Easy walk", "viewpoint": "Viewpoint", "hike": "Full-day hike", "cycling": "Cycling"}),
    ("Water", "day", {"beach": "Beach"}),
    ("Pool and spa", "extra", {"pool": "Pool", "spa": "Spa or thermal baths"}),
    ("Work", "day", {"meetings": "Meetings", "conference": "Conference"}),
    ("Sport", "extra", {"gym": "Gym", "running": "Running"}),
]
LABELS = {key: label for _, _, options in GROUPS for key, label in options.items()}
KINDS = {key: kind for _, kind, options in GROUPS for key in options}
HOLY = {"church", "synagogue", "mosque"}
# These get the driest days, in this order.
NEEDS_DRY_DAY = ["hike", "beach", "cycling", "bike_tour", "boat_trip", "viewpoint", "countryside", "vineyard",
                 "winery", "nearby_town", "easy_walk", "conference", "meetings"]

TRIP_TYPES = {
    "city_break": ("City break", {"walking_tour": 1, "museum": 1, "cafe": 1, "shopping": 1, "restaurant": 1}),
    "culture": ("Culture trip", {"museum": 1, "church": 1, "walking_tour": 1, "theater": 1, "restaurant": 1}),
    "food": ("Food and markets", {"street_market": 1, "farmers_market": 1, "cafe": 1, "food_tour": 1, "restaurant": 2}),
    "active": ("Active trip", {"hike": 1, "easy_walk": 1, "viewpoint": 1, "cafe": 1}),
    "beach": ("Beach and sun", {"beach": 2, "pool": 1, "cafe": 1, "restaurant": 1}),
    "work": ("Work trip", {"meetings": 2, "cafe": 1, "restaurant": 1}),
    "own": ("My own mix", {}),
}

TRAVEL = {"plane": "Plane", "train": "Train", "bus": "Bus", "car": "Car"}
BAGS = {"trolley": "Small trolley", "suitcase": "Suitcase"}
WALKING = {"little": "A little", "hours": "A few hours", "most": "Most of the day"}
STYLES = {"relaxed": "Relaxed", "balanced": "Balanced", "dressed_up": "Dressed up"}
COLOR_LEVELS = {"neutral": "Neutral", "little": "A little", "lot": "A lot"}


class TripError(Exception):
    def __init__(self, problems):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class Segment:
    place: str
    latitude: float
    longitude: float
    start: date
    end: date
    travel: str
    activities: dict


@dataclass
class Trip:
    segments: list
    cold: bool = False
    hot: bool = False
    walking: str = "hours"
    style: str = "balanced"
    color: str = "little"
    laundry: date | None = None
    spare: bool = False
    bag: str = "trolley"
    must_pack: list = field(default_factory=list)
    leave_home: list = field(default_factory=list)
    example: bool = False


@dataclass
class Day:
    date: date
    segment: int
    place: str
    arrival: bool
    daytime: str = "city"
    evening: str = "free"


def read_trip(form):
    """Turn the form (a dictionary) into a Trip, or raise TripError with everything that is wrong."""
    problems, segments = [], []
    rows = form.get("segments") or []
    if not rows:
        problems.append("Add at least one place.")
    if len(rows) > MAX_PLACES:
        problems.append(f"Up to {MAX_PLACES} places in one trip.")
    for number, row in enumerate(rows, start=1):
        name = str(row.get("place") or "").strip()
        title = name or f"Place {number}"
        start, end = read_date(row.get("start")), read_date(row.get("end"))
        try:
            latitude, longitude = float(row["latitude"]), float(row["longitude"])
        except (KeyError, TypeError, ValueError):
            problems.append(f"{title}: choose the place from the suggestions, so that the app can find its weather.")
            latitude = longitude = 0.0
        if not start or not end:
            problems.append(f"{title}: fill in both dates.")
            continue
        if end < start:
            problems.append(f"{title}: you leave before you arrive. Check the dates.")
            continue
        if segments and start < segments[-1].end:
            problems.append(f"{title}: you arrive before you leave {segments[-1].place}. Check the dates or the order.")
        if segments and start == segments[-1].start:
            problems.append(f"{title}: you arrive here and in {segments[-1].place} on the same day.")
        activities = {}
        for key, count in (row.get("activities") or {}).items():
            if key in LABELS:
                activities[key] = min(max(int(count or 1), 1), MAX_DAYS)
        segments.append(Segment(title, latitude, longitude, start, end, pick(row.get("travel"), TRAVEL, "plane"), activities))
    if segments and (segments[-1].end - segments[0].start).days + 1 > MAX_DAYS:
        problems.append(f"The app plans up to {MAX_DAYS} days at once. Split a longer trip into two.")
    laundry = read_date(form.get("laundry"))
    if laundry and segments and not segments[0].start <= laundry <= segments[-1].end:
        problems.append("The laundry date is outside the trip.")
    if problems:
        raise TripError(problems)
    return Trip(
        segments=segments, cold=bool(form.get("cold")), hot=bool(form.get("hot")),
        walking=pick(form.get("walking"), WALKING, "hours"), style=pick(form.get("style"), STYLES, "balanced"),
        color=pick(form.get("color"), COLOR_LEVELS, "little"), laundry=laundry, spare=bool(form.get("spare")), bag=pick(form.get("bag"), BAGS, "trolley"),
        must_pack=list(form.get("must_pack") or []), leave_home=list(form.get("leave_home") or []),
        example=bool(form.get("example")))


def read_date(text):
    try:
        return date.fromisoformat(str(text))
    except ValueError:
        return None


def pick(value, allowed, default):
    return value if value in allowed else default


def list_days(trip):
    """One Day for each date. A date when you move belongs to the place where you arrive."""
    days = []
    for index, segment in enumerate(trip.segments):
        last = segment.end
        if index + 1 < len(trip.segments) and trip.segments[index + 1].start == last:
            last -= timedelta(days=1)
        for offset in range((last - segment.start).days + 1):
            days.append(Day(segment.start + timedelta(days=offset), index, segment.place, offset == 0))
    return days


def suggest_days(trip, weather):
    """Put the counted activities on days: outdoor ones on the driest, evenings spread out.

    weather[date] is a dictionary of the parts of that day. Returns the days and a list of notes.
    """
    days, notes = list_days(trip), []
    last_day = days[-1]
    for index, segment in enumerate(trip.segments):
        here = [day for day in days if day.segment == index]

        free = list(here)
        for key in NEEDS_DRY_DAY:
            wanted = segment.activities.get(key, 0)
            for _ in range(wanted):
                if not free:
                    notes.append(f"{segment.place}: there are not enough days for every {LABELS[key].lower()} you chose.")
                    break
                best = min(free, key=lambda day: (day.arrival or day is last_day, rain(weather, day), day.date))
                best.daytime = key
                free.remove(best)

        evenings = [key for key, kind in KINDS.items() if kind == "evening" for _ in range(segment.activities.get(key, 0))]
        open_evenings = [day for day in here if not (day is last_day and len(here) > 1)]
        if len(evenings) > len(open_evenings):
            notes.append(f"{segment.place}: there are not enough evenings for everything you chose.")
            evenings = evenings[:len(open_evenings)]
        for number, key in enumerate(evenings):
            position = int((number + 0.5) * len(open_evenings) / len(evenings))
            open_evenings[position].evening = key
    return days, notes


def rain(weather, day):
    return sum(part["rain"] for part in weather[day.date].values())


def apply_changes(days, changes):
    """Use the cells that the traveler changed in the day-by-day table."""
    for day in days:
        change = (changes or {}).get(day.date.isoformat()) or {}
        daytime, evening = change.get("daytime"), change.get("evening")
        if daytime == "city" or KINDS.get(daytime) == "day":
            day.daytime = daytime
        if evening == "free" or KINDS.get(evening) == "evening":
            day.evening = evening
    return days


def daytime_label(day, trip):
    if day.daytime != "city":
        return LABELS[day.daytime]
    return "City day and holy places" if HOLY & set(trip.segments[day.segment].activities) else "City day"


def evening_label(day):
    return "Free evening" if day.evening == "free" else LABELS[day.evening]
