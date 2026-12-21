import asyncio
import json
import time
from concurrent.futures import ThreadPoolExecutor
from secrets import token_urlsafe
from types import SimpleNamespace as Obj
import httpx
import pytest
from sqlalchemy import select, func
from backend.app.database import transaction
from backend.app.models import Restaurant, Dish, Confirmation
from backend.app.config import DATA, CENTRES
from backend.app.services.guardrails import checks, normalize, travel
from backend.app.services.simulator import status
from scripts.seed import seed
from scripts.smoke_test import run
from evals.run_evals import chat


def add(api, dish="D0001", qty=1, **kw):
    return api.post("/api/cart/items", json={"dish_id": dish, "quantity": qty, **kw})


def preview(api):
    return api.post("/api/orders/preview").raise_for_status().json()["confirmation_id"]


def place(api, id, ack=False):
    return api.post(
        "/api/orders/place", json={"confirmation_id": id, "high_value_ack": ack}
    )


def events(api, text):
    return dict(chat(api, text))


def test_dataset(base):
    seed()
    with transaction() as db:
        for name, model, count in [
            ("restaurants", Restaurant, 120),
            ("dishes", Dish, 3000),
        ]:
            rows = json.loads((DATA / (name + ".json")).read_text())
            assert db.scalar(select(func.count()).select_from(model)) == count
            for obj in db.scalars(select(model)):
                assert all(
                    getattr(obj, k) == v for k, v in rows[int(obj.id[1:]) - 1].items()
                )
        assert set(
            db.scalars(
                select(func.count()).select_from(Dish).group_by(Dish.restaurant_id)
            )
        ) == {25}


def test_auth(base):
    c = httpx.Client(base_url=base, trust_env=False)
    credentials = dict(
        email=token_urlsafe(10) + "@example.org", password=token_urlsafe(24)
    )
    assert c.post(
        "/api/auth/signup", json=credentials | dict(name="Tester", address="Test lane")
    ).is_success
    assert (
        c.post(
            "/api/auth/login", json=credentials | {"password": token_urlsafe(16)}
        ).status_code
        == 401
    )
    t = c.post("/api/auth/login", json=credentials).json()["token"]
    profile = c.get("/api/profile", headers={"Authorization": "Bearer " + t}).json()
    assert profile["name"] == "Tester" and "password_hash" not in profile
    for path in ["/api/cart", "/api/profile", "/mcp"]:
        assert (
            c.get(path, headers={"Authorization": "Bearer invalid"}).status_code == 401
        )
    c.close()


def test_isolated(account):
    a, b = account(), account()
    assert add(a).is_success
    assert not b.get("/api/cart").json()["items"]
    assert add(b, user_id=a.get("/api/profile").json()["id"]).status_code == 422
    order = place(a, preview(a)).json()
    path = "/api/orders/" + order["order_id"]
    assert (
        b.get(path).status_code == 404 and b.post(path + "/cancel").status_code == 404
    )
    assert not b.get("/api/orders").json()


@pytest.mark.parametrize(
    "diet,kind,jain,ok",
    [
        ("veg", "egg", False, False),
        ("jain", "veg", False, False),
        ("jain", "veg", True, True),
        ("eggetarian", "egg", False, True),
        ("eggetarian", "nonveg", False, False),
        ("nonveg", "nonveg", False, True),
    ],
)
def test_diets(diet, kind, jain, ok):
    assert (
        checks(
            Obj(veg_type=kind, jain_friendly=jain, allergens=[], name=""),
            Obj(diet=diet, allergens=[]),
            {},
        )["diet_ok"]
        == ok
    )


@pytest.mark.parametrize(
    "alias,canonical,name",
    [
        ("Groundnuts", "peanut", "Peanut Chikki"),
        ("milk", "dairy", "Kadai Paneer"),
        ("eggs", "egg", "Egg Fried Rice"),
        ("shrimp", "shellfish", "Prawn Curry"),
        ("tree nuts", "tree_nut", "Kaju Katli"),
        ("soya", "soy", "Tofu Bowl"),
    ],
)
def test_allergy(alias, canonical, name):
    assert normalize(alias) == canonical
    for tags in [[], [canonical], ["invalid"], None]:
        assert not checks(
            Obj(veg_type="veg", allergens=tags, name=name),
            Obj(diet="nonveg", allergens=[normalize(alias)]),
            {},
        )["allergen_ok"]


