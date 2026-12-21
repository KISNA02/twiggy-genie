from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select

from .auth import uid as identify
from .database import transaction
from .models import MealPlan
from .planning_types import Apply, Browse, Fit, Pick, Settings, Signal, Squad
from .schemas import Edit
from .services import commerce as shop
from .services import discovery as find
from .services import insights, plans

UID = Annotated[str, Depends(identify)]
router = APIRouter(prefix="/api")


@router.post("/discover")
def discover(uid: UID, body: Browse):
    with transaction(True) as db:
        return find.browse(db, shop.user(db, uid), body)


@router.post("/pick")
def pick(uid: UID, body: Pick):
    with transaction(True) as db:
        u = shop.user(db, uid)
        c = shop.cart(db, u)
        c.restrictions = find.rules(c, body.preferences)
        return shop.edit(
            db,
            u,
            Edit(
                dish_id=body.id,
                quantity=body.quantity,
                request_budget=find.cap(c, u, body.preferences),
            ),
        )


@router.get("/taste")
def preferences(uid: UID):
    with transaction(True) as db:
        u = shop.user(db, uid)
        t = find.taste(db, u)
        ordered, cuisines = find.learned(db, u, t)
        recent = db.scalars(
            select(MealPlan)
            .where(MealPlan.user_id == uid)
            .order_by(MealPlan.created.desc())
            .limit(8)
        )
        return {
            "settings": Settings(**t.settings),
            "signals": t.signals,
            "ordered": ordered,
            "cuisines": cuisines,
            "plans": [
                {
                    "kind": o.kind,
                    "name": o.payload.get("name", o.kind),
                    "created": o.created,
                    "id": o.id,
                }
                for o in recent
            ],
        }


@router.put("/taste")
def update(uid: UID, body: Settings):
    with transaction(True) as db:
        find.taste(db, shop.user(db, uid)).settings = body.model_dump()
        return body


@router.post("/signals")
def signal(uid: UID, body: Signal):
    with transaction(True) as db:
        return insights.signal(db, shop.user(db, uid), body.action, body.id)


@router.get("/wallet")
def wallet(uid: UID):
    with transaction(True) as db:
        u = shop.user(db, uid)
        return insights.wallet(find.history(db, u), find.taste(db, u).settings)


@router.get("/activity")
def activity(uid: UID):
    return insights.activity(uid)


@router.post("/plans/fit")
def optimize(uid: UID, body: Fit):
    with transaction(True) as db:
        return plans.fit(db, shop.user(db, uid), body)


@router.post("/plans/squad")
def squad(uid: UID, body: Squad):
    with transaction(True) as db:
        return plans.squad(db, shop.user(db, uid), body)


@router.post("/orders/{oid}/reorder")
def reorder(uid: UID, oid: str):
    with transaction(True) as db:
        return plans.reorder(db, shop.user(db, uid), oid)


@router.get("/plans/{plan_id}")
def read_plan(uid: UID, plan_id: str):
    from .services.guardrails import require

    with transaction() as db:
        o = db.get(MealPlan, plan_id)
        require(o and o.user_id == uid, "not_found", "Plan not found.", 404)
        return o.payload | {"kind": o.kind, "plan_id": o.id}


@router.post("/plans/{plan_id}/apply")
def apply(uid: UID, plan_id: str, body: Apply):
    with transaction(True) as db:
        return plans.apply(db, shop.user(db, uid), plan_id, body)
