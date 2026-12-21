import time
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace as Obj

import pytest
from sqlalchemy import select
from test_system import add, events, place, preview

from backend.app.database import transaction
from backend.app.models import Cart, Restaurant
from backend.app.services.insights import wallet


def post(c, path, **kw):
    return c.post("/api/" + path, json=kw).raise_for_status().json()


def test_decide(api):
    d = post(
        api,
        "discover",
        mode="decide",
        budget=300,
        min_spice_level=4,
        exclude_allergens=["groundnut"],
    )
    assert len({i["id"] for i in d["dishes"]}) == 3
    for i in d["dishes"]:
        assert i["price"] <= 300 and i["veg_type"] == "veg" and i["spice_level"] >= 4
        assert "peanut" not in i["flagged_allergens"]
        assert i["match"] == round(sum(v["points"] for v in i["parts"].values()))
        assert "History" not in i["parts"]
    home = post(api, "discover", mode="home")["dishes"]
    assert len({i["name"].split(" (")[0] for i in home}) == len(home)
    assert post(api, "discover", budget=1)["excluded"]["Over budget"] > 0


def test_ranking(account):
    a, b = account(), account()
    r = post(a, "discover", query="dosai")["dishes"][0]
    post(a, "signals", action="favourites", id=r["id"])
    assert post(a, "discover", mode="favourites")["count"] == 1
    assert not post(b, "discover", mode="favourites")["dishes"]
    a.put("/api/taste", json={"priority": "speed"}).raise_for_status()
    s = post(a, "discover", ids=[r["id"]])["dishes"][0]
    assert s["parts"]["Delivery"]["weight"] > r["parts"]["Delivery"]["weight"]
    assert "History" in s["parts"]


def test_search(api):
    assert post(api, "discover", query="dosaa")["count"] > 0
    assert post(api, "discover", query="pizza")["suggestions"]
    assert any(
        i["spice_level"] == 0
        for i in post(api, "discover", max_spice_level=0)["dishes"]
    )
    r = post(api, "discover", mode="similar", ids=["D2110"])
    assert all(
        i["id"] != "D2110" and i["difference"] == i["price"] - 341 for i in r["dishes"]
    )
    assert r["dishes"][0]["similarity"] == 100


def test_deadline(api):
    assert not post(api, "discover", arrival=time.time() - 1)["dishes"]
    limit = {"arrival": time.time() + 2100, "buffer": 5}
    dishes = post(api, "discover", **limit)["dishes"]
    assert dishes and all(d["eta_minutes"] < 30 for d in dishes)
    post(api, "pick", id=dishes[0]["id"], preferences=limit)
    token = preview(api)
    with transaction(True) as db:
        c = db.scalar(
            select(Cart).where(Cart.user_id == api.get("/api/profile").json()["id"])
        )
        c.restrictions = c.restrictions | {"deadline": time.time() - 1}
    assert place(api, token).is_client_error
    assert not api.get("/api/orders").json()


def test_fit(account):
    a, b = account(), account()
    result = post(a, "plans/fit", budget=550, items={"D2110": 1, "D2118": 1})
    m = result["options"][0]
    assert result["total"] == 613 and m["total"] == 544 and m["savings"] == 69
    assert {r["id"] for r in m["rows"]} == {"D2114", "D2118"}
    assert not a.get("/api/cart").json()["items"]
    path = "/api/plans/" + result["plan_id"] + "/apply"
    data = {"option": 0, "approve": True}
    assert b.post(path, json=data).status_code == 404
    assert a.post(path, json=data | {"approve": False}).status_code == 422
    with ThreadPoolExecutor(3) as pool:
        assert (
            sum(pool.map(lambda _: a.post(path, json=data).is_success, range(3))) == 1
        )
    assert a.get("/api/cart").json()["total"] == 544


def test_changed(api):
    add(api)
    result = post(api, "plans/fit", budget=550, items={"D2110": 1, "D2118": 1})
    with transaction(True) as db:
        db.get(Restaurant, "R085").is_open = False
    try:
        assert api.post(
            "/api/plans/" + result["plan_id"] + "/apply",
            json={"option": 0, "approve": True},
        ).is_client_error
        assert api.get("/api/cart").json()["total"] == 343
    finally:
        with transaction(True) as db:
            db.get(Restaurant, "R085").is_open = True


