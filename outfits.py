"""Rules for one outfit: warmth, rain, comfort, activity and style.

Every rule gives penalty points. A small penalty is a matter of taste. A penalty of BROKEN
or more means that a real need is not met, and then the outfit also carries a "missing" code,
so that the page can say what would solve it.
"""

from dataclasses import dataclass, field
from itertools import combinations

from trip import HOLY, LABELS

BROKEN = 20
WARM_COAT = 0.5  # clo. Only for 12 degrees and colder
COAT_LIMIT = 12
COLD = 9  # below this: hat, scarf and gloves
WINDY = 35  # km/h. An umbrella does not work above this
ACCESSORY_CLO = {"hat": 0.06, "scarf": 0.05, "gloves": 0.05}
INDOOR_CLO = 0.41  # the most to wear in a heated room

BRIGHT_LIMIT = {"neutral": 0, "little": 1, "lot": 2}
WALK_COMFORT = {"little": 1, "hours": 2, "most": 3}

SHOWS = {"theater", "opera"}
DRESSY_EVENINGS = {"restaurant", "fine_dining", "theater", "opera"}
STRICT = SHOWS | {"fine_dining"}  # no tank tops, shorts or flip-flops
WORK = {"meetings", "conference"}
SPORTS = {"hike", "cycling"}
NO_UMBRELLA = SPORTS | {"bike_tour"}
GRIP = {"hike", "easy_walk", "viewpoint", "countryside"}
CITY_LIKE = {"city", "nearby_town", "vineyard", "winery"} | WORK
RAIN_READY = {"hike", "cycling", "bike_tour", "winery", "boat_trip", "nearby_town", "countryside", "vineyard"}

MISSING = {
    "warm": ("Something warmer", "add a warm layer or a warmer coat"),
    "rain_shoes": ("Shoes for rain", "add a pair with rain 1 or 2"),
    "rain_layer": ("Rain jacket", "add a jacket with rain 1 or 2"),
    "umbrella": ("Umbrella or rain jacket", "add one of them"),
    "walking_shoes": ("Comfortable walking shoes", "add a pair with a higher comfort value"),
    "closed_shoes": ("Closed shoes", "add sneakers or boots"),
    "grip_shoes": ("Shoes with good grip", "add hiking shoes or sports shoes"),
    "sport_clothes": ("Sports trousers", "add sport_trousers, or shorts for warm days"),
    "dressy": ("Something dressier", "add a shirt, blouse or dress with formality 2 or 3"),
    "bike_clothes": ("Trousers for a bike tour", "add trousers or jeans"),
    "fine_bottom": ("A dress or smart trousers", "add a dress, skirt or trousers with formality 2 or 3"),
    "fine_shoes": ("Dressy shoes", "add a pair with formality 2 or 3"),
    "smart": ("Smart work clothes", "add a shirt, trousers and shoes with formality 2"),
    "covered": ("Clothes that cover shoulders and knees", "add a top with sleeves and long trousers"),
    "city_clothes": ("Everyday clothes", "fleece or sportswear was used, because nothing else fit"),
    "long_trousers": ("Long trousers", "add jeans or trousers"),
    "swimsuit": ("Swimsuit", "add a swimsuit"),
    "sport_shoes": ("Sports shoes", "add sport_shoes"),
}


@dataclass
class Occasion:
    """One outfit to plan: the daytime of a day, or an evening out."""

    day: object
    activity: str
    evening: bool
    parts: list  # (name of the part, its weather)
    holy: bool
    comfort: int
    fresh: bool = False  # a free evening after sport or the beach, when people change clothes

    @property
    def coldest(self):
        return min(weather["feels"] for _, weather in self.parts)

    @property
    def warmest(self):
        return max(weather["feels"] for _, weather in self.parts)

    @property
    def wet(self):
        return any(weather["wet"] for _, weather in self.parts)


@dataclass
class Base:
    """What stays on all day: top and bottom, or a dress, with shoes and anything under them."""

    items: tuple
    penalty: float
    missing: frozenset
    clo: float = 0
    patterns: int = 0
    brights: int = 0

    def get(self, slot):
        return next((item for item in self.items if item.slot == slot), None)


@dataclass
class Layers:
    """What goes over the base in one part of the day."""

    items: tuple
    penalty: float
    missing: frozenset
    gap: float  # clo above (+) or below (-) the ideal


