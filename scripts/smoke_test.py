"""Non-destructive by default. --order creates and cancels one simulated order."""

import argparse, asyncio
import httpx
from backend.app.agent.client import connect


async def run(url, order):
    async with httpx.AsyncClient(base_url=url, trust_env=False) as client:
        assert (await client.get("/api/health")).json()["ready"]
        assert (await client.post("/mcp")).status_code == 401
        assert (
            await client.post("/mcp", headers={"Authorization": "Bearer invalid"})
        ).status_code == 401
        token = (
            (
                await client.post(
                    "/api/eval/token", json={"city": "Bengaluru", "diet": "veg"}
                )
            )
            .raise_for_status()
            .json()["token"]
        )
    async with connect(url, token) as session:
        names = {t.name for t in (await session.list_tools()).tools}
        assert names == set(
            "search_restaurants get_menu add_to_cart view_cart preview_order place_order track_order cancel_order".split()
        )
        print("Discovered", sorted(names))

        async def call(name, **kw):
            res = await session.call_tool(name, kw)
            assert (
                not res.isError
                and res.structuredContent
                and res.structuredContent["ok"]
            ), res.content[0].text[:200]
            print(name, "OK")
            return res.structuredContent

        assert (await call("search_restaurants", limit=1))["restaurants"]
        assert (await call("get_menu", restaurant_id="R001"))["restaurants"][0][
            "id"
        ] == "R001"
        assert not (await call("view_cart"))["items"]
        if order:
            await call("add_to_cart", dish_id="D0001")
            p = await call("preview_order")
            o = await call("place_order", confirmation_id=p["confirmation_id"])
            await call("track_order", order_id=o["order_id"])
            assert (await call("cancel_order", order_id=o["order_id"]))[
                "status"
            ] == "CANCELLED"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    ap.add_argument("--order", action="store_true")
    args = ap.parse_args()
    asyncio.run(run(args.url.rstrip("/"), args.order))
