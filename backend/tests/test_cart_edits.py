"""Cross the chat, MCP and SQLite boundaries for each cart edit."""

import pytest

from evals.run_evals import chat
from test_system import add, events, place, preview


def cart(api):
    return api.get("/api/cart").raise_for_status().json()


def lines(api, *ids):
    for dish_id in ids:
        add(api, dish_id).raise_for_status()


def expect_question(api, message):
    before = cart(api)
    reply = chat(api, message)
    assert cart(api) == before
    assert "clarification" in dict(reply)
    answer = "".join(data for event, data in reply if event == "text")
    assert "?" in answer
    assert all(
        data["tool"] == "view_cart" for event, data in reply if event == "tool_started"
    )
    assert not {
        "error",
        "tool_error",
        "order_placed",
        "confirmation_required",
    }.intersection(dict(reply))
    assert not api.get("/api/orders").json()
    return answer


@pytest.mark.parametrize(
    "message",
    [
        "Remove pizza",
        "Delete the fourth item",
        "Remove the first and second items",
        "Remove item 0",
        "Remove it",
        "Make it two",
        "Make the dosa five",
        "Make the dosa 0",
        "Don't make the dosa two",
        "Make the dosa two or three",
        "Do not remove the dosa",
        "Please don't swap the dosa for idli",
        "Swap the pizza for something less spicy",
        "Replace the dosa with",
        "Swap the dosa for a unicorn",
    ],
)
def test_unclear_edit_preserves_entire_cart(api, message):
    lines(api, "D0001", "D0005")
    expect_question(api, message)


@pytest.mark.parametrize(
    "message", ["Remove dosa", "Swap the dosa for idli", "Make the dosa two"]
)
def test_multiple_variants_need_a_choice(api, message):
    lines(api, "D0001", "D0008")
    expect_question(api, message)
    assert [i["id"] for i in events(api, "Remove item 2")["cart"]["items"]] == ["D0001"]


@pytest.mark.parametrize(
    "message",
    ["Remove the dosa", "Delete the first item", "Please remove item 1 from my cart"],
)
def test_remove_only_requested_line(api, message):
    lines(api, "D0001", "D0005")
    previous = preview(api)
    response = events(api, message)
    assert [i["id"] for i in response["cart"]["items"]] == ["D0005"]
    assert place(api, previous).json()["error"] == "changed"
    assert not api.get("/api/orders").json()


def test_choose_a_line_to_change_quantity(api):
    lines(api, "D0001", "D0005")
    result = events(api, "Make the first item two")
    assert [i["quantity"] for i in result["cart"]["items"]] == [2, 1]
    assert result["confirmation_required"]["total"] == cart(api)["total"]
    assert "order_placed" not in result


def test_swap_keeps_quantity_and_uses_destination_only(api):
    add(api, "D0001", qty=2).raise_for_status()
    lines(api, "D0003")
    result = events(api, "Replace the Mysore Masala Dosa with idli")
    items = result["cart"]["items"]
    assert len(items) == 2
    assert items[0]["id"] == "D0003"
    assert "idli" in items[1]["name"].lower() and items[1]["quantity"] == 2
    assert "confirmation_required" in result
    assert not api.get("/api/orders").json()


def test_wrong_target_cannot_clear_spice_minimum_or_approve(api):
    assert "confirmation_required" in events(api, "Order spicy dosa")
    assert cart(api)["limits"]["min_spice_level"] == 4
    expect_question(api, "Swap the pizza for something less spicy")
    assert "order_placed" not in events(api, "Yes, confirm")
    assert not api.get("/api/orders").json()


def test_recheck_positions_after_another_client_edits_cart(api):
    lines(api, "D0001", "D0008", "D0005")
    first = expect_question(api, "Remove the dosa")
    assert "1. Mysore Masala Dosa" in first and "2. Masala Dosa" in first
    api.delete("/api/cart/items/D0001").raise_for_status()
    refreshed = expect_question(api, "Remove item 2")
    assert "changed" in refreshed and "2. Idli Sambar" in refreshed
    assert [i["id"] for i in events(api, "Remove item 1")["cart"]["items"]] == ["D0005"]


def test_words_must_match_whole_tokens(api):
    lines(api, "D0010")
    expect_question(api, "Remove ice")
    assert not events(api, "Remove rice")["cart"]["items"]


def test_add_it_needs_one_suggestion_and_cannot_resurrect_removed_item(api):
    suggestions = events(api, "Show dosa")["recommendations"]
    assert len(suggestions) > 1
    expect_question(api, "Add it")
    assert (
        events(api, "Add the second one")["cart"]["items"][0]["id"]
        == suggestions[1]["id"]
    )
    assert not events(api, "Remove it")["cart"]["items"]
    expect_question(api, "Add the second one")


def test_quantity_change_cannot_exceed_budget(account):
    api = account(budget=400)
    lines(api, "D0001")
    before = cart(api)
    result = events(api, "Make the dosa two")
    assert result["refusal"]["reason"] == "budget"
    assert cart(api) == before
    assert not api.get("/api/orders").json()