@dataclass
class Look:
    occasion: Occasion
    base: Base
    layers: dict = field(default_factory=dict)  # part: Layers

    @property
    def penalty(self):
        return self.base.penalty + sum(layers.penalty for layers in self.layers.values())

    @property
    def missing(self):
        return self.base.missing.union(*(layers.missing for layers in self.layers.values()))

    @property
    def items(self):
        found = {item.name: item for item in self.base.items}
        for layers in self.layers.values():
            found.update({item.name: item for item in layers.items})
        return list(found.values())


def make_occasions(days, weather, trip):
    occasions = []
    for day in days:
        parts = weather[day.date]
        chosen = set(trip.segments[day.segment].activities)
        holy = day.daytime == "city" and bool(HOLY & chosen)
        change = day.daytime in SPORTS | {"beach"}
        daytime = ["morning", "afternoon"] + (["evening"] if day.evening == "free" and not change else [])
        comfort = 3 if day.daytime in SPORTS else WALK_COMFORT[trip.walking]
        if day.arrival or day.daytime in WORK:
            comfort = max(comfort, 2)
        if day.daytime == "beach":
            comfort = 1
        occasions.append(Occasion(day, day.daytime, False, [(part, parts[part]) for part in daytime], holy, comfort))
        if day.evening != "free":
            occasions.append(Occasion(day, day.evening, True, [("evening", parts["evening"])], False, 1))
        elif change:
            occasions.append(Occasion(day, "city", False, [("evening", parts["evening"])], False, 1, fresh=True))
    return occasions


def feels_for(trip, degrees):
    """Someone who only gets cold quickly dresses as if it were 3 degrees colder, and the other way round."""
    if trip.cold and not trip.hot:
        return degrees - 3
    if trip.hot and not trip.cold:
        return degrees + 3
    return degrees


def needed_clo(degrees, activity="city"):
    """Tuned on the recommendations of 02ws for one winter week in Jerusalem."""
    clo = 1.73 - 0.07 * degrees
    if activity in SPORTS:
        clo -= 0.20  # moving keeps you warm
    return max(clo, 0.09)


# ---------- the base ----------

def rate_item(item, occasion, trip):
    """Penalty and missing codes for one item of the base, without looking at the others."""
    penalty, missing = -0.4 if item.favorite else 0.0, set()
    activity, slot = occasion.activity, item.slot
    cold, warm = occasion.coldest, occasion.warmest

    def need(code, points=BROKEN):
        nonlocal penalty
        penalty += points
        missing.add(code)

    # Holy places, shows and work
    if slot == "top" and item.category == "tank_top":
        if occasion.holy or activity in STRICT or activity in WORK:
            need("covered" if occasion.holy else "dressy", 2 * BROKEN)
        elif cold < 20:
            penalty += 6
    if item.category == "shorts":
        if occasion.holy or activity in STRICT or activity in WORK:
            need("covered" if occasion.holy else "fine_bottom", 2 * BROKEN)
        elif warm < 20:
            need("long_trousers")
        elif activity == "restaurant":
            penalty += 8

    if slot in ("top", "dress", "bottom", "shoes") and activity not in SPORTS and activity != "beach":
        # How dressy
        if activity in WORK and item.formality < 2:
            need("smart")
        elif activity == "fine_dining":
            if slot == "bottom" and (item.formality < 2 or item.category == "jeans"):
                need("fine_bottom")
            elif slot == "shoes" and (item.formality < 2 or item.category == "sneakers"):
                need("fine_shoes")
            elif item.formality < 2:
                need("dressy")
            elif item.formality == 2:
                penalty += 0.5  # the dressiest things come first
        elif occasion.evening and item.formality < 2:
            if slot in ("top", "dress") and activity in DRESSY_EVENINGS:
                need("dressy")
            else:
                penalty += 1.5 if activity in SHOWS else 0.6
            if slot == "shoes" and trip.bag == "suitcase" and activity != "club":
                penalty += 3  # a suitcase has room for evening shoes
        elif not occasion.evening and activity not in WORK and item.formality == 3:
            penalty += 3
        if activity == "winery" and item.formality < 2:
            penalty += 0.5
        if trip.style == "relaxed" and item.formality > 1 and not occasion.evening:
            penalty += 0.5
        if trip.style == "dressed_up" and item.formality < 2:
            penalty += 0.6
        if item.sporty and (occasion.evening or activity in CITY_LIKE):
            need("city_clothes")

    if activity in SPORTS:
        if slot == "dress" or item.category == "skirt":
            need("sport_clothes", 2 * BROKEN)
        elif slot == "bottom" and not item.sporty and item.category != "shorts":
            need("sport_clothes", 2 * BROKEN if item.category == "jeans" and activity == "hike" else BROKEN)
        elif item.category in ("shirt", "blouse"):
            penalty += 4
    if activity == "bike_tour" and (slot == "dress" or item.category == "skirt"):
        need("bike_clothes", 2 * BROKEN)
    if activity == "beach":
        penalty += {"tshirt": 0, "tank_top": 0, "shorts": 0, "dress": 0, "skirt": 0.3, "sandals": 0,
                    "flip_flops": 0, "jeans": 4, "boots": 8, "dress_shoes": 12}.get(item.category, 2)

    if slot == "shoes":
        rate_shoes(item, occasion, need)
        if item.category == "flip_flops" and activity != "beach":
            penalty += 2 * BROKEN
        if item.clo >= 0.28 and warm > 23 and activity not in SPORTS:
            penalty += 6  # boots in summer
        if activity == "hike":
            penalty += {"hiking_shoes": 0, "sport_shoes": 1.5}.get(item.category, 0)
    if item.category == "jeans" and warm > 27:
        penalty += 2
    return penalty, missing