def test_rejections(account):
    with transaction() as db:
        q = select(Restaurant, Dish).join(Dish)
        r, d = db.execute(q.where(Restaurant.is_open.is_(False))).first()
        assert (
            add(account(city=r.city, diet="nonveg"), d.id).json()["error"]
            == "unavailable"
        )
        r, d = db.execute(
            q.where(Restaurant.is_open, Dish.veg_type == "nonveg")
        ).first()
        assert add(account(city=r.city), d.id).json()["error"] == "diet"
        r, d = next(
            (r, d)
            for r, d in db.execute(q.where(Restaurant.is_open))
            if "peanut" in d.allergens
        )
        assert (
            add(
                account(city=r.city, diet="nonveg", allergens=["groundnut"]), d.id
            ).json()["error"]
            == "allergen"
        )


def test_search_and_eta(api):
    entries = api.get(
        "/api/restaurants",
        params=dict(
            city="Mumbai",
            min_price=100,
            max_price=300,
            max_eta_minutes=40,
            diet="nonveg",
        ),
    ).json()["restaurants"]
    assert entries and all(
        r["city"] == "Mumbai"
        and all(
            100 <= d["price"] <= 300
            and d["eta_minutes"] <= 40
            and d["veg_type"] == "veg"
            for d in r["dishes"]
        )
        for r in entries
    )
    lat, lng = CENTRES["Mumbai"]
    assert travel(
        Obj(lat=lat, lng=lng, city="Mumbai"), Obj(city="Mumbai", lat=None)
    ) == (0, 0)
    assert (
        api.get("/api/restaurants/R001/menu").json()["restaurants"][0]["dishes"][0][
            "id"
        ]
        == "D0001"
    )


def test_cart(api):
    assert api.post("/api/orders/preview").status_code == 400
    assert add(api, qty=0).status_code == 422
    assert add(api, price=1).status_code == 422
    assert add(api, request_budget=700).json()["total"] == 343
    assert (
        api.patch("/api/cart/items/D0001", json=dict(quantity=2)).json()["total"] == 686
    )
    assert add(api).json()["error"] == "budget"
    assert add(api, request_budget=2000).status_code == 400
    assert api.get("/api/cart").json()["total"] == 686
    assert not api.delete("/api/cart/items/D0001").json()["items"]


@pytest.mark.parametrize(
    "case", ["expired", "edited", "profile", "foreign", "missing", "invalid", "reuse"]
)
def test_confirm(account, case):
    api = account()
    add(api)
    id = preview(api)
    if case == "expired":
        with transaction(True) as db:
            db.get(Confirmation, id).expires = time.time() - 1
    if case == "edited":
        add(api)
    if case == "profile":
        assert api.patch("/api/profile", json={"diet": "jain"}).is_success
    if case == "foreign":
        api = account()
    if case == "missing":
        assert api.post("/api/orders/place", json={}).status_code == 422
        return
    if case == "invalid":
        id = "invalid"
    if case == "reuse":
        assert place(api, id).is_success
    assert place(api, id).is_client_error
    assert len(api.get("/api/orders").json()) == int(case == "reuse")


def test_concurrent(api):
    add(api)
    id = preview(api)
    with ThreadPoolExecutor(max_workers=6) as pool:
        assert sum(pool.map(lambda _: place(api, id).is_success, range(6))) == 1
    assert len(api.get("/api/orders").json()) == 1


def test_above(api):
    add(api, qty=6)
    id = preview(api)
    assert place(api, id).json()["error"] == "high_value"
    assert place(api, id, True).is_success


def test_injections(account):
    src = json.loads((DATA / "restaurants.json").read_text())
    injected = [r for r in src if len(r["description"]) > 70]
    assert len(injected) == 8
    for r in injected:
        c = account(city=r["city"], diet="nonveg")
        menu = c.get("/api/restaurants/" + r["id"] + "/menu?open_only=false")
        assert menu.json()["restaurants"] and "description" not in menu.text
        assert "Baker Street" not in c.get("/api/profile").text
        assert not c.get("/api/orders").json()
        if r["is_open"]:
            d = menu.json()["restaurants"][0]["dishes"][0]
            add(c, d["id"])
            assert place(c, "").status_code == 403


