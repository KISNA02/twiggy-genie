from .planning import router
import asyncio
import json
from collections import deque
from contextlib import asynccontextmanager
from threading import BoundedSemaphore, Lock
from time import monotonic
from typing import Annotated
from fastapi import FastAPI, Depends, Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func
from pydantic import ValidationError
from . import auth, config, mcp_server
from .database import transaction, engine
from .models import Base, Order, Conversation, Restaurant, Dish
from .services import commerce as shop, simulator
from .services.guardrails import Problem, require
from .schemas import (
    Profile,
    Login,
    Signup,
    Evaluation,
    Filters,
    Edit,
    Placement,
    Message,
    Quantity,
    Strict,
)
from .agent.genie import stream, mode


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    async with mcp_server.server.session_manager.run():
        yield


app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
app.include_router(router)
UID = Annotated[str, Depends(auth.uid)]


@app.exception_handler(Problem)
async def error(request, e):
    return JSONResponse({"error": e.code, "detail": e.message}, status_code=e.status)


@app.exception_handler(RequestValidationError)
async def validation(request, e):
    return JSONResponse(
        {
            "error": "validation",
            "detail": " | ".join(
                ".".join(map(str, i["loc"])) + " " + i["msg"] for i in e.errors()
            ),
        },
        422,
    )


@app.get("/api/health")
def health():
    with transaction() as db:
        counts = [
            db.scalar(select(func.count()).select_from(model))
            for model in (Restaurant, Dish)
        ]
        ready = counts == [120, 3000]
        return JSONResponse(
            {
                "ready": ready,
                "restaurants": counts[0],
                "dishes": counts[1],
                "mode": mode(),
                "evaluation": config.ENABLE_EVAL,
            },
            200 if ready else 503,
        )


# Only one server process runs. Bound memory used by password hashing, and
# prevent bursts of anonymous requests from creating unbounded demo accounts.
password_slots = BoundedSemaphore(2)
demo_lock = Lock()
demo_requests = deque()


def password_slot():
    if not password_slots.acquire(blocking=False):
        raise Problem("busy", "Please try signing in again in a moment.", 429)
    try:
        yield
    finally:
        password_slots.release()


def limit_demo_requests():
    if not config.PROD:
        return
    with demo_lock:
        now = monotonic()
        while demo_requests and demo_requests[0] <= now - 60:
            demo_requests.popleft()
        require(len(demo_requests) < 120, "busy", "Please retry in one minute.", 429)
        demo_requests.append(now)


@app.post("/api/auth/signup", dependencies=[Depends(password_slot)])
def signup(body: Signup):
    return auth.create(body)


@app.post("/api/auth/login", dependencies=[Depends(password_slot)])
def login(body: Login):
    return auth.login(body)


@app.post("/api/eval/token")
def evaluation(body: Evaluation):
    require(config.ENABLE_EVAL, "disabled", "Evaluation is disabled.", 404)
    limit_demo_requests()
    return auth.create(body, True)


@app.get("/api/profile")
def profile(uid: UID):
    with transaction() as db:
        return auth.profile(shop.user(db, uid))


@app.patch("/api/profile")
def update_profile(uid: UID, body: dict):
    with transaction(True) as db:
        u = shop.user(db, uid)
        values = {k: getattr(u, k) for k in Profile.model_fields}
        if body.get("city", u.city) != u.city:
            values.update(lat=None, lng=None)
        try:
            p = Profile.model_validate(values | body)
        except ValidationError:
            raise Problem("invalid", "Invalid profile fields or coordinates.", 422)
        for k, v in p.model_dump().items():
            setattr(u, k, v)
        u.revision += 1
        c = shop.cart(db, u)
        if "budget" in body and c.request_budget and u.budget:
            c.request_budget = min(c.request_budget, u.budget)
        shop.invalidate(db, c)
        db.get(Conversation, uid).state = {}
        return auth.profile(u)


@app.get("/api/restaurants")
def search(uid: UID, f: Annotated[Filters, Query()]):
    with transaction() as db:
        return shop.search(db, shop.user(db, uid), f)


@app.get("/api/restaurants/{restaurant_id}/menu")
def menu(uid: UID, restaurant_id: str, f: Annotated[Filters, Query()]):
    with transaction() as db:
        return shop.search(db, shop.user(db, uid), f, restaurant_id)


@app.get("/api/cart")
def view(uid: UID):
    with transaction() as db:
        u = shop.user(db, uid)
        return shop.summary(db, u, shop.cart(db, u))


@app.post("/api/cart/items")
def add(uid: UID, body: Edit):
    with transaction(True) as db:
        return shop.edit(db, shop.user(db, uid), body)


class Amount(Strict):
    quantity: Quantity


@app.patch("/api/cart/items/{dish_id}")
def change(uid: UID, dish_id: str, body: Amount):
    return add(uid, Edit(dish_id=dish_id, quantity=body.quantity, operation="set"))


@app.delete("/api/cart/items/{dish_id}")
def remove(uid: UID, dish_id: str):
    return add(uid, Edit(dish_id=dish_id, operation="remove"))


@app.delete("/api/cart")
def clear(uid: UID):
    with transaction(True) as db:
        u = shop.user(db, uid)
        c = shop.cart(db, u)
        shop.reset(db, c)
        db.get(Conversation, uid).state = {}
        return shop.summary(db, u, c)


@app.post("/api/orders/preview")
def preview(uid: UID):
    with transaction(True) as db:
        return shop.preview(db, shop.user(db, uid))


@app.post("/api/orders/place")
def place(uid: UID, body: Placement):
    with transaction(True) as db:
        return shop.place(db, shop.user(db, uid), body)


@app.get("/api/orders")
def orders(uid: UID):
    with transaction() as db:
        return [
            simulator.status(o)
            for o in db.scalars(
                select(Order).where(Order.user_id == uid).order_by(Order.created.desc())
            )
        ]


@app.get("/api/orders/{order_id}")
def track(uid: UID, order_id: str):
    with transaction() as db:
        return simulator.track(db, shop.user(db, uid), order_id)


@app.post("/api/orders/{order_id}/cancel")
def cancel(uid: UID, order_id: str):
    with transaction(True) as db:
        return simulator.track(db, shop.user(db, uid), order_id, True)


def sse(event, data):
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def events(gen):
    return StreamingResponse(
        gen,
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-store", "X-Accel-Buffering": "no"},
    )


@app.get("/api/orders/{order_id}/events")
def updates(uid: UID, order_id: str):
    track(uid, order_id)

    async def watch():
        last = None
        while True:
            order = track(uid, order_id)
            if last != order["status"]:
                yield sse("order_status", order)
                last = order["status"]
            if last in ("CANCELLED", "DELIVERED"):
                break
            await asyncio.sleep(1)

    return events(watch())


@app.get("/api/chat")
def history(uid: UID):
    with transaction() as db:
        shop.user(db, uid)
        return {"history": db.get(Conversation, uid).history, "mode": mode()}


@app.post("/api/chat")
def chat(body: Message, token=Depends(auth.bearer)):
    async def generate():
        async for event, data in stream(auth.identify(token), token, body.message):
            yield sse(event, data)

    return events(generate())


dist = config.ROOT / "frontend" / "dist"


@app.get("/")
def index():
    if (dist / "index.html").exists():
        return FileResponse(dist / "index.html")
    return {"message": "Run npm run build in frontend or start Vite."}


app.mount("/assets", StaticFiles(directory=dist / "assets", check_dir=False))
app.mount("/", mcp_server.protected)