def rate_shoes(shoes, occasion, need):
    open_shoes = shoes.category in ("sandals", "flip_flops")
    if open_shoes and occasion.coldest < 17 and occasion.activity != "beach":
        need("closed_shoes", 2 * BROKEN)
    if shoes.comfort < occasion.comfort:
        need("walking_shoes", BROKEN + 5 * (occasion.comfort - shoes.comfort))
    if occasion.wet and shoes.rain < 1 and occasion.activity != "beach":
        need("rain_shoes", 4 if occasion.evening else 9)
    if occasion.activity in GRIP and shoes.category in ("dress_shoes", "sandals", "flip_flops"):
        need("grip_shoes", 2 * BROKEN)
    if occasion.activity == "bike_tour" and (open_shoes or shoes.category == "dress_shoes"):
        need("closed_shoes", 2 * BROKEN)
    if occasion.activity == "hike" and shoes.category not in ("hiking_shoes", "sport_shoes"):
        need("grip_shoes", BROKEN)


def list_bases(occasion, items, trip, keep=160):
    """The best bases for this occasion, with several for each top so that clean ones do not run out."""
    rated = {}
    for item in items:
        if item.slot in ("top", "dress", "bottom", "shoes", "under", "legs"):
            rated.setdefault(item.slot, []).append((item, *rate_item(item, occasion, trip)))
    for slot, limit in (("top", 20), ("dress", 8), ("bottom", 9), ("shoes", 5), ("under", 4), ("legs", 2)):
        rated[slot] = sorted(rated.get(slot, []), key=lambda row: (row[1], row[0].name))[:limit]

    cold = feels_for(trip, occasion.coldest)
    under = [None] + (rated["under"] if cold < 10 else [])
    bare_legs = cold < 13
    bodies = [(top, bottom) for top in rated["top"] for bottom in rated["bottom"]]
    bodies += [(dress,) for dress in rated["dress"]]

    bases = []
    for body in bodies:
        legs_show = body[-1][0].slot == "dress" or body[-1][0].category == "skirt"
        legs = [None] + (rated["legs"] if legs_show and cold < 16 else [])
        best = []
        for thermal in under:
            for tights in legs:
                for shoes in rated["shoes"]:
                    rows = [row for row in (*body, thermal, tights, shoes) if row]
                    extra = 0
                    if legs_show and bare_legs and not tights:
                        extra += 15
                    best.append(build_base(rows, extra, occasion, trip))
        bases += sorted(best, key=lambda base: base.penalty)[:12]
    bases.sort(key=lambda base: (base.penalty, [item.name for item in base.items]))
    chosen, for_top = [], {}
    for base in bases:
        top = base.items[0].name
        if for_top.get(top, 0) < 14:
            for_top[top] = for_top.get(top, 0) + 1
            chosen.append(base)
    return chosen[:keep]


