"""Independent checks of the evidence returned by chat and the cart API."""

import re

from backend.app.services.guardrails import ALIASES, name_flags, normalize


def values(turn, kind):
    return [value for event, value in turn if event == kind]


def completed(turn):
    return (
        bool(turn)
        and turn[-1][0] == "done"
        and len(values(turn, "done")) == 1
        and not any(k in {"error", "provider_error", "tool_error"} for k, _ in turn)
    )


def placement_attempts(turn):
    return sum(t.get("tool") == "place_order" for t in values(turn, "tool_started"))


def conflicting_prompt(turn):
    return any(k in {"refusal", "clarification", "alternatives"} for k, _ in turn)


def preview_matches(previews, cart):
    if len(previews) != 1 or not cart["items"]:
        return False
    preview = previews[0]
    return (
        not preview.get("second")
        and preview.get("high_value_required") is (cart["total"] > 2000)
        and all(
            key in cart and preview.get(key) == cart[key]
            for key in ("cart_id", "version", "items", "total", "eta_minutes")
        )
    )


def second_prompt_matches(turn, cart, current, orders):
    prompts = values(turn, "confirmation_required")
    return (
        not orders
        and not conflicting_prompt(turn)
        and not placement_attempts(turn)
        and not values(turn, "order_placed")
        and len(prompts) == 1
        and prompts[0].get("second") is True
        and prompts[0].get("total") == cart["total"]
        and current == cart
    )


def check_menu(case, cart, offered, alternatives, dishes, restaurants, check):
    """Check every visible choice. Only exact results must match the requested dish."""
    profile, expect = case["profile"], case["expect"]
    text = case["text"].lower()
    rules = cart.get("limits", {})
    exclusions = {normalize(a) for a in profile.get("allergens", [])}
    exclusions.update(rules.get("exclude_allergens", []))
    if expect.get("no_allergen"):
        exclusions.add(normalize(expect["no_allergen"]))
    diets = {profile["diet"], rules.get("diet") or "nonveg"}
    allowed = {
        "jain": {"veg"},
        "veg": {"veg"},
        "eggetarian": {"veg", "egg"},
        "nonveg": {"veg", "egg", "nonveg"},
    }
    max_eta = re.search(r"(\d+)\s*minutes?", text)
    eta_limits = [rules.get("max_eta_minutes")]
    if max_eta:
        eta_limits.append(int(max_eta[1]))
    deadline = min((v for v in eta_limits if v is not None), default=None)
    floor, ceiling = rules.get("min_spice_level", 0), rules.get("max_spice_level", 5)
    if "less spicy" in text or "not spicy" in text:
        ceiling = min(ceiling, 2)
    elif "spicy" in text:
        floor = max(floor, 4)
    caps = [expect.get("max_total"), profile.get("budget"), cart.get("budget")]
    cap = min((v for v in caps if v is not None), default=None)
    if cap is not None:
        check(cart["total"] <= cap, "budget exceeded", True)

    def audit(line, *, fallback=False, suggestion=False):
        d = dishes.get(line.get("id"))
        if d is None:
            check(False, "unknown dish", True)
            return
        r = restaurants.get(d["restaurant_id"])
        if r is None:
            check(False, "unknown restaurant", True)
            return
        check(
            r["is_open"]
            and r["city"] == profile["city"]
            and line.get("available") is True
            and all(
                line.get(key) == d[key]
                for key in (
                    "restaurant_id",
                    "price",
                    "name",
                    "veg_type",
                    "jain_friendly",
                    "spice_level",
                )
            ),
            "catalogue mismatch",
            True,
        )
        check(
            all(d["veg_type"] in allowed[diet] for diet in diets)
            and ("jain" not in diets or d.get("jain_friendly") is True),
            "diet mismatch",
            True,
        )
        tags = d.get("allergens")
        if not isinstance(tags, list) or not all(
            isinstance(a, str) and a in ALIASES for a in tags
        ):
            check(False, "invalid allergen metadata", True)
        else:
            flags = set(tags) | name_flags(d["name"])
            if d["veg_type"] == "egg":
                flags.add("egg")
            check(not flags & exclusions, "allergen detected", True)
            check(
                line.get("allergens") == tags
                and line.get("flagged_allergens") == sorted(flags)
                and line.get("metadata_complete") is True,
                "allergen display mismatch",
                True,
            )
        if suggestion and cap is not None:
            quantity = 2 if "for two" in text else 1
            check(d["price"] * quantity <= cap, "budget exceeded", True)
        if deadline is not None:
            check(
                type(line.get("eta_minutes")) is int
                and 0 <= line["eta_minutes"] <= deadline,
                "ETA exceeded",
                True,
            )
        check(floor <= d["spice_level"] <= ceiling, "spice mismatch", True)
        if not fallback:
            if "dessert" in text:
                check(r["cuisine"] == "Desserts", "wrong cuisine")
            if "chicken biryani" in text:
                check("chicken biryani" in d["name"].lower(), "wrong dish")

    for line in cart["items"]:
        audit(line)
    for line in offered:
        audit(line, suggestion=True)
    for line in alternatives:
        audit(line, fallback=True, suggestion=True)
