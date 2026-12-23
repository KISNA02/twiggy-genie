import re
import time
from math import radians, sin, cos, asin, sqrt, ceil
from ..config import CENTRES, SPEED


class Problem(Exception):
    def __init__(self, code, message, status=400):
        self.code, self.message, self.status = code, message, status
        super().__init__(message)


def require(condition, code, message, status=400):
    if not condition:
        raise Problem(code, message, status)


ALIASES = {
    "peanut": "peanut peanuts groundnut groundnuts moongphali",
    "tree_nut": "tree_nut tree_nuts treenut treenuts cashew cashews almond almonds walnut walnuts pistachio pistachios kaju badam pista",
    "dairy": "dairy milk paneer butter ghee cheese yoghurt yogurt curd cream lassi kulfi malai khoya",
    "egg": "egg eggs omelet omelette",
    "shellfish": "shellfish prawn prawns shrimp shrimps crab crabs lobster",
    "soy": "soy soya soybean tofu",
    "gluten": "gluten wheat maida naan paratha bhature",
}
WORDS = {word: k for k, v in ALIASES.items() for word in v.split()}
DIETS = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}


def normalize(word):
    k = WORDS.get(re.sub(r"[- ]+", "_", word.strip().lower()))
    if not k:
        raise ValueError("Unknown allergen. Use " + ", ".join(ALIASES))
    return k


def name_flags(name):
    return {WORDS[w] for w in re.findall(r"[a-z_]+", name.lower()) if w in WORDS}


def flags(d):
    if not isinstance(d.allergens, list) or not all(
        isinstance(a, str) and a in ALIASES for a in d.allergens
    ):
        return None
    return (
        set(d.allergens)
        | name_flags(d.name)
        | ({"egg"} if d.veg_type == "egg" else set())
    )


def checks(d, u, restrictions):
    allergens = flags(d)
    diets = [u.diet, restrictions.get("diet") or "nonveg"]
    return {
        "diet_ok": all(
            d.veg_type in DIETS[diet] and (diet != "jain" or d.jain_friendly is True)
            for diet in diets
        ),
        "allergen_ok": allergens is not None
        and not allergens.intersection(
            set(u.allergens) | set(restrictions.get("exclude_allergens", []))
        ),
    }


def travel(r, u):
    a, b = (u.lat, u.lng) if u.city == r.city and u.lat is not None else CENTRES[r.city]
    dlat, dlon = radians(r.lat - a), radians(r.lng - b)
    h = sin(dlat / 2) ** 2 + cos(radians(a)) * cos(radians(r.lat)) * sin(dlon / 2) ** 2
    km = 12742 * asin(sqrt(min(1, h)))
    return round(km, 2), ceil(60 * km / SPEED)


def stricter(a, b):
    return min(
        (a or "nonveg", b or "nonveg"),
        key=["jain", "veg", "eggetarian", "nonveg"].index,
    )


def combine(a, b, *, less_spicy=False):
    if less_spicy:
        # Relax only the prior spice floor. Never mutate a stored cart on read.
        a = a.copy()
        a.pop("min_spice_level", None)
        a["max_spice_level"] = min(2, a.get("max_spice_level", 5))
    result = {
        "diet": stricter(a.get("diet"), b.get("diet")),
        "exclude_allergens": sorted(
            set(a.get("exclude_allergens", [])) | set(b.get("exclude_allergens", []))
        ),
    }
    for k, f in [
        ("max_eta_minutes", min),
        ("max_spice_level", min),
        ("min_spice_level", max),
    ]:
        values = [v for v in (a.get(k), b.get(k)) if v is not None]
        if values:
            result[k] = f(values)
    deadlines = [v for v in (a.get("deadline"), b.get("deadline")) if v is not None]
    if deadlines:
        result["deadline"] = min(deadlines)
    if "assigned" in a:
        result["assigned"] = a["assigned"]
    return result


def on_time(minutes, rule):
    return minutes <= rule.get("max_eta_minutes", 99999) and (
        "deadline" not in rule or time.time() + minutes * 60 <= rule["deadline"]
    )


def line_ok(d, qty, rule, u):
    # Individual meal assignments are immutable until explicitly removed.
    group = rule.get("assigned", {}).get(d.id)
    if not group:
        return True
    return qty == len(group) and all(
        all(checks(d, u, member).values()) and d.price <= member["limit"]
        for member in group
    )