def test_squad(account):
    a = account(diet="veg", allergens=["milk"])
    members = [
        {"name": "A", "diet": "jain", "exclude_allergens": ["gluten"], "budget": 230},
        {
            "name": "B",
            "diet": "nonveg",
            "exclude_allergens": ["groundnut"],
            "budget": 275,
        },
    ]
    r = post(a, "plans/squad", members=members, budget=500, restaurants=2)
    assert len(r["options"]) == 5
    for g in r["options"]:
        x, y = g["rows"]
        assert x["jain_friendly"] and y["veg_type"] == "veg"
        assert x["price"] <= 230 and y["price"] <= 275 and g["total"] <= 500
        assert (
            "gluten" not in x["flagged_allergens"]
            and "peanut" not in y["flagged_allergens"]
        )
        assert all("dairy" not in d["flagged_allergens"] for d in (x, y))
    post(a, "plans/" + r["plan_id"] + "/apply", option=0, approve=True)
    assert add(a).is_client_error
    assert preview(a)
    a.delete("/api/cart")
    assert a.post(
        "/api/plans/squad", json={"members": members, "budget": 10}
    ).is_client_error


def test_reorder(api):
    add(api)
    o = place(api, preview(api)).json()
    path = "orders/" + o["order_id"] + "/reorder"
    assert post(api, path)["options"][0]["total"] == 343
    api.patch("/api/profile", json={"diet": "jain"}).raise_for_status()
    assert not post(api, path)["options"]
    assert not api.get("/api/cart").json()["items"]


def test_expenses():
    now = 1800000000
    row = dict(
        created=now - 200,
        schedule=[0, 1, 2, 3, 4],
        id="x",
        address="",
        summary={
            "total": 150,
            "items": [{"cuisine": "Indian", "restaurant_name": "A", "subtotal": 150}],
        },
    )
    w = wallet(
        [Obj(**row, cancelled=None), Obj(**row, cancelled=now - 199)],
        {"monthly": 500},
        now,
    )
    assert w["count"] == 1 and w["monthly"] == 150 and w["remaining"] == 350


@pytest.mark.parametrize(
    "message",
    [
        "Mujhe ₹300 ke andar spicy veg khana chahiye",
        "Mala spicy veg food pahije",
        "300 rupayanchya aat kahi tari dakhav",
        "Don dosa add kar",
    ],
)
def test_phrases(api, message):
    result = events(api, message)
    assert result["recommendations"]
    if "300" in message:
        assert all(i["price"] <= 300 for i in result["recommendations"])
    if "Don" in message:
        assert result["cart"]["items"][0]["quantity"] == 2


def test_trace(account):
    a, b = account(), account()
    d = events(a, "Show dosa")["recommendations"]
    assert events(a, "Add the second one")["cart"]["items"][0]["id"] == d[1]["id"]
    trace = a.get("/api/activity")
    assert "confirmation_id" not in trace.text and "address" not in trace.text
    assert trace.json()[0]["tool"] == "preview_order" and trace.json()[0]["ms"] > 0
    assert not b.get("/api/activity").json()


def test_changing_limits(api):
    post(api, "pick", id="D0001", preferences={"budget": 800})
    api.patch("/api/profile", json={"budget": 300}).raise_for_status()
    assert api.post("/api/orders/preview").json()["error"] == "budget"


def test_metadata_exclusion(api):
    from backend.app.models import Dish

    with transaction(True) as db:
        d = db.get(Dish, "D0001")
        old = d.allergens
        d.allergens = None
    try:
        assert add(api).json()["error"] == "allergen"
        r = post(api, "discover", ids=["D0001"])
        assert not r["dishes"] and r["excluded"]["Missing allergen information"] == 1
    finally:
        with transaction(True) as db:
            db.get(Dish, "D0001").allergens = old


def test_closed_city(api):
    with transaction(True) as db:
        was_open = list(
            db.scalars(
                select(Restaurant.id).where(
                    Restaurant.city == "Bengaluru", Restaurant.is_open
                )
            )
        )
        for key in was_open:
            db.get(Restaurant, key).is_open = False
    try:
        assert post(api, "discover", mode="home")["dishes"] == []
    finally:
        with transaction(True) as db:
            for key in was_open:
                db.get(Restaurant, key).is_open = True


def test_reorder_text(api):
    add(api)
    place(api, preview(api))
    result = events(api, "Reorder my meal under ₹200")
    assert not result["reorder"]["options"]
    assert not api.get("/api/cart").json()["items"]


def test_options(api):
    old = events(api, "Show spicy dosas")["recommendations"]
    new = events(api, "Compare the first and third options")["recommendations"]
    assert {i["id"] for i in new} == {old[0]["id"], old[2]["id"]}
    assert all(
        i["spice_level"] <= 2
        for i in events(api, "Make it less spicy")["recommendations"]
    )


def test_fallback(api):
    res = events(api, "Order a pizza under ₹300, no milk")
    assert res["refusal"] and res["alternatives"]
    assert all(
        "dairy" not in i["flagged_allergens"] and i["price"] <= 300
        for i in res["alternatives"]
    )
    assert not api.get("/api/cart").json()["items"]
