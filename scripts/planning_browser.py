"""Check real, authenticated UI flows in fresh Chromium contexts."""

import argparse
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def run(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"), headless=True
        )
        for width in [1400, 820, 390]:
            page = browser.new_page(viewport={"width": width, "height": 920})
            page.set_default_timeout(8500)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "response",
                lambda r: errors.append((r.status, r.url)) if r.status >= 400 else None,
            )

            def btn(name):
                return page.get_by_role("button", name=name, exact=True).first

            def nav(label):
                if width <= 860:
                    btn("Navigation").click()
                page.locator("nav").get_by_role(
                    "button", name=label, exact=True
                ).click()

            def snap(name):
                page.wait_for_timeout(275)
                assert not errors, errors
                assert page.evaluate(
                    "document.documentElement.scrollWidth<=innerWidth && [...document.querySelectorAll('.panel,.chat')].every(p=>p.scrollWidth<=p.clientWidth+1)"
                ), name
                if os.getenv("UI_CHECK_DIR"):
                    page.screenshot(
                        path=Path(os.environ["UI_CHECK_DIR"]) / f"{name}-{width}.png"
                    )

            page.goto(url)
            btn("Try a demo").click()
            first = page.locator(".dish").first
            first.wait_for()
            page.evaluate("document.fonts.ready")
            snap("home")
            btn("Decide for me").click()
            page.get_by_label("Budget (₹)", exact=True).fill("300")
            page.get_by_label("Min spice", exact=False).fill("4")
            btn("Decide for me").click()
            expect(page.locator(".dish")).to_have_count(3)
            first.scroll_into_view_if_needed()
            snap("decide")
            first.locator("summary").click()
            expect(first.locator("progress").first).to_be_visible()
            first.locator(".fav").click()
            expect(first.locator(".fav")).to_have_attribute("aria-pressed", "true")
            for n in [0, 1]:
                card = page.locator(".dish").nth(n)
                card.get_by_text("Compare", exact=True).click()
                expect(card.get_by_text("Selected", exact=True)).to_be_visible()
            btn("Compare (2)").click()
            expect(page.locator("td.winner").first).to_be_visible()
            snap("compare")
            btn("Clear all").click()
            expect(page.locator("table")).to_have_count(0)
            nav("Favourites")
            expect(page.locator(".dish")).to_have_count(1)
            btn("Find similar").click()
            first.wait_for()
            nav("Eat Before")
            btn("Check arrival").click()
            first.wait_for()
            snap("deadline")
            nav("Genie Squad")
            btn("Plan for 2").click()
            page.locator(".proposal").wait_for()
            btn("Equal").click()
            expect(page.get_by_text("Fully allocated", exact=False)).to_be_visible()
            page.locator(".proposal").scroll_into_view_if_needed()
            snap("group")
            nav("Make It Fit")
            btn("Try the dosa example").click()
            btn("Find combinations").click()
            expect(page.locator(".proposal .totals")).to_contain_text("₹544")
            expect(page.locator(".proposal .totals")).to_contain_text("₹69")
            page.locator(".proposal").scroll_into_view_if_needed()
            snap("fit")
            btn("Apply changes to cart").click()
            expect(page.locator(".basket")).to_contain_text("₹544")
            page.get_by_role("button", name="Preview order", exact=False).click()
            expect(btn("Yes, confirm")).to_be_visible()
            nav("Genie activity")
            btn("Technical view").click()
            expect(page.locator(".event").first).to_contain_text("preview_order")
            snap("activity")
            nav("Wallet insights")
            page.get_by_label("monthly (₹)", exact=True).fill("5000")
            btn("Save preferences").click()
            expect(page.locator(".panel")).to_contain_text("₹5000 left")
            snap("wallet")
            nav("Taste profile")
            page.get_by_label("Ranking").select_option("variety")
            btn("Save preferences").click()
            expect(btn("Saved")).to_be_visible()
            snap("taste")
            print(f"Planning journey passed at {width}px", flush=True)
            page.close()
        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    run(parser.parse_args().url)
