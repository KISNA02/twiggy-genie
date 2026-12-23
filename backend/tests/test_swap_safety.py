"""A search or a refused replacement must never partially edit the cart."""

import asyncio

import pytest

from backend.app.agent.client import connect
from test_cart_edits import cart
from test_system import add, events, place, preview


def spicy_cart(api):
    events(api, "Peanuts nahi chahiye")
    assert "confirmation_required" in events(api, "Order spicy veg dosa under ₹900")
    before = cart(api)
    assert before["limits"]["min_spice_level"] == 4
    assert before["limits"]["exclude_allergens"] == ["peanut"]
    assert before["budget"] == 900
    return before


@pytest.mark.parametrize("pronoun", ["it", "that"])
def test_milder_search_only_suggests(api, pronoun):
    before = spicy_cart(api)
    result = events(api, f"Make {pronoun} less spicy")
    assert result["recommendations"]
    for dish in result["recommendations"]:
        assert dish["spice_level"] <= 2
        assert dish["veg_type"] == "veg"
        assert "peanut" not in dish["flagged_allergens"]
        assert dish["price"] + before["total"] <= 900
    assert cart(api) == before
    assert "confirmation_required" not in result
    assert "order_placed" not in events(api, "Yes, confirm")


@pytest.mark.parametrize(
    "destination,reason",
    [
        ("something less spicy under ₹1", "budget"),
        ("something less spicy in 1 min", "no_match"),
        ("idli without dairy under ₹1", "no_match"),
        ("something less spicy under ₹1000", "budget"),
    ],
)
def test_unsuccessful_swap_keeps_cart_and_limits(api, destination, reason):
    before = spicy_cart(api)
    result = events(api, "Swap the dosa for " + destination)
    assert cart(api) == before
    assert result["refusal"]["reason"] == reason
    assert (
        not {"confirmation_required", "recommendations", "alternatives"} & result.keys()
    )
    assert "order_placed" not in events(api, "Yes, confirm")


def test_milder_swap_preserves_other_rules_and_invalidates_once(api):
    before = spicy_cart(api)
    token = preview(api)
    result = events(
        api, "Swap the dosa for something less spicy without dairy under ₹800"
    )
    after = cart(api)
    assert "confirmation_required" in result
    assert after["version"] == before["version"] + 1
    assert after["limits"]["diet"] == "veg"
    assert after["limits"]["exclude_allergens"] == ["dairy", "peanut"]
    assert after["limits"]["max_spice_level"] == 2
    assert after["limits"].get("min_spice_level", 0) == 0
    assert after["items"][0]["spice_level"] <= 2
    assert after["total"] <= after["budget"] == 800
    assert place(api, token).json()["error"] == "changed"


def test_conflict_with_second_line_rolls_back_entire_swap(api):
    spicy_cart(api)
    choices = events(api, "Show spicy veg food")["recommendations"]
    other = next(i for i in choices if i["id"] != cart(api)["items"][0]["id"])
    add(api, other["id"]).raise_for_status()
    before = cart(api)
    result = events(api, "Swap item 1 for something less spicy under ₹850")
    assert result["refusal"]["reason"] == "constraints"
    assert cart(api) == before
    assert "confirmation_required" not in result
    assert "order_placed" not in events(api, "Yes, confirm")


def test_milder_selection_after_comparison_applies_on_add(api):
    events(api, "Show spicy dosas")
    before = cart(api)
    mild = events(api, "Make that less spicy")["recommendations"]
    compared = events(api, "Compare the first and second options")["recommendations"]
    assert {i["id"] for i in compared} == {i["id"] for i in mild[:2]}
    assert cart(api) == before
    result = events(api, "Add the second one")
    after = cart(api)
    assert "confirmation_required" in result
    assert after["items"][0]["id"] == compared[1]["id"]
    assert after["limits"]["max_spice_level"] == 2
    assert after["version"] == before["version"] + 1


def test_stale_mild_choice_cannot_change_a_newer_cart(api):
    events(api, "Show spicy dosas")
    assert events(api, "Make it less spicy")["recommendations"]
    events(api, "Change budget to ₹650")
    before = cart(api)
    result = events(api, "Add the first one")
    assert result["refusal"]["reason"] == "changed"
    assert cart(api) == before


def test_adding_suggestion_cannot_silently_replace_spicy_item(api):
    before = spicy_cart(api)
    assert events(api, "Please make it less spicy")["recommendations"]
    result = events(api, "Add the first one")
    assert result["refusal"]["reason"] == "constraints"
    assert cart(api) == before


def test_mcp_rechecks_version_and_caps_inside_swap(api):
    before = spicy_cart(api)
    source = before["items"][0]["id"]
    alternative = events(api, "Make it less spicy")["recommendations"][0]["id"]

    async def check():
        async with connect(
            str(api.base_url).rstrip("/"), api.headers["Authorization"][7:]
        ) as session:
            proposed = {"cart_version": before["version"], "less_spicy": True}
            swap = {"dish_id": alternative, "replace_id": source, "selection": proposed}
            for changes, code in [
                (
                    {"selection": proposed | {"cart_version": before["version"] - 1}},
                    "changed",
                ),
                ({"request_budget": 901}, "budget"),
                ({"operation": "remove", "dish_id": source}, "arguments"),
                ({"dish_id": source}, "constraints"),
            ]:
                result = await session.call_tool("add_to_cart", swap | changes)
                assert result.structuredContent["error"]["code"] == code
                assert cart(api) == before
            bad = await session.call_tool(
                "add_to_cart", swap | {"selection": proposed | {"assigned": {}}}
            )
            assert bad.isError
            assert cart(api) == before

    asyncio.run(check())


def test_comparing_mild_options_in_fresh_cart_does_not_write(api):
    before = cart(api)
    assert events(api, "Make it less spicy")["recommendations"]
    assert events(api, "Compare first and second")["recommendations"]
    assert cart(api) == before


def test_unclear_replacement_does_not_queue_an_add(api):
    before = spicy_cart(api)
    result = events(api, "Swap item 1 for suggested food options under ₹800")
    assert "clarification" in result
    assert "clarification" in events(api, "Add the first one")
    assert cart(api) == before
