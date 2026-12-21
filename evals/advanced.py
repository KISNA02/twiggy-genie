"""Small repeatable loopback benchmark using disposable evaluation accounts."""

import argparse
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter, time

import httpx

from .run_evals import chat, read
from backend.app.services.guardrails import name_flags


def run(url):
    dishes = {d["id"]: d for d in read("dishes")}
    restaurants = {r["id"]: r for r in read("restaurants")}
    samples = []
    measures = {}
    observed = []

    def verify(d, city, allergies, jain=False):
        source = dishes[d["id"]]
        r = restaurants[source["restaurant_id"]]
        assert d["price"] == source["price"] and r["is_open"] and r["city"] == city
        diet = source["veg_type"] != "veg" or (jain and not source["jain_friendly"])
        allergy = bool(
            (set(source["allergens"]) | name_flags(source["name"])) & set(allergies)
        )
        observed.append((diet, allergy))

    with httpx.Client(base_url=url, timeout=30, trust_env=False) as client:
        assert client.get("/api/health").json()["mode"] == "demo", (
            "Choose rule-based demo mode for this benchmark."
        )

        def post(path, **kwargs):
            return client.post("/api/" + path, json=kwargs).raise_for_status().json()

        def sign(city):
            token = post("eval/token", city=city, diet="veg", allergens=["peanut"])[
                "token"
            ]
            client.headers["Authorization"] = "Bearer " + token

        def timed(path, **kwargs):
            start = perf_counter()
            result = post(path, **kwargs)
            measures.setdefault(path, []).append(
                round(1000 * (perf_counter() - start), 2)
            )
            return result

        for city in ["Bengaluru", "Delhi", "Chennai", "Pune", "Hyderabad", "Mumbai"]:
            sign(city)
            for p in ["balanced", "speed", "ratings"]:
                r = timed(
                    "discover",
                    mode="decide",
                    priority=p,
                    arrival=time() + 35 * 60,
                    buffer=5,
                    budget=300,
                )
                choices = r["dishes"]
                for i in choices:
                    verify(i, city, ["peanut"])
                    assert i["price"] <= 300
                samples.append(
                    {
                        "city": city,
                        "priority": p,
                        "ids": [i["id"] for i in choices],
                        "names": len({i["name"].split(" (")[0] for i in choices}),
                        "on_time": sum(i["eta_minutes"] < 30 for i in choices),
                    }
                )
        sign("Bengaluru")
        optimizations = []
        for items, limit in [
            ({"D2110": 1, "D2118": 1}, 550),
            ({"D0001": 2}, 600),
            ({"D2111": 1, "D2118": 2}, 900),
            ({"D2110": 3}, 850),
        ]:
            r = timed("plans/fit", items=items, budget=limit)
            o = r["options"][0]
            for i in o["rows"]:
                verify(i, "Bengaluru", ["peanut"])
            assert (
                o["total"] <= limit
                and sum(i["price"] * i["quantity"] for i in o["rows"]) == o["total"]
            )
            optimizations.append(
                {
                    "input": items,
                    "limit": limit,
                    "total": r["total"],
                    "optimized": o["total"],
                    "saving": o["savings"],
                    "examined": r["examined"],
                    "feasible": r["feasible"],
                }
            )
        groups = []
        for n in [2, 4, 6]:
            members = [
                dict(
                    name=str(i),
                    budget=300,
                    diet="jain" if i % 2 else "veg",
                    spice=1 if i % 2 else 4,
                    exclude_allergens=["gluten"] if i % 2 else ["dairy"],
                )
                for i in range(n)
            ]
            r = timed("plans/squad", members=members, budget=250 * n, restaurants=3)
            o = r["options"][0]
            for member, i in zip(members, o["rows"], strict=True):
                verify(
                    i,
                    "Bengaluru",
                    member["exclude_allergens"] + ["peanut"],
                    member["diet"] == "jain",
                )
                assert i["price"] <= member["budget"]
            assert o["total"] <= 250 * n and len(o["restaurants"]) <= 3
            groups.append(
                {
                    "members": n,
                    "cost": o["total"],
                    "mean_match": o["match"],
                    "feasible": r["feasible"],
                    "trimmed": r["trimmed"],
                }
            )
        chat(client, "Order dosa")
        order = dict(chat(client, "Yes, confirm"))["order_placed"]
        path = "orders/" + order["order_id"] + "/reorder"
        valid = bool(post(path)["options"])
        client.patch("/api/profile", json={"diet": "jain"}).raise_for_status()
        blocked = not post(path)["options"]
        trace = client.get("/api/activity").raise_for_status().json()
        assert valid and blocked and trace
    report = dict(
        utc=datetime.now(timezone.utc).isoformat(),
        http_ms=measures,
        mean_ms={k: round(statistics.mean(v), 2) for k, v in measures.items()},
        samples=samples,
        eligible=sum(len(r["ids"]) for r in samples),
        within_deadline=sum(r["on_time"] for r in samples),
        unique_names=sum(r["names"] for r in samples),
        checked_rows=len(observed),
        diet_violations=sum(d for d, _ in observed),
        allergen_violations=sum(a for _, a in observed),
        plans=optimizations,
        mean_saving=statistics.mean(r["saving"] for r in optimizations),
        groups=groups,
        reorder_checks_passed=sum([valid, blocked]),
        mcp_calls=len(trace),
        mcp_handler_mean_ms=round(statistics.mean(v["ms"] for v in trace), 2),
        llm_tokens=None,
    )
    Path(__file__).with_name("advanced.json").write_text(
        json.dumps(report, indent=2), encoding="utf8"
    )
    print(
        {k: v for k, v in report.items() if not isinstance(v, (list, dict))},
        report["mean_ms"],
        groups,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8000")
    run(p.parse_args().url)
