"""Resolve a single chat edit against the caller's current, ordered cart."""

import re
from dataclasses import dataclass
from typing import Literal

from .language import COUNT_PATTERN, parse_count

ORDINALS = {"first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4}


@dataclass(frozen=True)
class CartEdit:
    action: Literal["remove", "set", "swap", "clarify"]
    reference: str = ""
    amount: int = 1
    replacement: str = ""


def parse_edit(text: str) -> CartEdit | None:
    """None means another intent. An incomplete edit must never become a food search."""
    t = text.removeprefix("please ").removesuffix(" please")
    if re.search(r"\b(remove|delete|swap|replace)\b", t):
        if re.search(r"\b(and|or|except|not|never|don't|don’t)\b", t):
            return CartEdit("clarify")
        remove = re.fullmatch(r"(?:remove|delete) (.+?)(?: from (?:my |the )?cart)?", t)
        if remove:
            return CartEdit("remove", remove[1])
        swap = re.fullmatch(r"(?:swap|replace) (.+?) (?:for|with) (.+)", t)
        if swap:
            return CartEdit("swap", swap[1], replacement=swap[2])
        return CartEdit("clarify")

    change = re.fullmatch(rf"(?:make (.+?)|isko) ({COUNT_PATTERN})", t)
    if change:
        return CartEdit("set", change[1] or "it", parse_count(change[2]))
    if re.fullmatch(r"make (?:it|that) (?:less spicy|cheaper|similar|sasta)", t):
        return None
    if re.search(r"\b(?:make|isko)\b", t):
        return CartEdit("clarify")
    return None


def resolve_line(items: list[dict], reference: str) -> dict | None:
    """Only a unique phrase or an in-range cart position identifies a line."""
    ref = reference.removeprefix("the ").removeprefix("my ")
    if not items or not ref:
        return None
    if ref in {"it", "that", "this"}:
        return items[0] if len(items) == 1 else None
    position = re.fullmatch(r"(\w+)(?: (?:cart )?(?:one|item|dish))?", ref)
    if position:
        if position[1] == "last":
            return items[-1]
        if position[1] in ORDINALS:
            index = ORDINALS[position[1]]
            return items[index] if index < len(items) else None
    number = re.fullmatch(r"(?:(?:(?:cart )?item |number )#?|#)([0-9]+)", ref)
    if number:
        index = int(number[1]) - 1
        return items[index] if 0 <= index < len(items) else None

    # Match whole words, so "ice" does not select "rice". Two variants still
    # need a choice, even if one happens to have the shorter name.
    def tokens(value: str) -> str:
        return " " + " ".join(re.findall(r"\w+", value.lower())) + " "

    phrase = tokens(ref)
    if not phrase.strip():
        return None
    matches = [item for item in items if phrase in tokens(item["name"])]
    return matches[0] if len(matches) == 1 else None


def ask_for_line(items: list[dict]) -> str:
    if not items:
        return "Your cart is empty. Which dish would you like to add?"
    lines = [
        f"{n}. {item['name']} × {item['quantity']} (₹{item['subtotal']})"
        for n, item in enumerate(items[:6], 1)
    ]
    if len(items) > len(lines):
        lines.append("See the cart for more items")
    return (
        "Which cart item should I change? "
        + " · ".join(lines)
        + ". Try “remove item 1”, “make item 1 two” or “swap item 1 for idli”."
    )
