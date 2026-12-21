"""Conservative local grammar for safety limits and clearly labelled demo mode."""

import re

from ..schemas import Filters
from ..services.guardrails import WORDS, combine
from . import providers


def quantity(text):
    if re.match(r"^(don|do) .+ add (kar|karo)$", text):
        return 2
    match = re.search(
        r"\b(?:make (?:it|that)|for|order|add|get(?: me)?|isko)\s+(\d+|two|three|four|one|do)\b(?!\s*(?:min|ke|rupees))",
        text,
    )
    if not match:
        return 1
    word = match[1]
    return (
        int(word)
        if word.isdigit()
        else {"two": 2, "three": 3, "four": 4, "one": 1, "do": 2}[word]
    )


def budget(text):
    match = re.search(
        r"(?:under|below|at most|budget(?: to| of| is)?|up to|within|max(?:imum)?)\s*₹?\s*([\d,]+)(?![\d,]|\s*min)|₹\s*([\d,]+)|([\d,]+)\s*(?:ke andar|rupayanchya aat)",
        text,
    )
    if match:
        value = next(x for x in match.groups() if x).replace(",", "")
        return int(value or "0")


def limits(t):
    result = {}
    if re.search(r"\bjain\b", t):
        result["diet"] = "jain"
    elif re.search(r"\bveg(?:etarian)?\b", re.sub(r"non[ -]veg", "nonveg", t)):
        result["diet"] = "veg"
    elif "eggetarian" in t:
        result["diet"] = "eggetarian"
    allergens = set()
    for match in re.finditer(r"\b[a-z_]+\b", re.sub(r"tree[ -]nuts?", "tree_nut", t)):
        word = match[0]
        if word in WORDS and (
            re.search(
                r"\b(no|avoid|allerg\w*|without|exclude|free of)\b[^,.]{0,35}$",
                match.string[: match.start()],
            )
            or re.match(r"[ -]+(free|nahi|nako)", match.string[match.end() :])
        ):
            allergens.add(WORDS[word])
    result["exclude_allergens"] = sorted(allergens)
    if re.search("less spicy|not spicy|mild|kam teekha|low spice", t):
        result["max_spice_level"] = 2
    elif re.search("spicy|teekha|tikha", t):
        result["min_spice_level"] = 4
    match = re.search(r"(\d+)\s*min", t)
    if match:
        result["max_eta_minutes"] = int(match[1])
    return result


def local_filters(t, names):
    result = {}
    match = re.search(r"\bfrom ([a-z ]+? \d+)\b", t)
    if match:
        result["restaurant_name"] = match[1]
    for cuisine in (
        "chinese",
        "dessert",
        "south indian",
        "north indian",
        "healthy",
        "street food",
        "seafood",
    ):
        if cuisine in t:
            result["cuisine"] = cuisine
            break
    t = (
        t.replace("biryanis", "biryani")
        .replace("prawns", "prawn")
        .replace("dosas", "dosa")
    )
    for alias, canonical in {
        "biriyani": "biryani",
        "briyani": "biryani",
        "panir": "paneer",
        "dosai": "dosa",
        "chhole": "chole",
    }.items():
        t = re.sub(r"\b" + alias + r"\b", canonical, t)
    terms = set(names) | {
        "chicken biryani",
        "biryani",
        "fried rice",
        "prawn curry",
        "dosa",
        "paneer",
        "khichdi",
        "idli",
        "paratha",
        "bowl",
        "chicken",
        "samosa",
        "chaat",
        "rice",
        "pizza",
        "burger",
        "pasta",
        "sushi",
        "noodles",
    }
    for term in sorted(terms, key=lambda s: (-len(s), s)):
        if re.search(r"\b" + re.escape(term) + r"\b", t) and not re.search(
            r"(no |without |avoid )" + re.escape(term), t
        ):
            result["dish_name"] = term
            break
    return result


async def filters(text, previous, names, swap):
    predicted, usage = await providers.plan(text, previous)
    if predicted is None:
        return None, usage
    specific = local_filters(text, names)
    if swap and " for " in text:
        specific = local_filters(text.split(" for ")[-1], names)
    old = previous if re.search(r"\b(that|same|instead|cheaper|those)\b", text) else {}
    fields = old | predicted | specific
    fields.update(
        combine(limits(text), Filters(**predicted).model_dump(exclude_unset=True))
    )
    return Filters(**fields).model_dump(exclude_none=True, exclude_defaults=True), usage
