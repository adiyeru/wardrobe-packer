"""Choose a small set of clothes that covers the whole trip, and plan the outfits.

The search goes over the outfits from the hardest to the easiest. At each one it keeps the best
partial plans. A plan costs points for every item it packs and for every rule it bends, so it
prefers to use things again. At the end it tries to leave out each item.
"""

from dataclasses import dataclass, field, replace
from datetime import timedelta

from outfits import (BROKEN, COLD, MISSING, NO_UMBRELLA, NUMBERS, RAIN_READY, SPORTS, WARM_COAT, WINDY, Look, describe, explain,
                     feels_for, list_bases, list_layers, make_occasions, rate_layers)
from trip import daytime_label, evening_label

# Days before washing in a suitcase. In a trolley the values from data/categories.csv are used.
SUITCASE_WEARS = {"top": 1, "under": 2, "legs": 2, "dress": 2, "bottom": 2}
# A suitcase has more room, so each packed item costs less, and repeating an outfit costs more.
ROOM = {"trolley": 1.0, "suitcase": 0.35}
REPEAT = {"trolley": 0.3, "suitcase": 3.0}
PACK_COST = {"top": 1.0, "under": 0.8, "legs": 0.4, "dress": 2.4, "bottom": 1.6, "mid": 1.7, "outer": 3.0, "shoes": 2.6}
BEAM = 20  # partial plans to keep
ORDER = ["hat", "sun_hat", "scarf", "outer", "mid", "top", "dress", "under", "bottom", "legs", "gloves", "shoes",
         "day_bag", "evening_bag", "umbrella", "swimsuit", "cover_up"]


class PlanError(Exception):
    def __init__(self, problems):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass
class State:
    cost: float
    packed: frozenset
    worn: dict  # (item name, laundry period): days
    looks: dict  # occasion number: Look


@dataclass
class Plan:
    trip: object
    days: list
    weather: dict
    items: dict  # the wardrobe, by name
    occasions: list
    looks: dict
    accessories: dict  # slot: item
    carry: dict  # occasion number: rain jacket to carry
    extras: list  # items for pool, spa and sport
    spares: list  # spare clothes, for spills and surprises
    missing: dict  # code or text: days
    notes: list
    packed: list = field(default_factory=list)  # everything on the packing list
    seen: dict = field(default_factory=dict)  # occasion number: outfits already shown by Swap


def for_bag(item, trip):
    """The same item, with the number of days before washing that fits the bag."""
    if trip.bag == "suitcase" and item.slot in SUITCASE_WEARS:
        return replace(item, wears=SUITCASE_WEARS[item.slot])
    return item


def pack_cost(item, trip):
    return PACK_COST[item.slot] * ROOM[trip.bag]


def make_plan(trip, days, weather, wardrobe, notes=()):
    wardrobe = [for_bag(item, trip) for item in wardrobe]
    away = set(trip.leave_home)
    items = [item for item in wardrobe if item.name not in away]
    check_enough(items)
    must = frozenset(item.name for item in items if item.name in set(trip.must_pack))
    occasions = make_occasions(days, weather, trip)
    accessories = choose_accessories(items, trip)

    state = search(occasions, items, trip, accessories, must)
    for name in sorted(state.packed - must):  # try to leave out one item at a time
        fewer = [item for item in items if item.name in state.packed and item.name != name]
        if name in state.packed and has_enough(fewer):
            other = search(occasions, fewer, trip, accessories, must, beam=6)
            if other.cost < state.cost - 0.001:
                state = other

    plan = Plan(trip, days, weather, {item.name: item for item in wardrobe}, occasions, state.looks,
                accessories, {}, [], [], {}, list(notes))
    add_rain_layers(plan, items)
    add_extras(plan, items)
    add_spare(plan, items)
    collect_missing(plan)
    plan.packed = list_packed(plan)
    return plan


def has_enough(items):
    slots = {item.slot for item in items}
    return "shoes" in slots and ({"top", "bottom"} <= slots or "dress" in slots)


