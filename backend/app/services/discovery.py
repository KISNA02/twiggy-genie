"""Read current catalogue records. Filter first, score only eligible rows."""

import re
import time
from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache
from math import sqrt

from sqlalchemy import select

from ..models import Dish, Order, Restaurant, Taste
from . import commerce as shop
from .guardrails import checks, combine, on_time, require
from .simulator import status

PRIORITIES = {
    "affordability": "Price",
    "ratings": "Rating",
    "speed": "Delivery",
    "familiar": "History",
    "variety": "History",
}
MOODS = {
    "Quick breakfast": ("dosa|idli|upma|paratha|vada", "speed"),
    "Comfort food": ("dal|rice|khichdi|biryani|paratha", "balanced"),
    "Something sweet": ("desserts", "ratings"),
    "Light meal": ("salad|sprouts|idli", "balanced"),
    "College lunch break": ("", "speed"),
    "Hostel dinner": ("thali|biryani|noodles|rice", "affordability"),
    "Family dinner": ("thali|biryani|paneer|chicken", "ratings"),
    "Celebration": ("desserts|biryani|paneer", "ratings"),
    "Budget meal": ("", "affordability"),
    "Late evening snack": ("street food|vada|chaat|roll", "speed"),
    "Spicy craving": ("", "balanced"),
}


def taste(db, u):
    record = db.get(Taste, u.id)
    if not record:
        record = Taste(user_id=u.id, signals={}, settings={})
        db.add(record)
        db.flush()
    return record


def history(db, u):
    return list(
        db.scalars(
            select(Order).where(Order.user_id == u.id).order_by(Order.created.desc())
        )
    )


def learned(db, u, t):
    cutoff = t.signals.get("since", 0)
    ordered = Counter()
    cuisines = Counter()
    for order in history(db, u):
        if order.created >= cutoff and status(order)["status"] == "DELIVERED":
            for i in order.summary["items"]:
                ordered[i["id"]] += i["quantity"]
                cuisines[i["cuisine"]] += i["quantity"]
    return ordered, cuisines


@lru_cache(maxsize=4096)
def norm(value):
    words = re.findall(r"[a-z0-9]+", value.lower())
    mapping = {
        "biriyani": "biryani",
        "briyani": "biryani",
        "biryanis": "biryani",
        "panir": "paneer",
        "dosai": "dosa",
        "dosas": "dosa",
        "chhole": "chole",
        "dessert": "desserts",
        "prawns": "prawn",
        "idlis": "idli",
        "eggs": "egg",
    }
    return " ".join(mapping.get(w, w) for w in words)


def family(d):
    return norm(d["name"].split(" (")[0])


@lru_cache(maxsize=8192)
def matches(q, name):
    if not q or q in name:
        return True
    return all(
        any(
            w == v
            or (min(len(w), len(v)) >= 4 and SequenceMatcher(None, w, v).ratio() >= 0.8)
            for v in name.split()
        )
        for w in q.split()
    )


def similarity(a, b):
    # Binary term frequency on short dish names, ignoring portion suffixes.
    left, right = set(family(a).split()), set(family(b).split())
    return len(left & right) / sqrt(max(1, len(left) * len(right)))


def rules(c, p):
    extra = p.model_dump()
    if p.arrival is not None:
        extra["deadline"] = p.arrival - 60 * p.buffer
    if p.mood == "Spicy craving":
        extra["min_spice_level"] = max(p.min_spice_level, 4)
    return combine(c.restrictions, extra)


def cap(c, u, p):
    return min(
        (n for n in (c.request_budget or u.budget, p.budget) if n is not None),
        default=None,
    )


def records(db, u, ids=()):
    q = select(Restaurant, Dish).join(Dish)
    q = q.where(Dish.id.in_(ids)) if ids else q.where(Restaurant.city == u.city)
    return [
        (
            d,
            shop.dish_info(d, r, u)
            | {
                "open": r.is_open,
                "local": r.city == u.city,
                "restaurant_rating": r.rating,
            },
        )
        for r, d in db.execute(q.order_by(Dish.id))
    ]


def excluded(d, info, u, rule, budget=None, qty=1):
    ok = checks(d, u, rule)
    errors = []
    if not info["local"]:
        errors.append("Outside delivery city")
    if not info["open"]:
        errors.append("Restaurant closed")
    if not ok["diet_ok"]:
        errors.append("Diet conflict")
    if not info["metadata_complete"]:
        errors.append("Missing allergen information")
    elif not ok["allergen_ok"]:
        errors.append("Allergen conflict")
    if budget is not None and info["price"] * qty > budget:
        errors.append("Over budget")
    if not on_time(info["eta_minutes"], rule):
        errors.append("Outside delivery window")
    if (
        not rule.get("min_spice_level", 0)
        <= info["spice_level"]
        <= rule.get("max_spice_level", 5)
    ):
        errors.append("Spice limit")
    return errors