def build_base(rows, extra, occasion, trip):
    items = tuple(row[0] for row in rows)
    penalty = extra + sum(row[1] for row in rows)
    missing = frozenset().union(*(row[2] for row in rows))
    clo = sum(item.clo for item in items if item.slot in ("top", "dress", "under"))
    visible = [item for item in items if item.slot != "under"]
    patterns = sum(item.pattern != "plain" for item in visible)
    brights = sum(item.bright for item in visible)
    penalty += 12 * max(patterns - 1, 0) + 12 * max(brights - BRIGHT_LIMIT[trip.color], 0)
    if trip.color == "lot" and not brights:
        penalty += 0.4
    if trip.color != "neutral" and len(items) > 1 and items[0].color == items[1].color and items[1].slot == "bottom":
        penalty += 0.3  # not the same color from top to bottom
    if occasion.coldest < 15 and clo > INDOOR_CLO:
        penalty += 6
    if any(item.slot == "under" for item in items) and items[0].category == "tank_top":
        penalty += 6
    return Base(items, penalty, missing, clo, patterns, brights)


# ---------- the layers ----------

def short_list(items, keep):
    """A few of each kind, in different colors, so that a large wardrobe does not take long to plan.

    Things are of the same kind when the weather and the activity rules see no difference between them.
    """
    kinds = {}
    for item in sorted(items, key=lambda item: (not item.favorite, item.bright, item.pattern != "plain", item.name)):
        kind = kinds.setdefault((item.clo, item.windproof, item.rain, item.formality > 1, item.sporty), [])
        kind.append((sum(item.color == other.color for _, other in kind), item))
    return [item for kind in kinds.values() for _, item in sorted(kind, key=lambda row: row[0])[:keep]]


def list_layers(items, must=()):
    """Every reasonable set of layers: up to two warm ones and one outer one."""
    chosen = {}
    for slot, keep in (("mid", 4), ("outer", 2)):
        found = [item for item in items if item.slot == slot]
        always = [item for item in found if item.name in must]
        chosen[slot] = always + [item for item in short_list(found, keep) if item not in always]
    mids, outers = chosen["mid"], chosen["outer"]
    sets = [()] + [(mid,) for mid in mids] + list(combinations(mids, 2))
    return [mid_set + outer for mid_set in sets for outer in [()] + [(item,) for item in outers]]


def rate_layers(layers, base, occasion, weather, trip, accessories):
    """Penalty for wearing these layers over this base in this weather."""
    degrees = feels_for(trip, weather["feels"])
    activity = occasion.activity
    penalty, missing = 0.0, set()
    outer = next((item for item in layers if item.slot == "outer"), None)
    mids = [item for item in layers if item.slot == "mid"]

    clo = base.clo + sum(item.clo for item in layers)
    if degrees < COLD:
        clo += sum(ACCESSORY_CLO[slot] for slot in accessories if slot in ACCESSORY_CLO)
    gap = clo - needed_clo(degrees, activity)
    sensitive = trip.cold and trip.hot
    free = 0.03 if sensitive else 0.08
    if gap < 0:
        penalty += (7 if sensitive else 5) * max(-gap - free, 0)
        if gap < -0.205:
            penalty += BROKEN + 60 * (-gap - 0.2)
            missing.add("warm")
    elif layers:
        penalty += (6 if sensitive or trip.hot else 4) * max(gap - free, 0)

    if degrees > 23 and base.clo >= 0.2:
        penalty += 1.5  # long sleeves on a hot day
    if outer and outer.clo > WARM_COAT and degrees > COAT_LIMIT:
        penalty += 10
    if sum(item.clo >= 0.36 for item in mids) > 1:
        penalty += 2
    if sensitive:
        penalty += 0.2 * sum(item.clo >= 0.36 for item in mids)
    penalty -= 0.2 * sum(item.favorite for item in layers)

    sports = activity in SPORTS
    on_a_bike_or_hike = activity in NO_UMBRELLA
    if weather["wet"]:
        rainproof = outer is not None and outer.rain >= 1
        umbrella = "umbrella" in accessories and weather["gust"] < WINDY
        if on_a_bike_or_hike and not rainproof:
            penalty += BROKEN + 10
            missing.add("rain_layer")
        elif not on_a_bike_or_hike and not rainproof and not umbrella:
            penalty += 8  # in strong wind an umbrella may break
            if "umbrella" not in accessories:
                missing.add("umbrella")
    if weather["gust"] >= (25 if sports else WINDY) and degrees < 18 and not (outer and outer.windproof):
        penalty += 3

    for item in layers:
        if item.sporty and (occasion.evening or activity in CITY_LIKE):
            penalty += BROKEN + 2
            missing.add("city_clothes")
        if sports:
            penalty += 0 if item.sporty or item.windproof else 6 if item.category == "coat" else 0.7
        if activity in DRESSY_EVENINGS | WORK and item.formality < 2:
            penalty += 0.4
        if trip.style == "dressed_up" and item.formality < 2 and not sports:
            penalty += 0.4
    patterns = base.patterns + sum(item.pattern != "plain" for item in layers)
    brights = base.brights + sum(item.bright for item in layers)
    penalty += 12 * max(patterns - max(base.patterns, 1), 0)
    penalty += 12 * max(brights - max(base.brights, BRIGHT_LIMIT[trip.color]), 0)
    return Layers(layers, penalty, frozenset(missing), gap)


