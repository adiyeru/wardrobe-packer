"""Read the wardrobe table (CSV) and check it."""

import csv
import io
from dataclasses import dataclass
from difflib import get_close_matches
from pathlib import Path

DATA = Path(__file__).parent / "data"

REQUIRED = ["name", "category", "color"]
OPTIONAL = ["photo", "pattern", "warmth", "windproof", "rain", "formality", "comfort", "favorite"]
PATTERNS = ["plain", "stripes", "checks", "floral", "other"]
YES_NO = {"yes": True, "no": False}

# Warmth 1 to 5, translated to clo, a unit for how much clothes insulate.
CLO = {1: 0.09, 2: 0.20, 3: 0.28, 4: 0.36, 5: 0.62}

# Color name: (color for the drawing, is it bright?)
COLORS = {
    "black": ("#2B2B2E", False), "charcoal": ("#44464B", False), "grey": ("#9A9DA3", False),
    "dark grey": ("#5C5F66", False), "light grey": ("#CDD0D4", False), "silver": ("#C4C8CE", False),
    "white": ("#FFFFFF", False), "cream": ("#F5EBD3", False), "beige": ("#DDCBAA", False),
    "camel": ("#C19A62", False), "tan": ("#CDA97A", False), "taupe": ("#8F8175", False),
    "brown": ("#6E4A32", False), "navy": ("#24345C", False), "denim": ("#4E6E94", False),
    "dark blue": ("#27407A", False), "light blue": ("#A9C8E6", False), "khaki": ("#A39A6B", False),
    "olive": ("#6B7042", False), "dark green": ("#23533F", False), "burgundy": ("#6D1F33", False),
    "light pink": ("#F1CCD4", False), "lavender": ("#C9BFE3", False), "gold": ("#C9A227", False),
    "mustard": ("#D9A025", True), "yellow": ("#F2CE3A", True), "orange": ("#E6792B", True),
    "red": ("#C62F36", True), "coral": ("#F07F68", True), "pink": ("#E578A0", True),
    "purple": ("#7B4FA3", True), "blue": ("#2F6FC4", True), "turquoise": ("#2BA9A6", True),
    "green": ("#3C9157", True),
}
COLORS["gray"] = COLORS["grey"]
COLORS["dark gray"] = COLORS["dark grey"]
COLORS["light gray"] = COLORS["light grey"]
UNKNOWN_COLOR = ("#B4B8BD", False)


@dataclass(frozen=True)
class Item:
    """One thing from the wardrobe."""

    name: str
    category: str
    label: str
    slot: str
    color: str
    hex: str
    bright: bool
    photo: str
    pattern: str
    clo: float
    windproof: bool
    rain: int
    formality: int
    comfort: int
    favorite: bool
    sporty: bool
    wears: int | None  # days before washing, None for no limit


class WardrobeError(Exception):
    """The table has problems. Each one is a sentence for the user."""

    def __init__(self, problems):
        super().__init__("\n".join(problems))
        self.problems = problems


def load_categories(path=DATA / "categories.csv"):
    with open(path, encoding="utf-8", newline="") as file:
        return {row["category"]: row for row in csv.DictReader(file)}


def find_color(name):
    """Know 'bright red' as red. An unknown color is drawn in grey."""
    name = " ".join(name.lower().split())
    if name in COLORS:
        return COLORS[name]
    return COLORS.get(name.split(" ")[-1], UNKNOWN_COLOR)


def read_text(path):
    """Excel saves CSV files in different ways, so try the common ones."""
    raw = path.read_bytes()
    if raw[:2] == b"PK":
        raise WardrobeError([f"{path.name} is an Excel workbook. In Excel, choose Save As and then CSV UTF-8."])
    for encoding in ("utf-8-sig", "cp1255"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise WardrobeError([f"Cannot read {path.name}. Save it again as CSV UTF-8."])


def load_wardrobe(path, photos=None):
    """Return the list of items, or raise WardrobeError with everything that is wrong."""
    path = Path(path)
    if not path.is_file():
        raise WardrobeError([f"There is no file {path.name} in {path.parent.name}."])
    text = read_text(path)
    first_line = text.split("\n", 1)[0]
    delimiter = ";" if first_line.count(";") > first_line.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    columns = [(column or "").strip().lower() for column in reader.fieldnames or []]
    missing = [column for column in REQUIRED if column not in columns]
    if missing:
        raise WardrobeError([f"The first row must have the columns {', '.join(REQUIRED)}. Missing: {', '.join(missing)}."])
    reader.fieldnames = columns

    categories = load_categories()
    items, problems, names = [], [], {}
    for number, row in enumerate(reader, start=2):
        row = {key: (value or "").strip() for key, value in row.items() if isinstance(value, str) or value is None}
        if not any(row.values()):
            continue
        item, row_problems = read_row(row, categories, photos)
        name = row.get("name", "").lower()
        if name and name in names:
            row_problems.append(f"the name '{row['name']}' is already in row {names[name]}. Use a different name.")
        names.setdefault(name, number)
        problems += [f"Row {number}: {problem}" for problem in row_problems]
        if item:
            items.append(item)
    if not items and not problems:
        problems.append("The table has no items yet. Add one row for each item.")
    if problems:
        raise WardrobeError(problems)
    return items


def read_row(row, categories, photos):
    problems = []
    for column in REQUIRED:
        if not row.get(column):
            problems.append(f"'{column}' is empty.")
    category = row.get("category", "").lower().replace(" ", "_").replace("-", "_")
    usual = categories.get(category)
    if row.get("category") and not usual:
        close = get_close_matches(category, categories, n=1)
        hint = f" Did you mean '{close[0]}'?" if close else ""
        problems.append(f"unknown category '{row['category']}'.{hint} All categories are in data/categories.csv.")
    if not usual:
        return None, problems

    def choose(column, allowed):
        """The value from the row, or the usual value for the category."""
        value = row.get(column, "").lower() or usual.get(column, "")
        if value not in allowed:
            problems.append(f"'{column}' is '{row[column]}'. Use one of: {', '.join(allowed)}.")
            return usual.get(column) or allowed[0]
        return value

    pattern = choose("pattern", PATTERNS) if row.get("pattern") else "plain"
    warmth = choose("warmth", list("12345"))
    windproof = choose("windproof", list(YES_NO))
    rain = choose("rain", list("012"))
    formality = choose("formality", list("123"))
    comfort = choose("comfort", list("123"))
    favorite = choose("favorite", list(YES_NO)) if row.get("favorite") else "no"
    photo = row.get("photo", "")
    if photo and photos is not None and not (Path(photos) / photo).is_file():
        photo = ""  # the page shows a drawing instead
    if problems:
        return None, problems
    color, bright = find_color(row["color"])
    return Item(
        name=row["name"], category=category, label=usual["label"], slot=usual["slot"],
        color=row["color"].lower(), hex=color, bright=bright, photo=photo, pattern=pattern,
        clo=CLO[int(warmth)], windproof=YES_NO[windproof], rain=int(rain), formality=int(formality),
        comfort=int(comfort), favorite=YES_NO[favorite], sporty=YES_NO[usual["sporty"]],
        wears=int(usual["wears"]) if usual["wears"] else None,
    ), problems