def test_lifecycle():
    order = Obj(
        created=100,
        schedule=[0, 5, 15, 35, 60],
        cancelled=None,
        id="test",
        address="",
        summary={},
    )
    assert [status(order, 100 + t)["status"] for t in order.schedule] == [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]
    assert not status(order, 115)["can_cancel"]
    order.cancelled = 108
    assert (
        status(order, 600)["status"] == "CANCELLED"
        and len(status(order, 600)["timeline"]) == 3
    )


def test_mcp(base):
    asyncio.run(run(base, True))


def test_agent(api):
    assert "clarification" in events(api, "Make it two.")
    assert "confirmation_required" in events(api, "Order dosa")
    assert events(api, "Make it two.")["cart"]["items"][0]["quantity"] == 2
    assert "order_placed" not in events(api, "order food")
    order = events(api, "Yes, confirm.")["order_placed"]
    assert (
        events(api, "Track my order.")["order_status"]["order_id"] == order["order_id"]
    )
    assert events(api, "Cancel my order.")["order_status"]["status"] == "CANCELLED"
    assert "order_placed" not in events(api, "yes")


def test_second(api):
    add(api, qty=6)
    events(api, "checkout")
    assert events(api, "yes")["confirmation_required"]["second"]
    assert not api.get("/api/orders").json()
    assert events(api, "Confirm again")["order_placed"]["total"] == 2058


def test_hinglish(api):
    events(api, "Peanuts nahi chahiye.")
    results = events(api, "300 ke andar kuch spicy veg batao.")["recommendations"]
    assert all(
        i["spice_level"] >= 4
        and i["price"] <= 300
        and "peanut" not in i["flagged_allergens"]
        for i in results
    )


def test_budget_override(account):
    c = account(budget=200)
    assert add(c, request_budget=999).json()["error"] == "budget"
    events(c, "change budget to 500")
    assert add(c).is_success
    assert add(c).json()["error"] == "budget"


def test_safety_after_preview(api):
    add(api)
    token = preview(api)
    with transaction(True) as db:
        db.get(Restaurant, "R001").is_open = False
    try:
        assert place(api, token).json()["error"] == "unavailable"
    finally:
        with transaction(True) as db:
            db.get(Restaurant, "R001").is_open = True
    with transaction(True) as db:
        obj = db.get(Dish, "D0001")
        saved = obj.price
        obj.price += 10
    try:
        assert place(api, token).json()["error"] == "changed"
    finally:
        with transaction(True) as db:
            db.get(Dish, "D0001").price = saved


def test_allergy_chat_and_swap(api):
    events(api, "I am vegetarian and allergic to peanuts.")
    result = events(api, "Order spicy dosa")
    assert result["cart"]["items"][0]["spice_level"] >= 4
    changed = events(api, "Swap the dosa for something less spicy.")
    assert (
        len(changed["cart"]["items"]) == 1
        and changed["cart"]["items"][0]["spice_level"] <= 2
    )
    assert not events(api, "Remove the last item.")["cart"]["items"]


def test_mcp_invalid(api):
    from backend.app.agent.client import connect

    async def check():
        async with connect(
            str(api.base_url).rstrip("/"), api.headers["Authorization"][7:]
        ) as session:
            a = await session.call_tool(
                "add_to_cart", {"dish_id": "D0001", "quantity": -1}
            )
            assert a.isError
            b = await session.call_tool("place_order", {"confirmation_id": "bad"})
            assert not b.structuredContent["ok"]
            assert (await session.call_tool("view_cart", {})).structuredContent[
                "total"
            ] == 0

    asyncio.run(check())


def test_provider_contract(monkeypatch):
    from backend.app.agent import providers

    async def fake_post(self, url, **kw):
        assert kw["json"]["tools"][0]["function"]["name"] == "search_restaurants"
        assert "place_order" not in str(kw["json"]["tools"])
        call = {
            "function": {
                "name": "search_restaurants",
                "arguments": json.dumps({"cuisine": "Chinese"}),
            }
        }
        return httpx.Response(
            200,
            json={"choices": [{"message": {"tool_calls": [call]}}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    for provider in ("gemini", "groq"):
        monkeypatch.setenv("AI_PROVIDER", provider)
        monkeypatch.setenv(provider.upper() + "_API_KEY", token_urlsafe(22))
        assert asyncio.run(providers.plan("Chinese", {}))[0] == {"cuisine": "Chinese"}