def check_enough(items):
    if not has_enough(items):
        raise PlanError(["The app needs at least one top, one bottom (or a dress) and one pair of shoes. "
                         "Add them to your wardrobe, or check the list of things to leave at home."])


def choose_accessories(items, trip):
    """One of each kind. Favorites first, then neutral colors."""
    chosen = {}
    kinds = ("hat", "sun_hat", "scarf", "gloves", "umbrella", "day_bag", "evening_bag", "swimsuit", "cover_up")
    for item in items:
        if item.slot in kinds:
            best = chosen.get(item.slot)
            if best is None or rank(item, trip) < rank(best, trip):
                chosen[item.slot] = item
    return chosen


def rank(item, trip):
    return (item.name not in trip.must_pack, not item.favorite, item.bright, item.pattern != "plain", item.name)


# ---------- the search ----------

def laundry_period(trip, day):
    """0 before the laundry day, 1 after it."""
    return int(trip.laundry is not None and day.date > trip.laundry)


def search(occasions, items, trip, accessories, must, beam=BEAM):
    layer_sets = list_layers(items, must)
    bases = [list_bases(occasion, items, trip) for occasion in occasions]
    order = sorted(range(len(occasions)), key=lambda number: (
        occasions[number].activity not in SPORTS, not occasions[number].evening, occasions[number].coldest, number))
    layer_names = {item.name for item in items if item.slot in ("mid", "outer")}
    memory = {}
    states = [State(0.0, must, {}, {})]
    for number in order:
        occasion = occasions[number]
        found = []
        for state in states:
            packed_layers = state.packed & layer_names
            for base in bases[number]:
                cost = base.penalty + base_cost(base, occasion, state, trip)
                layers, layer_cost = add_layers(number, occasion, base, packed_layers, layer_sets, trip, accessories, memory)
                found.append((state.cost + cost + layer_cost, state, Look(occasion, base, layers)))
        found.sort(key=lambda row: row[0])
        states, known = [], set()
        for cost, state, look in found:
            new = extend(state, number, look, cost, trip)
            key = (new.packed, tuple(sorted((name, len(days)) for name, days in new.worn.items())))
            if key not in known:
                known.add(key)
                states.append(new)
            if len(states) == beam:
                break
    return states[0]


def base_cost(base, occasion, state, trip):
    """Points for packing new items, for wearing things too often and for repeating an outfit."""
    cost, date, period = 0.0, occasion.day.date, laundry_period(trip, occasion.day)
    for item in base.items:
        if item.name not in state.packed:
            cost += pack_cost(item, trip)
        if item.wears:
            days = state.worn.get((item.name, period), ())
            if date not in days and len(days) >= item.wears:
                cost += BROKEN
    body = {item.name for item in base.items if item.slot in ("top", "dress", "bottom")}
    top = base.items[0].name
    if base.items[0].name not in state.packed:  # a little variety: another color than the tops already packed
        cost += REPEAT[trip.bag] * (base.items[0].color in {look.base.items[0].color for look in state.looks.values()})
    for look in state.looks.values():
        other = {item.name for item in look.base.items if item.slot in ("top", "dress", "bottom")}
        if look.occasion.day.date == date:
            if look.base.items[0].name == top:  # change the top for an evening out
                cost += 8 if {look.occasion.activity, occasion.activity} & (SPORTS | {"beach"}) else 0.8
        elif body == other:
            cost += REPEAT[trip.bag]
    return cost


