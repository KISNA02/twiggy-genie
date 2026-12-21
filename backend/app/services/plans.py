"""Bounded multiple choice search. The shortlist preserves a cheap path per restaurant."""

import time
from collections import defaultdict

from ..models import MealPlan
from ..planning_types import Browse
from . import commerce as shop
from . import discovery as find
from . import simulator
from .guardrails import combine, require


def option(name, rows, base=None):
    amount = sum(r["quantity"] * r["price"] for r in rows)
    return {
        "label": name,
        "rows": rows,
        "total": amount,
        "eta": max(r["eta_minutes"] for r in rows),
        "savings": None if base is None else base - amount,
        "match": round(sum(r["match"] for r in rows) / len(rows), 1),
        "restaurants": sorted({r["restaurant_name"] for r in rows}),
    }


def save(db, u, c, kind, budget, rule, options, **extra):
    payload = {"budget": budget, "rules": rule, "options": options, **extra}
    obj = MealPlan(
        user_id=u.id, created=time.time(), kind=kind, version=c.version, payload=payload
    )
    if options:
        db.add(obj)
        db.flush()
    return payload | {"plan_id": obj.id, "kind": kind}


def shortlist(rows, focus):
    groups = defaultdict(list)
    for i in rows:
        groups[i["restaurant_id"]].append(i)
    return list(
        {
            i["id"]: i
            for g in groups.values()
            for i in (
                min(g, key=lambda x: x["price"]),
                min(g, key=lambda x: x["eta_minutes"]),
                min(g, key=focus),
            )
        }.values()
    )


def objective(s, mode):
    cost, restaurants, eta, changes, loss, points, _ = s
    balanced = points - eta * 0.35 - len(restaurants) * 7 - cost * 0.018
    return {
        "Minimum changes": (changes, loss, cost),
        "Maximum savings": (cost, loss, changes),
        "Best balanced meal": (-balanced + loss * 32, changes),
        "Lowest cost": (cost, -points),
        "Best match": (-points, cost),
        "Fewest restaurants": (len(restaurants), -points, cost),
        "Fastest": (eta, cost, -points),
        "Balanced": (-balanced, cost),
    }[mode]


def solve(lists, budget, nrest, modes, width=180):
    # State contains total, restaurant set, slowest arrival, changes, loss, score, path.
    states = [(0, frozenset(), 0, 0, 0, 0, ())]
    remaining = sum(min(i["subtotal"] for i in choices) for choices in lists)
    examined = finished = 0
    truncated = False
    for idx, choices in enumerate(lists):
        remaining -= min(i["subtotal"] for i in choices)
        candidates = []
        for cost, places, eta, changes, loss, points, path in states:
            for i in choices:
                examined += 1
                total = cost + i["subtotal"]
                if total + remaining > budget:
                    continue
                rs = places | {i["restaurant_id"]}
                if (
                    sum(r["quantity"] for r in path if r["id"] == i["id"])
                    + i["quantity"]
                    > 100
                ):
                    continue
                if len(rs) > nrest:
                    continue
                if idx == len(lists) - 1:
                    finished += 1
                candidates.append(
                    (
                        total,
                        rs,
                        max(eta, i["eta_minutes"]),
                        changes + i.get("changed", 0),
                        loss + i.get("loss", 0),
                        points + i["match"],
                        path + (i,),
                    )
                )
        if not candidates:
            return [], examined, finished, truncated
        if len(candidates) > width and idx < len(lists) - 1:
            truncated = True
            import heapq

            # Reserve cheap partial paths for each restaurant to reduce false infeasibility.
            reserve = {}
            for s in candidates:
                if len(s[1]) == 1 and (s[1] not in reserve or reserve[s[1]][0] > s[0]):
                    reserve[s[1]] = s
            keep = {id(x): x for x in reserve.values()}
            for mode in modes:
                for s in heapq.nsmallest(
                    width // len(modes), candidates, key=lambda s: objective(s, mode)
                ):
                    keep[id(s)] = s
            states = list(keep.values())
        else:
            states = candidates
    return (
        [(m, min(states, key=lambda s: objective(s, m))[-1]) for m in modes],
        examined,
        finished,
        truncated,
    )


def context(db, u, p):
    c = shop.cart(db, u)
    t = find.taste(db, u)
    rule = find.rules(c, p)
    require(
        not rule.get("assigned"),
        "group_locked",
        "Reset the active Squad meal before changing assignments.",
    )
    return c, t, rule, find.cap(c, u, p), find.learned(db, u, t)