def score(i, p, budget, t, known, member=None):
    settings = t.settings
    ordered, cuisines = known
    signals = t.signals
    priority = (
        p.priority
        or MOODS.get(p.mood, ("", None))[1]
        or settings.get("priority", "balanced")
    )
    spice = member.spice if member else p.spice
    if spice is None:
        spice = p.spice if p.spice is not None else settings.get("spice")
    cuisine = (member.cuisine if member else "") or p.cuisine or settings.get("cuisine")
    name = member.preferred if member else p.query
    taste_matches = []
    why = []
    if p.max_eta_minutes:
        why.append(f"Estimated {i['eta_minutes']} min against {p.max_eta_minutes} min")
    if p.diet:
        why.append(f"Additional diet filter · {p.diet}")
    if p.exclude_allergens:
        why.append("Excluded · " + ", ".join(p.exclude_allergens))
    if p.mood:
        why.append(f"{p.mood} · {priority} ranking")
    if cuisine:
        hit = norm(cuisine) in norm(i["cuisine"])
        taste_matches.append(int(hit))
        why.append(f"{cuisine} preference " + ("matched" if hit else "unmet"))
    if name:
        hit = matches(
            norm(name),
            norm(i["name"] + " " + i["cuisine"] + " " + i["restaurant_name"]),
        )
        taste_matches.append(int(hit))
        why.append(f"{name} " + ("matched" if hit else "unmet"))
    factors = {
        "Rating": (15, i["rating"] / 5),
        "Delivery": (
            20,
            max(0, 1 - i["eta_minutes"] / max(1, p.max_eta_minutes or 60)),
        ),
    }
    if taste_matches:
        factors["Taste"] = (25, sum(taste_matches) / len(taste_matches))
    if budget is not None or priority == "affordability":
        factors["Price"] = (20, max(0, 1 - i["price"] / (budget or 600)))
    if spice is not None:
        factors["Spice"] = (10, 1 - abs(i["spice_level"] - spice) / 5)
        why.append(f"Spice {i['spice_level']}/5, target {spice}")
    key = i["id"]
    fb = signals.get("feedback", {})
    favourites = signals.get("favourites", [])
    restaurants = signals.get("restaurants", [])
    if ordered or fb or favourites or restaurants:
        familiar = (
            1
            if ordered[key] or key in favourites
            else 0.75
            if i["restaurant_id"] in restaurants
            else 0.55
            if cuisines[i["cuisine"]]
            else 0.25
        )
        h = {"like": 1, "dislike": 0, "less": 0.1}.get(
            fb.get(key), 1 - familiar if priority == "variety" else familiar
        )
        factors["History"] = (10, h)
        why.append(
            "Previously ordered" if ordered[key] else "New in your order history"
        )
    weights = {
        k: w * (3 if k == PRIORITIES.get(priority) else 1)
        for k, (w, v) in factors.items()
    }
    total = sum(weights.values())
    breakdown = {
        k: {
            "points": round(100 * weights[k] * v / total, 2),
            "weight": round(100 * weights[k] / total, 2),
        }
        for k, (_, v) in factors.items()
    }
    match = round(sum(a["points"] for a in breakdown.values()))
    return i | {
        "match": match,
        "reasons": why,
        "parts": breakdown,
        "priority": priority,
        "remaining": None if budget is None else budget - i["price"],
        "ordered": ordered[key],
    }


def distinct(rows, n):
    seen = set()
    chosen = []
    for i in rows:
        if family(i) not in seen:
            seen.add(family(i))
            chosen.append(i)
            if len(chosen) >= n:
                break
    return chosen


def rank_key(i):
    return (-i["match"], -i["rating"], i["eta_minutes"], i["price"], i["id"])


def alternatives(source, rows):
    pool = [i for i in rows if i["id"] != source["id"]]

    def key(i):
        return (
            0.48 * similarity(source, i)
            + 0.2 * (i["cuisine"] == source["cuisine"])
            + 0.12 * (1 - abs(i["spice_level"] - source["spice_level"]) / 5)
            + 0.1 * max(0, 1 - abs(i["price"] - source["price"]) / source["price"])
            + 0.1 * i["match"] / 100
        )

    pool.sort(key=key, reverse=True)
    out = []
    for label, predicate in [
        ("Most similar", lambda i: similarity(i, source) > 0),
        ("Cheaper", lambda i: i["price"] < source["price"]),
        ("Faster", lambda i: i["eta_minutes"] < source["eta_minutes"]),
        ("Same cuisine", lambda i: i["cuisine"] == source["cuisine"]),
    ]:
        item = next((i for i in pool if predicate(i)), None)
        if item:
            pool.remove(item)
            out.append(
                item
                | {
                    "label": label,
                    "difference": item["price"] - source["price"],
                    "minutes_difference": item["eta_minutes"] - source["eta_minutes"],
                    "similarity": round(100 * similarity(source, item)),
                }
            )
    return out


