import pytest
from helpers import START, all_parts, make_plan, names

import packing
import trip as trips
import weather
from outfits import needed_clo

COOL = (9, 13, 10, 0, 10)
HOT = (22, 29, 25, 0, 10)
FREEZING = (-2, 4, 0, 0, 8)


@pytest.fixture
def florence_milan(example, wardrobe):
    trip = trips.read_trip(example)
    found = weather.get_weather(trip, trips.list_days(trip))
    days, notes = trips.suggest_days(trip, found)
    return packing.make_plan(trip, days, found, wardrobe, notes)


def test_warmth_needed():
    assert needed_clo(30) == 0.09
    assert needed_clo(0) > needed_clo(10) > needed_clo(20)


def test_example_needs_nothing_more_and_no_fleece(florence_milan):
    assert packing.missing_list(florence_milan) == []
    assert "Grey fleece" not in names(florence_milan)
    assert len(florence_milan.packed) <= 20


def test_list_and_outfits_match(florence_milan):
    worn = {item.name for part in all_parts(florence_milan) for item in part["items"]}
    assert worn == names(florence_milan)


def test_every_day_has_three_parts(florence_milan):
    for view in packing.day_views(florence_milan):
        assert [part["part"] for part in view["parts"]] == ["morning", "afternoon", "evening"]


def test_nothing_is_worn_too_often(florence_milan, wardrobe):
    assert packing.worn_extra(florence_milan) == set()
    plan = make_plan(wardrobe, {"walking_tour": 1, "restaurant": 2}, [COOL] * 8)
    assert packing.worn_extra(plan) == set()


def test_same_input_gives_the_same_plan(wardrobe):
    first, second = (make_plan(wardrobe, {"museum": 1, "hike": 1}, [COOL] * 4) for _ in range(2))
    assert [part["items"] for part in all_parts(first)] == [part["items"] for part in all_parts(second)]


def test_warm_clothes_come_off_indoors(florence_milan):
    for look in florence_milan.looks.values():
        assert look.base.clo <= 0.41


def test_no_warm_coat_on_a_mild_day(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [(14, 18, 15, 0, 10)] * 3)
    assert "Black wool coat" not in names(plan)


def test_hot_days(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [HOT] * 3)
    assert not any(item.slot in ("outer", "mid", "under") for item in plan.packed)
    assert not any(item.category == "boots" for item in plan.packed)


def test_rainy_day_has_an_umbrella_and_shoes_for_rain(wardrobe):
    plan = make_plan(wardrobe, {"museum": 1}, [(8, 11, 9, 4, 10)] * 2)
    assert "Navy umbrella" in names(plan)
    assert all(item.rain for part in all_parts(plan) for item in part["items"] if item.slot == "shoes")


def test_strong_wind_gets_a_windproof_jacket(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [(12, 15, 13, 3, 50)] * 2)
    assert "Green rain jacket" in names(plan)


def test_holy_places_are_covered(wardrobe):
    plan = make_plan(wardrobe, {"church": 1}, [HOT] * 3)
    worn = {item.category for part in all_parts(plan) for item in part["items"]}
    assert not worn & {"tank_top", "shorts"}


def test_hike(wardrobe):
    plan = make_plan(wardrobe, {"hike": 1}, [COOL] * 3)
    hikes = [part for part in all_parts(plan) if part["title"] == "Full-day hike"]
    worn = {item.category for part in hikes for item in part["items"]}
    assert not worn & {"jeans", "skirt", "dress", "dress_shoes", "sandals"}
    assert "Green rain jacket" in names(plan)


def test_evening_out_is_dressier(wardrobe):
    plan = make_plan(wardrobe, {"opera": 1}, [COOL] * 3)
    evening, = [part for part in all_parts(plan) if part["title"] == "Opera or ballet"]
    assert all(item.formality >= 2 for item in evening["items"] if item.slot in ("top", "dress"))


def test_fine_dining_is_the_dressiest(wardrobe):
    plan = make_plan(wardrobe, {"fine_dining": 1}, [COOL] * 3)
    dinner, = [part for part in all_parts(plan) if part["title"] == "Fine dining or Michelin star"]
    clothes = [item for item in dinner["items"] if item.slot in ("top", "dress", "bottom", "shoes")]
    assert all(item.formality >= 2 and item.category not in ("jeans", "sneakers", "shorts", "tank_top") for item in clothes)


