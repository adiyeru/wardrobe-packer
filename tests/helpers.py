from datetime import date, timedelta

import packing
import trip as trips
from weather import PARTS

START = date(2027, 6, 10)


def make_weather(days):
    """days is a list of (morning, afternoon, evening, rain in mm, gusts)."""
    weather = {}
    for number, (*degrees, rain, gust) in enumerate(days):
        weather[START + timedelta(days=number)] = {
            part: {"feels": feels, "rain": rain, "gust": gust, "wet": rain >= 0.5, "source": "forecast", "loaded": None, "hours": []}
            for part, feels in zip(PARTS, degrees)}
    return weather


def make_form(activities, count, **more):
    return {"segments": [{"place": "Testville", "latitude": 1, "longitude": 1, "start": str(START),
                          "end": str(START + timedelta(days=count - 1)), "activities": activities}], **more}


def make_plan(wardrobe, activities, days, **more):
    trip = trips.read_trip(make_form(activities, len(days), **more))
    weather = make_weather(days)
    planned, notes = trips.suggest_days(trip, weather)
    return packing.make_plan(trip, planned, weather, wardrobe, notes)


def names(plan):
    return {item.name for item in plan.packed}


def all_parts(plan):
    return [part for view in packing.day_views(plan) for part in view["parts"]]