def add_layers(number, occasion, base, packed, layer_sets, trip, accessories, memory):
    """The best layers for each part of the day, coldest part first."""
    key = (number, round(base.clo, 2), base.patterns, base.brights, packed)
    if key in memory:
        return memory[key]
    layers, total, first = {}, 0.0, None
    for part, weather in sorted(occasion.parts, key=lambda row: row[1]["feels"]):
        best = None
        for layer_set in layer_sets:
            rated = rate_layers(layer_set, base, occasion, weather, trip, accessories)
            cost = rated.penalty + sum(pack_cost(item, trip) for item in layer_set if item.name not in packed)
            if first is not None:  # keep using what was chosen for the coldest part
                cost += sum(1.0 if item.slot == "outer" else 0.4 for item in layer_set if item not in first)
            if best is None or cost < best[0] - 1e-9:
                best = (cost, rated)
        total += best[0]
        layers[part] = best[1]
        packed = packed | {item.name for item in best[1].items}
        first = first if first is not None else best[1].items
    layers = {part: layers[part] for part, _ in occasion.parts}
    memory[key] = layers, total
    return memory[key]


def extend(state, number, look, cost, trip):
    worn, period = dict(state.worn), laundry_period(trip, look.occasion.day)
    for item in look.base.items:
        if item.wears:
            worn[item.name, period] = worn.get((item.name, period), frozenset()) | {look.occasion.day.date}
    return State(cost, state.packed | {item.name for item in look.items}, worn, {**state.looks, number: look})


# ---------- extra things ----------

def add_rain_layers(plan, items):
    """Hikes, bike rides and boat trips always carry a rain jacket. On other day trips an umbrella is enough."""
    shells = sorted((item for item in items if item.slot == "outer" and item.rain), key=lambda item: (-item.rain, item.clo, item.name))
    for number, occasion in enumerate(plan.occasions):
        if occasion.evening or occasion.activity not in RAIN_READY:
            continue
        if any(item.rain for item in plan.looks[number].items if item.slot == "outer"):
            continue
        if occasion.activity not in NO_UMBRELLA | {"boat_trip"} and "umbrella" in plan.accessories:
            continue
        if shells:
            plan.carry[number] = shells[0]
        else:
            note_missing(plan, "rain_layer", occasion.day)


def add_extras(plan, items):
    chosen = {key for segment in plan.trip.segments for key in segment.activities}
    used = {item.name for look in plan.looks.values() for item in look.items}

    def best(categories, unused=False):
        options = [item for category in categories for item in items if item.category == category]
        if unused:
            options.sort(key=lambda item: item.name in used)
        return options[0] if options else None

    if chosen & {"pool", "spa", "beach"}:
        if "swimsuit" not in plan.accessories:
            plan.missing["swimsuit"] = []
        plan.extras += [plan.accessories.get("swimsuit"), best(["flip_flops", "sandals"]), plan.accessories.get("cover_up")]
    if chosen & {"gym", "running"}:
        shoes = best(["sport_shoes"])
        if not shoes:
            plan.missing["sport_shoes"] = []
        plan.extras += [best(["tshirt", "tank_top"], unused=True), best(["sport_trousers", "shorts"]), shoes]
    plan.extras = list(dict.fromkeys(item for item in plan.extras if item))


def add_spare(plan, items):
    """A spare top when asked for, and in a suitcase always a spare top and a spare pair of trousers."""
    if not plan.trip.spare and plan.trip.bag != "suitcase":
        return
    packed = {item.name for item in list_packed(plan)}
    coldest = min(occasion.coldest for occasion in plan.occasions)
    wanted = [("top", ())] + ([("bottom", ("shorts",) if coldest < 20 else ())] if plan.trip.bag == "suitcase" else [])
    for slot, too_light in wanted:
        options = [item for item in items if item.slot == slot and item.name not in packed and not item.sporty]
        options = [item for item in options if item.category not in too_light and (item.category != "tank_top" or coldest >= 18)] or options
        if options:
            plan.spares.append(min(options, key=lambda item: (
                not item.favorite, item.bright, item.pattern != "plain", -item.formality, item.name)))


def note_missing(plan, code, day):
    days = plan.missing.setdefault(code, [])
    if day not in days:
        days.append(day)


