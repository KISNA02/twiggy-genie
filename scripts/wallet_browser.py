"""Optional slower browser check. Wait for a real simulated delivery and verify its chart."""

import os
import time
import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import httpx


def run(url):
    with httpx.Client(base_url=url, trust_env=False) as client:

        def post(path, **data):
            return client.post("/api/" + path, json=data).raise_for_status().json()

        token = post("eval/token")["token"]
        client.headers["Authorization"] = "Bearer " + token
        client.put(
            "/api/taste", json={"monthly": 3000, "daily": 550}
        ).raise_for_status()
        post("cart/items", dish_id="D2114")
        p = post("orders/preview")
        order = post("orders/place", confirmation_id=p["confirmation_id"])
        for _ in range(95):
            if (
                client.get("/api/orders/" + order["order_id"]).json()["status"]
                == "DELIVERED"
            ):
                break
            time.sleep(1)
        else:
            raise RuntimeError("Delivery timeout")
        assert client.get("/api/wallet").json()["monthly"] == 272
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"), headless=True
        )
        page = browser.new_page(viewport={"width": 1280, "height": 1160})
        page.goto(url)
        page.evaluate("(t)=>sessionStorage.setItem('token',t)", token)
        page.reload()
        page.get_by_text("Wallet insights", exact=True).click()
        expect(page.locator(".ring")).to_contain_text("100%")
        expect(page.locator(".panel")).to_contain_text("₹2728 left")
        if os.getenv("UI_CHECK_DIR"):
            page.screenshot(path=Path(os.environ["UI_CHECK_DIR"]) / "spending.png")
        page.get_by_text("My orders", exact=True).click()
        page.get_by_text("Review reorder", exact=True).click()
        expect(page.locator(".proposal")).to_contain_text("₹272")
        assert (awaiting := page.locator(".cartButton").inner_text()).endswith("0"), (
            awaiting
        )
        browser.close()
        print("Delivered spending, chart and reorder review passed")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8000")
    run(p.parse_args().url)
