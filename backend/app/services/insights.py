import calendar
import time
from collections import Counter, defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from ..models import Conversation, Dish, Restaurant
from . import discovery as find
from . import simulator
from .guardrails import require

IST = timezone(timedelta(hours=5, minutes=30))
_activity = defaultdict(lambda: deque(maxlen=80))
_lock = Lock()


def record(uid, name, started, result, inputs=None):
    keys = (
        "budget_ok",
        "diet_ok",
        "allergen_ok",
        "constraints_ok",
        "available",
        "total",
        "eta_minutes",
        "status",
    )
    count = (
        sum(len(r["dishes"]) for r in result.get("restaurants", []))
        if "restaurants" in result
        else len(result.get("items", []))
    )
    event = {
        "time": time.time(),
        "tool": name,
        "ms": round((time.perf_counter() - started) * 1000, 2),
        "count": count,
        "error": result.get("error", {}).get("code"),
        "inputs": inputs or {},
        "checks": {k: result[k] for k in keys if k in result},
    }
    with _lock:
        if len(_activity) >= 1000 and uid not in _activity:
            _activity.pop(next(iter(_activity)))
        _activity[uid].appendleft(event)


def activity(uid):
    with _lock:
        return list(_activity.get(uid, []))


def signal(db, u, action, key):
    t = find.taste(db, u)
    data = t.signals.copy()
    if action == "clear_compare":
        data["compare"] = []
    elif action == "clear":
        for k in ["recent", "recommendations", "view"]:
            data.pop(k, None)
        chat = db.get(Conversation, u.id)
        chat.history = []
        chat.state = {}
    elif action == "reset":
        data.update(feedback={}, since=time.time())
    else:
        require(
            db.get(Restaurant if action == "restaurants" else Dish, key),
            "not_found",
            "Unknown selection.",
            404,
        )
        if action in ("like", "dislike", "less"):
            data["feedback"] = data.get("feedback", {}) | {key: action}
        elif action == "view":
            data[action] = [key] + [x for x in data.get(action, []) if x != key][:19]
        else:
            values = data.get(action, []).copy()
            if key in values:
                values.remove(key)
            else:
                require(
                    action != "compare" or len(values) < 4,
                    "limit",
                    "Compare up to four dishes.",
                )
                values.append(key)
            data[action] = values
    t.signals = data
    return data


def wallet(orders, settings, now=None):
    now = now or time.time()
    today = datetime.fromtimestamp(now, IST).date()
    month = today.replace(day=1)
    monday = today - timedelta(days=today.weekday())
    days = calendar.monthrange(today.year, today.month)[1] - today.day + 1
    by_day, by_cuisine, by_shop = Counter(), Counter(), Counter()
    amounts = []
    for o in orders:
        if o.created > now or simulator.status(o, now)["status"] != "DELIVERED":
            continue
        date = datetime.fromtimestamp(o.created, IST).date()
        amounts.append(o.summary["total"])
        by_day[date] += amounts[-1]
        if date >= month:
            for i in o.summary["items"]:
                by_cuisine[i["cuisine"]] += i["subtotal"]
                by_shop[i["restaurant_name"]] += i["subtotal"]
    spent = sum(v for d, v in by_day.items() if d >= month)
    week = sum(v for d, v in by_day.items() if d >= monday)
    remaining = settings["monthly"] - spent if settings.get("monthly") else None
    return {
        "total": sum(amounts),
        "count": len(amounts),
        "maximum": max(amounts, default=0),
        "average": round(sum(amounts) / max(1, len(amounts)), 2),
        "monthly": spent,
        "weekly": week,
        "daily": by_day[today],
        "remaining": remaining,
        "allowance": None if remaining is None else max(0, remaining) // days,
        "days": days,
        "cuisines": by_cuisine,
        "restaurants": by_shop,
        "calendar": {
            str(month + timedelta(days=i)): by_day[month + timedelta(days=i)]
            for i in range(today.day)
        },
    }