def collect_missing(plan):
    for number, look in sorted(plan.looks.items()):
        for code in sorted(look.missing):
            note_missing(plan, code, look.occasion.day)
    cold = [day for day in plan.days if any(feels_for(plan.trip, part["feels"]) < COLD for part in plan.weather[day.date].values())]
    if cold:
        for slot, name in (("hat", "Warm hat"), ("scarf", "Scarf"), ("gloves", "Gloves")):
            if slot not in plan.accessories:
                plan.missing[name] = cold
    for words, days, wears in worn_too_often(plan):
        count = -(-len(days) // wears)  # rounded up
        plan.missing[count_words(count, words).replace(" ", " more ", 1)] = sorted(days, key=lambda day: day.date)


def worn_too_often(plan):
    """Rows of (what, the days without a clean one, days that one item stays fresh)."""
    words = {"top": "top", "under": "thermal top", "bottom": "pair of trousers", "dress": "dress", "legs": "pair of tights"}
    worn = {}
    for look in plan.looks.values():
        for item in look.base.items:
            if item.wears:
                worn.setdefault((item.name, laundry_period(plan.trip, look.occasion.day)), {})[look.occasion.day.date] = look.occasion.day
    over = {}
    for (name, _), days in worn.items():
        item = plan.items[name]
        extra = [days[date] for date in sorted(days)][item.wears:]
        if extra:
            over.setdefault((words[item.slot], item.wears), []).extend(extra)
    return [(what, days, wears) for (what, wears), days in sorted(over.items())]


# ---------- swap ----------

def swap(plan, number):
    """Show the next best outfit, using only what is already packed.

    There are three ways, from best to worst: a new combination, a trade with another day, and
    wearing something one more time than planned. Returns a sentence about what happened.
    """
    current = plan.looks[number]
    seen = plan.seen.setdefault(number, [])
    if outfit_key(current) not in seen:
        seen.append(outfit_key(current))
    options = find_swaps(plan, number)
    fresh = [option for option in options if option[1] not in seen]
    if not fresh:  # everything was shown, so start again from the best one
        fresh = [option for option in options if option[1] != outfit_key(current)]
        seen.clear()
    if not fresh:
        return "Nothing else that you packed fits here."
    _, key, changes, message = fresh[0]
    seen.append(key)
    plan.looks.update(changes)
    return message


def find_swaps(plan, number):
    """Rows of (points, outfit, {occasion number: new look}, message), best first."""
    found = {}

    def offer(points, look, changes, message):
        key = outfit_key(look)
        if key not in found or points < found[key][0]:
            found[key] = (points, key, changes, message)

    current = plan.looks[number]
    for points, look in rate_packed(plan, number, {number}):
        repeat = points - look.penalty >= BROKEN
        offer(points, look, {number: look},
              "Swapped. Something here is worn one more day than planned." if repeat
              else "Swapped." if len(look.occasion.parts) == 1 else "Swapped for the whole day.")
    for other, theirs in plan.looks.items():
        if other == number or outfit_key(theirs) == outfit_key(current):
            continue
        mine = find_look(plan, number, {number, other}, outfit_key(theirs))
        yours = find_look(plan, other, {number, other}, outfit_key(current))
        if mine and yours and mine[0] < BROKEN and yours[0] < BROKEN:
            day = theirs.occasion.day.date
            offer(mine[0] + max(yours[0] - theirs.penalty, 0) + 1, mine[1], {number: mine[1], other: yours[1]},
                  f"Traded outfits with {day:%A} {day.day} {day:%B}.")
    return sorted(found.values(), key=lambda option: (option[0], sorted(option[1])))


def find_look(plan, number, without, key):
    options = [option for option in rate_packed(plan, number, without) if outfit_key(option[1]) == key]
    return min(options, key=lambda option: option[0], default=None)


def rate_packed(plan, number, without):
    """Every outfit from the packed things that meets the needs of this occasion: rows of (points, look).

    What is worn on the other occasions counts, except for those in `without`.
    """
    occasion = plan.occasions[number]
    items = [item for item in plan.packed if item.slot in PACK_COST]
    others = State(0.0, frozenset(item.name for item in items), {}, {})
    for index, look in plan.looks.items():
        if index not in without:
            others = extend(others, index, look, 0, plan.trip)
    layer_sets, memory, rows = list_layers(items, {item.name for item in items}), {}, []
    for base in list_bases(occasion, items, plan.trip, keep=400):
        layers, _ = add_layers(number, occasion, base, others.packed, layer_sets, plan.trip, plan.accessories, memory)
        look = Look(occasion, base, layers)
        worse = look.penalty >= 10 and look.penalty > plan.looks[number].penalty + 5
        if not worse and not look.missing - plan.looks[number].missing:
            rows.append((look.penalty + base_cost(base, occasion, others, plan.trip), look))
    return rows


def worn_extra(plan):
    """(item name, date) for every day on which something is worn after it should be washed."""
    worn = {}
    for look in plan.looks.values():
        for item in look.base.items:
            if item.wears:
                key = item.name, laundry_period(plan.trip, look.occasion.day)
                worn.setdefault(key, set()).add(look.occasion.day.date)
    return {(name, date) for (name, _), dates in worn.items() for date in sorted(dates)[plan.items[name].wears:]}


def outfit_key(look):
    return frozenset(item.name for item in look.base.items if item.slot not in ("under", "legs"))


# ---------- for the page ----------

def accessories_for(plan, occasion, part, weather):
    """Hat, scarf, gloves, umbrella and bag for one part of the day."""
    have, chosen = plan.accessories, []
    degrees = feels_for(plan.trip, weather["feels"])
    if degrees < COLD:
        chosen += [have.get("hat"), have.get("scarf"), have.get("gloves")]
    elif occasion.holy:
        chosen.append(have.get("scarf"))
    if degrees >= 24 and not weather["wet"] and part != "evening" and occasion.activity not in ("cycling", "bike_tour"):
        chosen.append(have.get("sun_hat"))
    if needs_umbrella(plan, occasion, weather):
        chosen.append(have.get("umbrella"))
    chosen.append(have.get("evening_bag") if occasion.evening else have.get("day_bag"))
    return [item for item in chosen if item]


def needs_umbrella(plan, occasion, weather):
    return (weather["wet"] and weather["gust"] < WINDY and occasion.activity not in NO_UMBRELLA and "umbrella" in plan.accessories)


def list_packed(plan):
    """Everything on the packing list, in the order of getting dressed."""
    found = {}
    for number, look in plan.looks.items():
        for item in look.items:
            found[item.name] = item
        for part, weather in look.occasion.parts:
            for item in accessories_for(plan, look.occasion, part, weather):
                found[item.name] = item
    for item in [*plan.carry.values(), *plan.extras, *plan.spares]:
        if item:
            found[item.name] = item
    for name in plan.trip.must_pack:
        if name in plan.items and name not in plan.trip.leave_home:
            found[name] = plan.items[name]
    if "umbrella" in plan.accessories and any(
            part["wet"] or part.get("chance", 0) >= 15 or occasion.activity in RAIN_READY
            for occasion in plan.occasions for _, part in occasion.parts):
        found[plan.accessories["umbrella"].name] = plan.accessories["umbrella"]
    return sorted(found.values(), key=lambda item: (ORDER.index(item.slot), item.name))


NEEDS = [
    ("outer", lambda item: item.clo >= WARM_COAT, "warm coat"),
    ("outer", lambda item: item.clo < WARM_COAT and item.rain, "rain jacket"),
    ("outer", lambda item: item.clo < WARM_COAT and not item.rain, "light jacket"),
    ("mid", lambda item: True, "warm layer"),
    ("top", lambda item: True, "top"),
    ("under", lambda item: True, "thermal top"),
    ("dress", lambda item: True, "dress"),
    ("bottom", lambda item: item.slot == "bottom" and item.category not in ("skirt", "shorts"), "pair of trousers"),
    ("bottom", lambda item: item.category == "skirt", "skirt"),
    ("bottom", lambda item: item.category == "shorts", "pair of shorts"),
    ("legs", lambda item: True, "pair of tights"),
    ("shoes", lambda item: True, "pair of shoes"),
]


def packing_list(plan):
    """Rows of (general need, the items that cover it)."""
    items, rows = plan.packed, []
    for slot, fits, words in NEEDS:
        matching = [item for item in items if item.slot == slot and fits(item)]
        if matching:
            rows.append((count_words(len(matching), words), matching))
    for title, slots in (("For the cold", ("hat", "scarf", "gloves")), ("For the sun", ("sun_hat",)),
                         ("For the rain", ("umbrella",)), ("Bags", ("day_bag", "evening_bag")),
                         ("For swimming", ("swimsuit", "cover_up"))):
        matching = [item for item in items if item.slot in slots]
        if matching:
            rows.append((title, matching))
    return rows


def count_words(count, words):
    number = NUMBERS.get(count, str(count)).capitalize()
    if count == 1:
        return f"{number} {words}"
    if words.startswith("pair "):
        return f"{number} pairs {words[5:]}"
    return f"{number} {words}{'es' if words.endswith('s') else 's'}"


def wear_on_the_way(plan):
    """Names of the bulkiest coat and shoes, to wear on the journey instead of packing. No need for that in a car."""
    if plan.trip.segments[0].travel == "car":
        return set()
    outfit = plan.looks[0].items
    coats = [item for item in outfit if item.slot == "outer"]
    shoes = [item for item in plan.packed if item.slot == "shoes" and item.comfort >= 2]
    bulky = {"hiking_shoes": 3, "boots": 2, "sneakers": 1, "sport_shoes": 1}
    names = {item.name for item in coats}
    if shoes:
        names.add(max(shoes, key=lambda item: (bulky.get(item.category, 0), item.name)).name)
    return names


def basics(plan):
    """Things that are not in the wardrobe table."""
    days = len(plan.days)
    if plan.trip.laundry:
        before = sum(day.date <= plan.trip.laundry for day in plan.days)
        days = max(before, days - before)
    return [f"Underwear: {days + 1}", f"Socks: {days + 1} pairs", "Sleepwear", "Toiletries", "Chargers and documents"]


def missing_list(plan):
    """Rows of (what is missing, when, how to solve it)."""
    rows = []
    for code, days in plan.missing.items():
        title, solution = MISSING.get(code, (code[0].upper() + code[1:], ""))
        if " more " in code:
            solution = "add it to your wardrobe, or plan laundry during the trip"
        elif not solution:
            solution = "add it to your wardrobe if you own one"
        rows.append((title, when(days), solution))
    return rows


def when(days):
    if not days:
        return ""
    names = [f"{day.place}, {day.date:%a} {day.date.day} {day.date:%b}" for day in days]
    return "; ".join(names) if len(names) <= 3 else "; ".join(names[:2]) + f" and {len(names) - 2} more days"


def day_views(plan):
    """Everything the page shows for each day."""
    views, extra_days = [], worn_extra(plan)
    for day in plan.days:
        parts = []
        for number, occasion in enumerate(plan.occasions):
            if occasion.day is not day:
                continue
            look, before = plan.looks[number], None
            for part, weather in occasion.parts:
                extra = accessories_for(plan, occasion, part, weather)
                items = [*look.base.items, *look.layers[part].items, *extra]
                items.sort(key=lambda item: ORDER.index(item.slot))
                again = [item.name for item in look.base.items if (item.name, day.date) in extra_days]
                parts.append({
                    "part": part, "again": again, "number": number, "weather": weather, "items": items,
                    "general": describe(items),
                    "why": explain(look, part, weather, before, needs_umbrella(plan, occasion, weather)),
                    "carry": plan.carry.get(number),
                    "title": evening_label(day) if part == "evening" else daytime_label(day, plan.trip),
                })
                before = look.layers[part]
        views.append({"day": day, "parts": parts, "laundry": plan.trip.laundry == day.date})
    return views
