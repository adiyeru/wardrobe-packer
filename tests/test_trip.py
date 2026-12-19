import pytest
from helpers import START, make_form, make_weather

import trip as trips


def read_problems(form):
    with pytest.raises(trips.TripError) as error:
        trips.read_trip(form)
    return "\n".join(error.value.problems)


def test_moving_day_belongs_to_the_new_place(example):
    days = trips.list_days(trips.read_trip(example))
    assert [day.place for day in days] == ["Florence"] * 3 + ["Milan"] * 3
    assert [day.arrival for day in days] == [True, False, False, True, False, False]


def test_hike_gets_the_driest_day():
    trip = trips.read_trip(make_form({"hike": 1}, 4))
    days, notes = trips.suggest_days(trip, make_weather([(9, 9, 9, 0, 5), (9, 9, 9, 6, 5), (9, 9, 9, 0, 5), (9, 9, 9, 0, 5)]))
    assert [day.daytime for day in days] == ["city", "city", "hike", "city"]
    assert notes == []


def test_too_many_activities_give_a_note():
    trip = trips.read_trip(make_form({"hike": 5, "restaurant": 5}, 2))
    days, notes = trips.suggest_days(trip, make_weather([(9, 9, 9, 0, 5)] * 2))
    assert len(notes) == 2 and all(day.daytime == "hike" for day in days)


def test_changed_days_are_used():
    trip = trips.read_trip(make_form({"opera": 1}, 3))
    days, _ = trips.suggest_days(trip, make_weather([(9, 9, 9, 0, 5)] * 3))
    trips.apply_changes(days, {str(day.date): {"daytime": "city", "evening": "free"} for day in days})
    trips.apply_changes(days, {str(START): {"evening": "opera", "daytime": "nonsense"}})
    assert [day.evening for day in days] == ["opera", "free", "free"]
    assert days[0].daytime == "city"


def test_form_problems_are_explained():
    assert "at least one place" in read_problems({})
    form = make_form({}, 3)
    del form["segments"][0]["latitude"]
    assert "choose the place from the suggestions" in read_problems(form)
    form = make_form({}, 3)
    form["segments"][0]["end"] = "2027-06-01"
    assert "leave before you arrive" in read_problems(form)
    assert "up to 21 days" in read_problems(make_form({}, 30))
    assert "laundry date" in read_problems(make_form({}, 3, laundry="2028-01-01"))


def test_every_trip_type_uses_known_activities():
    for _, activities in trips.TRIP_TYPES.values():
        assert set(activities) <= set(trips.LABELS)