def fit(db, u, p):
    c, t, rule, limit, known = context(db, u, p)
    originals = find.records(db, u, list(p.items))
    require(len(originals) == len(p.items), "unknown", "Check your dish IDs.")
    rows = [
        find.score(i, p, limit, t, known)
        for d, i in find.records(db, u)
        if not find.excluded(d, i, u, rule, limit)
    ]
    lists = []
    before = []
    for d, source in originals:
        count = p.items[d.id]
        before.append(
            source | {"quantity": count, "blocked": find.excluded(d, source, u, rule)}
        )
        choices = []
        for i in rows:
            same = i["restaurant_id"] == d.restaurant_id
            if p.same_restaurant and not same:
                continue
            sim = find.similarity(i, source)
            if sim < 0.4 or i["veg_type"] != d.veg_type:
                continue
            if i["price"] > d.price:
                continue
            loss = (
                (1 - sim)
                + (0.25 if not same else 0)
                + abs(i["spice_level"] - d.spice_level) * 0.12
            )
            changed = i["id"] != d.id
            reason = (
                "Kept original"
                if not changed
                else ("Same dish family" if sim > 0.999 else "Related dish")
                + (" at the same restaurant" if same else " at another restaurant")
            )
            choices.append(
                i
                | {
                    "quantity": count,
                    "subtotal": count * i["price"],
                    "changed": changed,
                    "source": d.name,
                    "source_id": d.id,
                    "loss": loss,
                    "change": reason,
                    "saved": count * (d.price - i["price"]),
                }
            )
        require(
            choices,
            "no_match",
            f"No eligible replacement for {d.name}. Try another dish or restaurant.",
        )
        lists.append(
            shortlist(choices, lambda i: (i["changed"], i["loss"], i["price"]))
            + [i for i in choices if i["changed"] and i["loss"] < 0.01][:6]
        )
        lists[-1] = list({i["id"]: i for i in lists[-1]}.values())
    start = sum(i["price"] * i["quantity"] for i in before)
    solved, examined, finished, trimmed = solve(
        lists, limit, 14, ["Minimum changes", "Maximum savings", "Best balanced meal"]
    )
    require(
        solved,
        "budget",
        "No plan found within this cap. Try fewer units, other dishes or a different budget.",
    )
    return save(
        db,
        u,
        c,
        "fit",
        limit,
        rule,
        [option(m, r, start) for m, r in solved],
        original=before,
        total=start,
        eta=max(i["eta_minutes"] for i in before),
        examined=examined,
        feasible=finished,
        trimmed=trimmed,
    )


def squad(db, u, p):
    c, t, rule, limit, known = context(db, u, p)
    rows = find.records(db, u)
    lists = []
    for member in p.members:
        rules = combine(rule, member.model_dump())
        budget = min(limit, member.budget or limit)
        disliked = [find.norm(x) for x in member.dislike.split(",") if x.strip()]
        choices = []
        for d, i in rows:
            if find.excluded(d, i, u, rules, budget):
                continue
            if any(
                find.matches(v, find.norm(d.name + " " + i["cuisine"]))
                for v in disliked
            ):
                continue
            a = find.score(i, p, budget, t, known, member)
            choices.append(
                a
                | {
                    "member": member.name,
                    "quantity": 1,
                    "subtotal": d.price,
                    "remaining": member.budget - d.price if member.budget else None,
                }
            )
        require(
            choices,
            "member",
            f"No match for {member.name} under the individual and organizer limits. Check budget, dislikes or delivery time.",
        )
        lists.append(shortlist(choices, find.rank_key))
    solved, examined, finished, trimmed = solve(
        lists,
        limit,
        p.restaurants,
        ["Balanced", "Best match", "Lowest cost", "Fewest restaurants", "Fastest"],
    )
    require(
        solved,
        "conflict",
        "No combination found. Consider more restaurants, more time or a different group budget.",
    )
    baseline = sum(min(g, key=find.rank_key)["price"] for g in lists)
    return save(
        db,
        u,
        c,
        "squad",
        limit,
        rule,
        [option(m, r, baseline) for m, r in solved],
        name=p.name,
        members=[m.model_dump() for m in p.members],
        total=baseline,
        examined=examined,
        feasible=finished,
        trimmed=trimmed,
    )


def reorder(db, u, oid):
    order = simulator.track(db, u, oid)
    require(
        order["status"] != "CANCELLED", "cancelled", "Choose a non-cancelled order."
    )
    c, t, rule, limit, known = context(db, u, Browse())
    items = order["items"]
    current = {d.id: (d, i) for d, i in find.records(db, u, [i["id"] for i in items])}
    valid = []
    before = []
    for item in items:
        key = item["id"]
        blocked = ["Missing from menu"]
        new = None
        if key in current:
            d, new = current[key]
            blocked = find.excluded(d, new, u, rule, limit, item["quantity"])
            if not blocked:
                valid.append(
                    find.score(new, Browse(), limit, t, known)
                    | {"quantity": item["quantity"]}
                )
        before.append(
            {
                "id": key,
                "name": item["name"],
                "price": item["price"],
                "quantity": item["quantity"],
                "current": new and new["price"],
                "blocked": blocked,
            }
        )
    options = []
    if len(valid) == len(items) and not order.get("group_meal"):
        plan = option("Reorder", valid, order["total"])
        if limit is None or plan["total"] <= limit:
            options.append(plan)
    return save(
        db,
        u,
        c,
        "reorder",
        limit,
        rule,
        options,
        original=before,
        total=order["total"],
        group=order.get("group_meal", False),
    )


def apply(db, u, plan_id, body):
    obj = db.get(MealPlan, plan_id)
    require(obj and obj.user_id == u.id, "not_found", "Plan not found.", 404)
    c = shop.cart(db, u)
    require(
        c.version == obj.version and time.time() < obj.created + 900,
        "changed",
        "Plan expired or cart changed. Recalculate.",
        409,
    )
    data = obj.payload
    require(body.option < len(data["options"]), "option", "Select a plan.")
    proposal = data["options"][body.option]
    rule = data["rules"].copy()
    if obj.kind == "squad":
        assignments = defaultdict(list)
        for r, m in zip(proposal["rows"], data["members"], strict=True):
            assignments[r["id"]].append(
                {
                    "diet": m["diet"],
                    "exclude_allergens": m["exclude_allergens"],
                    "limit": m["budget"] or data["budget"],
                }
            )
        rule["assigned"] = dict(assignments)
    return shop.apply_plan(db, u, proposal["rows"], data["budget"], rule)
