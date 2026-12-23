import time
from sqlalchemy import select, update
from ..models import Restaurant, Dish, Cart, Confirmation, Order, User
from ..config import TTL, TIMES
from .guardrails import require, checks, travel, flags, combine, on_time, line_ok
from .simulator import status, iso


def user(db, uid):
    u = db.get(User, uid)
    require(u, "unauthorized", "Unknown account.", 401)
    return u


def cart(db, u):
    return db.scalar(select(Cart).where(Cart.user_id == u.id))


def invalidate(db, c):
    c.version += 1
    db.execute(
        update(Confirmation)
        .where(Confirmation.cart_id == c.id, Confirmation.consumed.is_(False))
        .values(invalidated=True)
    )


def dish_info(d, r, u):
    km, mins = travel(r, u)
    return {
        k: getattr(d, k)
        for k in (
            "id",
            "restaurant_id",
            "name",
            "veg_type",
            "jain_friendly",
            "spice_level",
            "allergens",
            "price",
            "prep_minutes",
            "rating",
        )
    } | {
        "dish_id": d.id,
        "restaurant_name": r.name,
        "cuisine": r.cuisine,
        "available": r.is_open and r.city == u.city,
        "distance_km": km,
        "eta_minutes": d.prep_minutes + mins,
        "metadata_complete": flags(d) is not None,
        "flagged_allergens": sorted(flags(d) or []),
    }


def search(db, u, f, restaurant_id=None, *, less_spicy=False):
    c = cart(db, u)
    restrictions = combine(c.restrictions, f.model_dump(), less_spicy=less_spicy)
    q = select(Restaurant, Dish).join(Dish).order_by(Restaurant.id, Dish.id)
    if restaurant_id:
        require(
            db.get(Restaurant, restaurant_id), "not_found", "Restaurant not found.", 404
        )
        q = q.where(Restaurant.id == restaurant_id)
    if not restaurant_id or f.city:
        q = q.where(Restaurant.city == (f.city or u.city))
    if f.open_only:
        q = q.where(Restaurant.is_open)
    for col, val in [
        (Restaurant.name, f.restaurant_name),
        (Restaurant.cuisine, f.cuisine),
        (Dish.name, f.dish_name),
    ]:
        if val:
            q = q.where(col.icontains(val, autoescape=True))
    q = q.where(
        Dish.price >= f.min_price,
        Dish.rating >= f.min_rating,
        Restaurant.rating >= f.min_rating,
        Dish.spice_level.between(
            restrictions["min_spice_level"], restrictions["max_spice_level"]
        ),
    )
    if f.max_price is not None:
        q = q.where(Dish.price <= f.max_price)
    groups = {}
    for r, d in db.execute(q):
        if not all(checks(d, u, restrictions).values()):
            continue
        info = dish_info(d, r, u)
        if not on_time(info["eta_minutes"], restrictions):
            continue
        if r.id not in groups:
            if len(groups) >= f.limit:
                break
            groups[r.id] = {
                k: getattr(r, k)
                for k in (
                    "id",
                    "name",
                    "city",
                    "rating",
                    "cuisine",
                    "open_hours",
                    "is_open",
                    "price_band",
                )
            } | {"restaurant_id": r.id, "dishes": []}
        groups[r.id]["dishes"].append(info)
    return {"restaurants": list(groups.values())}


def summary(db, u, c):
    items = []
    for did, qty in c.items.items():
        d = db.get(Dish, did)
        require(d, "not_found", "Dish unavailable.", 404)
        r = db.get(Restaurant, d.restaurant_id)
        info = dish_info(d, r, u)
        rule = c.restrictions
        items.append(
            info
            | checks(d, u, rule)
            | {
                "quantity": qty,
                "unit_price": d.price,
                "subtotal": qty * d.price,
                "constraints_ok": on_time(info["eta_minutes"], rule)
                and line_ok(d, qty, rule, u)
                and rule.get("min_spice_level", 0)
                <= d.spice_level
                <= rule.get("max_spice_level", 5),
            }
        )
    total = sum(i["subtotal"] for i in items)
    budget = c.request_budget if c.request_budget is not None else u.budget
    return {
        "cart_id": c.id,
        "limits": {k: v for k, v in c.restrictions.items() if k != "assigned"},
        "group_meal": bool(c.restrictions.get("assigned")),
        "version": c.version,
        "items": items,
        "total": total,
        "eta_minutes": max((i["eta_minutes"] for i in items), default=0),
        "budget": budget,
        "request_budget": c.request_budget,
        "default_budget": u.budget,
        "budget_ok": budget is None or total <= budget,
        "high_value_required": total > 2000,
        **{
            k: all(i[k] for i in items)
            for k in ("diet_ok", "allergen_ok", "available", "constraints_ok")
        },
    }


