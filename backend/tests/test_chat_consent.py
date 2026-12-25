"""Chat must distinguish approval from an uncertain or negated action."""

import pytest
from test_cart_edits import cart, expect_question
from test_system import add, events, place, preview


@pytest.mark.parametrize(
    "question",
    [
        "Yes?",
        "Confirm?",
        "Yes, confirm?!",
        "Place order?",
        "Haan?",
        "Confirm order？",
        "Yes...",
        "Confirm…",
        "Haan confirm؟",
    ],
)
def test_question_is_not_approval(api, question):
    add(api).raise_for_status()
    assert "confirmation_required" in events(api, "Checkout")
    expect_question(api, question)
    assert "order_placed" not in events(api, "Yes, confirm")
    assert not api.get("/api/orders").json()
    assert "confirmation_required" in events(api, "Preview")
    assert "order_placed" in events(api, "Yes, confirm!")


@pytest.mark.parametrize("stage", [1, 2])
def test_uncertainty_ends_high_value_checkout(api, stage):
    add(api, qty=6).raise_for_status()
    assert events(api, "Checkout")["confirmation_required"]["total"] > 2000
    if stage == 2:
        assert events(api, "Yes")["confirmation_required"]["second"]
    expect_question(api, "Confirm again?" if stage == 2 else "Yes?")
    assert "confirmation_required" not in events(api, "Yes, confirm")
    assert not api.get("/api/orders").json()


@pytest.mark.parametrize(
    "message",
    [
        "Cancel my order?",
        "Please cancel my order?",
    ],
)
def test_cancel_question_leaves_order_active(api, message):
    add(api).raise_for_status()
    order_id = place(api, preview(api)).raise_for_status().json()["order_id"]
    result = events(api, message)
    order = api.get(f"/api/orders/{order_id}").raise_for_status().json()
    assert order["status"] != "CANCELLED"
    assert "clarification" in result and result["done"]["calls"] == 0
    assert events(api, "Cancel my order.")["order_status"]["status"] == "CANCELLED"


@pytest.mark.parametrize(
    "message",
    [
        "Change budget to ₹900?",
        "Raise my budget to 900?",
        "Remove item 1?",
        "Make it two?",
        "Swap item 1 for idli?",
        "Order a dosa?",
        "Please don't order a dosa",
        "Don’t add idli",
        "Do not order dosa under ₹10",
        "Never order a dosa",
        "I don't want a dosa",
        "Order a dosa or idli under ₹10",
        "Add one or two dosas",
        "Dosa or idli?",
        "Should I order dosa",
        "Check dosa?",
        "Dosa add mat karo",
    ],
)
def test_uncertain_request_preserves_cart_and_budget(account, message):
    api = account(budget=500)
    add(api).raise_for_status()
    assert "confirmation_required" in events(api, "Preview")
    expect_question(api, message)
    assert "order_placed" not in events(api, "Yes")
    assert not api.get("/api/orders").json()


def test_explicit_budget_and_dish_constraints_still_work(account):
    api = account(budget=500)
    events(api, "Change my budget to 750.")
    assert cart(api)["budget"] == 750
    result = events(api, "Order a dosa without peanuts, not spicy")
    assert "confirmation_required" in result
    assert cart(api)["limits"]["exclude_allergens"] == ["peanut"]
    assert cart(api)["items"][0]["spice_level"] <= 2


def test_clear_read_questions_do_not_turn_into_checkout(api):
    assert events(api, "Show me dosas?")["recommendations"]
    assert not events(api, "What's in my cart?")["cart"]["items"]
    add(api).raise_for_status()
    placed = place(api, preview(api)).raise_for_status().json()
    assert (
        events(api, "Track my order?")["order_status"]["order_id"] == placed["order_id"]
    )


def test_unclear_choice_cannot_reuse_a_previous_suggestion(api):
    assert events(api, "Show dosas")["recommendations"]
    expect_question(api, "Add the first or second one")
    expect_question(api, "Add the first one")