def test_fine_dining_says_what_is_missing(wardrobe):
    few = [item for item in wardrobe if item.name in ("White T-shirt", "Blue jeans", "White sneakers")]
    missing = {row[0] for row in packing.missing_list(make_plan(few, {"fine_dining": 1}, [HOT] * 2))}
    assert {"Something dressier", "A dress or smart trousers", "Dressy shoes"} <= missing


def test_bike_tour(wardrobe):
    plan = make_plan(wardrobe, {"bike_tour": 1}, [(12, 16, 13, 3, 10)] * 2)
    tour = [part for part in all_parts(plan) if part["title"] == "Bike tour" and part["part"] != "evening"]
    worn = {item.category for part in tour for item in part["items"]}
    assert not worn & {"skirt", "dress", "sandals", "flip_flops", "dress_shoes", "umbrella"}
    assert "Green rain jacket" in names(plan)


def test_winery_is_not_sportswear(wardrobe):
    plan = make_plan(wardrobe, {"winery": 1}, [COOL] * 2)
    tour = [part for part in all_parts(plan) if part["title"] == "Winery or wine tasting"]
    assert tour and not any(item.sporty for part in tour for item in part["items"])


def test_work_clothes(wardrobe):
    plan = make_plan(wardrobe, {"meetings": 2}, [COOL] * 3)
    for part in all_parts(plan):
        if part["title"] == "Meetings":
            assert all(item.formality >= 2 for item in part["items"] if item.slot in ("top", "dress", "bottom", "shoes"))


def test_fleece_in_the_city_only_without_another_choice(wardrobe):
    without = [item for item in wardrobe if item.slot != "mid" or item.category == "fleece"]
    plan = make_plan(without, {"walking_tour": 1}, [FREEZING] * 2)
    assert "Grey fleece" in names(plan)
    assert "Grey fleece" not in names(make_plan(wardrobe, {"walking_tour": 1}, [FREEZING] * 2))


def test_walking_most_of_the_day_needs_comfortable_shoes(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [HOT] * 3, walking="most")
    assert all(item.comfort == 3 for part in all_parts(plan) for item in part["items"] if item.slot == "shoes")


def test_neutral_colors(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1, "restaurant": 1}, [COOL] * 4, color="neutral")
    for look in plan.looks.values():
        assert not any(item.bright for item in look.items)


def test_getting_cold_quickly_means_warmer(wardrobe):
    def warmth(**about):
        plan = make_plan(wardrobe, {"walking_tour": 1}, [COOL] * 2, **about)
        return sum(item.clo for part in all_parts(plan) for item in part["items"] if item.slot in ("top", "under", "dress", "mid", "outer"))
    assert warmth(cold=True) > warmth() >= warmth(hot=True)


def test_must_pack_and_leave_home(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [COOL] * 3, must_pack=["Floral blouse"], leave_home=["Black jeans", "Navy umbrella"])
    assert "Floral blouse" in names(plan)
    assert not {"Black jeans", "Navy umbrella"} & names(plan)


def test_spare_top(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [COOL] * 2, spare=True)
    spare, = plan.spares
    assert spare.slot == "top" and spare.name in names(plan)


def test_suitcase_wears_tops_once(wardrobe):
    days, activities = [COOL] * 4, {"walking_tour": 1, "restaurant": 1}
    trolley = make_plan(wardrobe, activities, days)
    suitcase = make_plan(wardrobe, activities, days, bag="suitcase")
    assert packing.worn_extra(suitcase) == set()
    worn = [item.name for look in suitcase.looks.values() for item in look.base.items if item.slot == "top"]
    tops = {}
    for look in suitcase.looks.values():
        for item in look.base.items:
            if item.slot == "top":
                tops.setdefault(item.name, set()).add(look.occasion.day.date)
    assert all(len(dates) == 1 for dates in tops.values())
    assert len(suitcase.packed) > len(trolley.packed)