def validate(s):
    require(s["items"], "empty", "Your cart is empty.")
    require(
        s["available"],
        "unavailable",
        "Restaurant closed or outside your delivery city.",
    )
    require(s["diet_ok"], "diet", "This conflicts with your dietary preference.")
    require(
        s["allergen_ok"],
        "allergen",
        "An allergen conflict or missing ingredient data blocks this item.",
    )
    require(
        s["constraints_ok"],
        "constraints",
        "Check the deadline, spice level or group assignment. Replan group quantities in Squad.",
    )
    extra = (
        " Two confirmations would also be required." if s["high_value_required"] else ""
    )
    require(
        s["budget_ok"],
        "budget",
        f"₹{s['total']} exceeds your ₹{s['budget']} budget.{extra} Reduce the quantity or explicitly change your budget.",
    )


def edit(db, u, e, *, selection=None):
    c = cart(db, u)
    items = c.items.copy()
    if selection is not None:
        require(e.operation == "add", "arguments", "Choose a dish to add or swap.")
        require(
            c.version == selection.cart_version,
            "changed",
            "Your cart changed. Please choose again.",
            409,
        )
        if selection.less_spicy and items and not e.replace_id:
            require(
                c.restrictions.get("min_spice_level", 0) <= 2,
                "constraints",
                "To replace a spicy item, say “swap item 1 for something less spicy”.",
            )
        c.restrictions = combine(
            c.restrictions,
            selection.model_dump(exclude_defaults=True),
            less_spicy=selection.less_spicy,
        )
    if c.restrictions.get("assigned"):
        require(
            e.operation == "remove",
            "group_locked",
            "To change a Squad meal, replan or reset your cart.",
        )
    if e.operation == "remove":
        require(e.dish_id in items, "missing", "Item is not in your cart.")
        del items[e.dish_id]
    else:
        if e.replace_id:
            require(
                e.replace_id in items, "missing", "Choose an existing item to swap."
            )
            del items[e.replace_id]
        if e.request_budget is not None:
            require(
                e.request_budget <= (c.request_budget or u.budget or 1000000),
                "budget",
                "Change the active budget explicitly before raising it.",
            )
            c.request_budget = e.request_budget
        qty = e.quantity + (items.get(e.dish_id, 0) if e.operation == "add" else 0)
        require(qty <= 100, "quantity", "Maximum quantity is 100.")
        items[e.dish_id] = qty
    c.items = items
    invalidate(db, c)
    result = summary(db, u, c)
    if e.operation != "remove":
        validate(result)
    return result


def reset(db, c):
    c.items = {}
    c.request_budget = None
    c.restrictions = {}
    invalidate(db, c)


def snapshot(u, c, s):
    return {
        "revision": u.revision,
        "diet": u.diet,
        "allergens": u.allergens,
        "rules": c.restrictions,
        "address": u.address,
        "budget": s["budget"],
        "items": s["items"],
    }


def preview(db, u):
    c = cart(db, u)
    s = summary(db, u, c)
    validate(s)
    now = time.time()
    p = Confirmation(
        user_id=u.id,
        cart_id=c.id,
        version=c.version,
        total=s["total"],
        snapshot=snapshot(u, c, s),
        created=now,
        expires=now + TTL,
    )
    db.add(p)
    db.flush()
    return s | {
        "confirmation_id": p.id,
        "expires_at": iso(p.expires),
        "address": u.address,
    }


def place(db, u, request):
    p = db.get(Confirmation, request.confirmation_id)
    require(p and p.user_id == u.id, "invalid", "Invalid confirmation.", 403)
    require(not p.consumed, "consumed", "Confirmation already used.", 409)
    require(
        p.expires > time.time(),
        "expired",
        "Preview expired. Request another preview.",
        409,
    )
    c = cart(db, u)
    require(
        not p.invalidated and p.cart_id == c.id and p.version == c.version,
        "changed",
        "Cart or profile changed. Preview again.",
        409,
    )
    s = summary(db, u, c)
    validate(s)
    require(
        s["total"] == p.total and snapshot(u, c, s) == p.snapshot,
        "changed",
        "Order details changed. Preview again.",
        409,
    )
    require(
        p.total <= 2000 or request.high_value_ack,
        "high_value",
        f"Confirm ₹{p.total} a second time.",
    )
    p.consumed = True
    order = Order(
        user_id=u.id,
        confirmation_id=p.id,
        summary=s,
        address=u.address,
        created=time.time(),
        schedule=TIMES,
    )
    db.add(order)
    reset(db, c)
    db.flush()
    return status(order)


def apply_plan(db, u, rows, budget, rules):
    c = cart(db, u)
    active = c.request_budget or u.budget
    require(
        not active or (budget is not None and budget <= active),
        "budget",
        "This plan exceeds your active limit.",
    )
    items = {}
    for row in rows:
        d = db.get(Dish, row["id"])
        require(
            d and d.price == row["price"], "changed", "Prices changed. Replan.", 409
        )
        items[d.id] = items.get(d.id, 0) + row["quantity"]
        require(1 <= items[d.id] <= 100, "quantity", "Maximum quantity is 100.")
    c.items = items
    c.request_budget = budget
    c.restrictions = rules
    invalidate(db, c)
    result = summary(db, u, c)
    validate(result)
    return result
