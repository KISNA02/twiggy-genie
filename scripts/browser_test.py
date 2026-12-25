"""Optional Chromium smoke test. No tokens, credentials or screenshots saved by default."""

import argparse
import os
import secrets
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def run(url, mobile=False):
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH"), headless=True
        )
        page = browser.new_context(
            viewport={
                "width": 390 if mobile else 1340,
                "height": 844 if mobile else 900,
            }
        ).new_page()
        page.set_default_timeout(6500)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(url)

        def click(name):
            page.get_by_role("button", name=name, exact=True).first.click()

        def snap(name):
            if os.getenv("UI_CHECK_DIR"):
                page.screenshot(
                    path=str(
                        Path(os.environ["UI_CHECK_DIR"]) / f"{name}{int(mobile)}.png"
                    ),
                    full_page=True,
                )
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        expect(page.get_by_role("heading", level=1)).to_be_visible()
        page.evaluate("document.fonts.ready")
        snap("landing")
        if mobile:
            click("Try a demo")
        else:
            email = secrets.token_hex(8) + "@example.invalid"
            pw = secrets.token_urlsafe(21)
            click("Start ordering")
            page.get_by_label("Name", exact=True).fill("Reviewer")
            page.get_by_label("Email").fill(email)
            page.get_by_label("Password").fill(pw)
            page.get_by_label("Delivery address").fill("Demo lane")
            click("Create account")
            click("Log out")
            click("Log in")
            page.get_by_label("Email").fill(email)
            page.get_by_label("Password").fill(pw)
            page.locator("form button").last.click()
        page.get_by_placeholder("Tell Genie", exact=False).wait_for()
        snap("dashboard")

        def say(msg):
            page.get_by_label("Message", exact=True).fill(msg)
            click("Send")

        say("Order a dosa")
        expect(page.get_by_role("button", name="Yes, confirm")).to_be_visible()
        snap("preview")
        say("Confirm?")
        expect(page.locator(".reply").last).to_contain_text("No order was placed")
        expect(page.get_by_role("button", name="Yes, confirm")).to_have_count(0)
        say("Preview")
        expect(page.get_by_role("button", name="Yes, confirm")).to_be_visible()
        say("Remove pizza")
        expect(page.locator(".reply").last).to_contain_text("Which cart item")
        expect(page.locator(".reply").last).to_contain_text("remove item 1")
        expect(page.get_by_role("button", name="Yes, confirm")).to_have_count(0)
        snap("clarification")
        if mobile:
            click("Cart")
        expect(page.locator(".step")).to_contain_text("1")
        click("Increase")
        expect(page.locator(".step")).to_contain_text("2")
        page.get_by_role("button", name="Preview order", exact=False).click()
        expect(page.get_by_role("button", name="Yes, confirm")).to_be_visible()
        click("Yes, confirm")
        expect(
            page.get_by_text("Tracking is simulated.", exact=False).last
        ).to_be_visible()
        if mobile:
            click("Navigation")
        click("My orders")
        expect(page.get_by_text("PLACED", exact=False).first).to_be_visible()
        click("Cancel order")
        expect(page.get_by_text("CANCELLED", exact=False).first).to_be_visible()
        snap("tracking")
        if mobile:
            click("Navigation")
        click("Explore restaurants")
        page.get_by_label("Search", exact=True).fill("dosa")
        click("Search")
        expect(page.locator(".food").first).to_be_visible()
        assert not errors, errors
        browser.close()
        print("Fresh Chromium journey OK", "mobile" if mobile else "desktop")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000")
    args = ap.parse_args()
    for mobile in [False, True]:
        run(args.url, mobile)