def test_suitcase_bottoms_twice(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [COOL] * 6, bag="suitcase")
    days = {}
    for look in plan.looks.values():
        for item in look.base.items:
            if item.slot == "bottom":
                days.setdefault(item.name, set()).add(look.occasion.day.date)
    assert days and all(len(dates) <= 2 for dates in days.values())


def test_suitcase_has_evening_shoes(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1, "restaurant": 1}, [COOL] * 3, bag="suitcase", walking="most")
    dinner, = [part for part in all_parts(plan) if part["title"] == "Restaurant"]
    shoes, = [item for item in dinner["items"] if item.slot == "shoes"]
    assert shoes.formality >= 2


def test_suitcase_has_a_spare_top_and_trousers(wardrobe):
    plan = make_plan(wardrobe, {"walking_tour": 1}, [COOL] * 3, bag="suitcase")
    assert sorted(item.slot for item in plan.spares) == ["bottom", "top"]
    assert {item.name for item in plan.spares} <= names(plan)


def test_suitcase_repeats_outfits_less(wardrobe):
    def repeats(plan):
        bodies = [frozenset(i.name for i in look.base.items if i.slot in ("top", "dress", "bottom")) for look in plan.looks.values()]
        return len(bodies) - len(set(bodies))
    days, activities = [COOL] * 6, {"walking_tour": 1}
    assert repeats(make_plan(wardrobe, activities, days, bag="suitcase")) <= repeats(make_plan(wardrobe, activities, days))


def test_laundry_packs_less(wardrobe):
    days, activities = [COOL] * 8, {"walking_tour": 1}
    with_laundry = make_plan(wardrobe, activities, days, laundry=str(START.replace(day=13)))
    assert len(with_laundry.packed) < len(make_plan(wardrobe, activities, days).packed)


def test_swimming_and_sport_add_their_own_clothes(wardrobe):
    plan = make_plan(wardrobe, {"pool": 1, "gym": 1}, [COOL] * 2)
    assert {"Black swimsuit", "Flip-flops", "Running shoes", "Grey leggings"} <= names(plan)


def test_large_wardrobe_uses_things_from_the_end_of_the_table(wardrobe):
    from dataclasses import replace
    thin = [replace(item, name=f"Vest {number}", clo=0.09) for number in range(30) for item in wardrobe if item.slot == "mid"][:30]
    rest = [item for item in wardrobe if item.slot != "mid"]
    warm = [item for item in wardrobe if item.name == "Thick cream sweater"]
    plan = make_plan(rest + thin + warm, {"walking_tour": 1}, [FREEZING] * 2)
    assert "Thick cream sweater" in names(plan)


def test_small_wardrobe_still_gives_a_plan(wardrobe):
    few = [item for item in wardrobe if item.name in ("White T-shirt", "Blue jeans", "White sneakers")]
    plan = make_plan(few, {"restaurant": 1}, [(5, 9, 6, 2, 10)] * 5)
    missing = {row[0] for row in packing.missing_list(plan)}
    assert {"Something warmer", "Something dressier", "Shoes for rain", "Umbrella or rain jacket", "Warm hat"} <= missing
    assert any("more tops" in what for what in missing)


def test_empty_wardrobe_gives_a_message(wardrobe):
    with pytest.raises(packing.PlanError, match="at least one top"):
        make_plan([item for item in wardrobe if item.slot != "shoes"], {}, [COOL])


def test_swap_changes_the_outfit_but_not_the_list(florence_milan):
    before = list(florence_milan.packed)
    for number in florence_milan.looks:
        old = packing.outfit_key(florence_milan.looks[number])
        packing.swap(florence_milan, number)
        assert packing.outfit_key(florence_milan.looks[number]) != old
        assert not florence_milan.looks[number].missing
    assert florence_milan.packed == before
    for part in all_parts(florence_milan):
        assert {item.name for item in part["items"]} <= names(florence_milan)


def test_swap_with_nothing_else_to_offer(wardrobe):
    few = [item for item in wardrobe if item.name in ("White T-shirt", "Blue jeans", "White sneakers")]
    plan = make_plan(few, {}, [HOT])
    assert "Nothing else" in packing.swap(plan, 0)