def browse(db, u, p):
    c = shop.cart(db, u)
    t = taste(db, u)
    known = learned(db, u, t)
    limit = cap(c, u, p)
    unit = None if limit is None else limit // p.people
    rule = rules(c, p)
    ids = p.ids or (
        t.signals.get("compare", [])
        if p.mode == "compare"
        else t.signals.get("favourites", [])
        if p.mode == "favourites"
        else []
    )
    rows = records(db, u, ids if p.mode != "similar" else [])
    rejects = Counter()
    rejected = []
    accepted = []
    fallback = []
    q = norm(p.query)
    pattern = MOODS.get(p.mood, ("", None))[0]
    for d, i in rows:
        if p.mode in ("compare", "favourites") and i["id"] not in ids:
            continue
        if p.restaurant and i["restaurant_id"] != p.restaurant:
            continue
        if pattern and not re.search(pattern, norm(i["name"] + " " + i["cuisine"])):
            continue
        reasons = excluded(d, i, u, rule, unit)
        if q and not matches(
            q,
            norm(" ".join(i[k] for k in ("name", "cuisine", "restaurant_name", "id"))),
        ):
            if not reasons:
                fallback.append(i)
            continue
        if reasons:
            rejects.update(reasons)
            if len(rejected) < 8:
                rejected.append({"id": d.id, "name": d.name, "reasons": reasons})
            continue
        accepted.append(score(i, p, unit, t, known))
    accepted.sort(
        key={
            "price": lambda i: i["price"],
            "speed": lambda i: i["eta_minutes"],
            "rating": lambda i: -i["rating"],
            "match": rank_key,
        }[p.sort]
    )
    response = {
        "count": len(accepted),
        "excluded": dict(rejects),
        "examples": rejected,
        "budget": limit,
        "diet": u.diet,
        "constraints": {k: v for k, v in rule.items() if k != "assigned"},
        "server_time": time.time(),
        "suggestions": [],
    }
    if p.mode == "similar":
        originals = records(db, u, ids) if ids else []
        require(originals, "not_found", "Choose a dish first.", 404)
        d, source = originals[0]
        response.update(original=source, blocked=excluded(d, source, u, rule, unit))
        accepted = alternatives(source, accepted)
        response["count"] = len(accepted)
    elif p.mode == "decide":
        selected = []
        for label, key in [
            ("Best overall match", rank_key),
            (
                "Best value",
                lambda i: i["price"] * (1 + i["eta_minutes"] / 120) / i["rating"],
            ),
            ("Fastest delivery", lambda i: i["eta_minutes"]),
        ]:
            if not accepted:
                break
            choices = [
                i for i in accepted if family(i) not in {family(x) for x in selected}
            ]
            best = min(choices or accepted, key=key)
            accepted.remove(best)
            selected.append(best | {"label": label})
        accepted = selected
    elif p.mode == "home":
        response.update(
            value=distinct(sorted(accepted, key=lambda i: i["price"]), 3),
            fast=distinct(sorted(accepted, key=lambda i: i["eta_minutes"]), 3),
            categories=sorted({i["cuisine"] for i in accepted}),
        )
        accepted = distinct(accepted, 6)
    elif p.mode == "explore":
        response["menus"] = list(
            {
                i["restaurant_id"]: {
                    "id": i["restaurant_id"],
                    "name": i["restaurant_name"],
                    "rating": i["restaurant_rating"],
                    "cuisine": i["cuisine"],
                    "distance": i["distance_km"],
                    "cover": i["name"],
                }
                for i in accepted
            }.values()
        )
        accepted = accepted[p.offset : p.offset + 24]
    if not accepted and fallback and not p.offset:
        fallback.sort(key=lambda i: -SequenceMatcher(None, q, family(i)).ratio())
        response["suggestions"] = [family(i) for i in distinct(fallback, 4)]
    if (p.query or p.mode == "decide") and accepted:
        recent = t.signals.get("recent", [])
        t.signals = t.signals | {
            "recent": ([p.query] + [v for v in recent if v != p.query])[:8]
            if p.query
            else recent,
            "recommendations": (
                [i["id"] for i in accepted[:3]] + t.signals.get("recommendations", [])
            )[:30],
        }
    return response | {"dishes": accepted}
