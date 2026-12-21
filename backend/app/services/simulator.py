import time
from datetime import datetime, timezone
from .guardrails import require
from ..models import Order

STAGES = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def status(order, now=None):
    stop = order.cancelled or now or time.time()
    timeline = [
        {"status": s, "at": iso(order.created + sec)}
        for s, sec in zip(STAGES, order.schedule)
        if order.created + sec <= stop
    ]
    if order.cancelled:
        timeline.append({"status": "CANCELLED", "at": iso(stop)})
    current = timeline[-1]["status"]
    return {
        "order_id": order.id,
        "status": current,
        "timeline": timeline,
        "simulation": True,
        "can_cancel": current in STAGES[:2],
        "address": order.address,
        **order.summary,
    }


def track(db, u, order_id, cancel=False):
    order = db.get(Order, order_id)
    require(order and order.user_id == u.id, "not_found", "Order not found.", 404)
    if cancel:
        now = time.time()
        require(
            status(order, now)["can_cancel"],
            "too_late",
            "Cancellation is only possible before preparation.",
        )
        order.cancelled = now
    return status(order)