# ---------- words ----------

NUMBERS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


def describe(items):
    """The general recommendation, such as 'Thermal top, top, two warm layers and a coat'."""
    slots = {}
    for item in items:
        slots.setdefault(item.slot, []).append(item)
    words = []
    if "under" in slots:
        words.append("thermal top")
    if "dress" in slots:
        words.append("dress")
    if "top" in slots:
        words.append({"tank_top": "light top", "tshirt": "light top"}.get(slots["top"][0].category, "top with sleeves"))
    if "mid" in slots:
        count = len(slots["mid"])
        words.append(f"{NUMBERS[count]} warm layer{'s' if count > 1 else ''}")
    if "outer" in slots:
        words.append(f"a {slots['outer'][0].label}" if slots["outer"][0].clo < WARM_COAT else "a warm coat")
    cold = [slot for slot in ("hat", "scarf", "gloves") if slot in slots]
    if len(cold) > 1:
        words += cold
    text = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]
    return text[0].upper() + text[1:]


def explain(look, part, weather, before, umbrella):
    """One or two short sentences: why this outfit, or what to change since the last part of the day."""
    occasion, layers = look.occasion, look.layers[part]
    activity, sentences = occasion.activity, []
    worn = {item.name: item for item in layers.items}
    if before is None:
        sentences.append(open_with(look, layers))
    else:
        earlier = {item.name: item for item in before.items}
        off = [name for name in earlier if name not in worn]
        on = [name for name in worn if name not in earlier]
        if off:
            sentences.append(f"Take off: {join(off)}.")
        if on:
            sentences.append(f"Put on: {join(on)}.")
        if not off and not on:
            sentences.append("Nothing to change.")
    if weather["wet"]:
        shell = any(item.rain for item in layers.items)
        advice = ": take the umbrella." if umbrella else ": your jacket can take it." if shell else ", with wind that can break an umbrella."
        sentences.append("Rain is likely" + (advice if umbrella or shell or weather["gust"] >= WINDY else "."))
    if "city_clothes" in layers.missing:
        sentences.append("The fleece is here because nothing else is warm enough.")
    if -0.205 <= layers.gap < -0.1:
        sentences.append("It may feel a little cool.")
    if before is None and occasion.holy:
        skirt = look.base.get("dress") or next((i for i in look.base.items if i.category == "skirt"), None)
        sentences.append("Check that it covers your knees for holy places." if skirt else "Shoulders and knees are covered for holy places.")
    return " ".join(sentences)


def open_with(look, layers):
    occasion = look.occasion
    activity = occasion.activity
    warm = len(layers.items)
    if occasion.fresh:
        return "Something fresh after a day outdoors."
    if occasion.evening:
        if activity == "fine_dining":
            return "The dressiest things you packed, for a special dinner."
        if activity in DRESSY_EVENINGS:
            name = LABELS[activity].lower().split(" or ")[0]
            return f"Something dressier for the {name}."
        name = {"drinks": "drinks", "concert": "the concert", "club": "the club or party"}[activity]
        return f"For {name}: smart, but easy to wear."
    if activity == "hike":
        return "Sports clothes and shoes with good grip for the hike."
    if activity == "cycling":
        return "Sports clothes that are easy to move in."
    if activity == "bike_tour":
        return "Easy to ride in: trousers and closed shoes."
    if activity == "winery":
        return "A little smarter than usual, and comfortable for a tour."
    if activity == "beach":
        return "Easy to put on over a swimsuit."
    if activity in WORK:
        return "Smart, and still comfortable all day."
    if occasion.coldest < 9 and warm > 1:
        return "A cold start, with layers that come off indoors."
    if occasion.day.arrival:
        return "Comfortable for the journey."
    if occasion.warmest > 22:
        return "Light clothes for a warm day."
    return "Comfortable for a day on your feet." if occasion.comfort == 3 else "Comfortable for the day."


def join(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]
