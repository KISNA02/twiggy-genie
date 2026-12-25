"""Conservative local grammar for safety limits and clearly labelled demo mode."""

import re

from ..schemas import Filters
from ..services.guardrails import WORDS, combine
from . import providers

COUNTS = {"one": 1, "two": 2, "three": 3, "four": 4, "do": 2}
COUNT_PATTERN = r"\d+|" + "|".join(COUNTS)


def action_clarification(message: str) -> str | None:
    """Check the original wording before punctuation is removed for command matching."""
    raw = " ".join(message.lower().split())
    if re.search(
        r"^(?:please )?wait\b|\b(?:don['’]?t|do not|never(?! mind\b)|no longer|not yet|hold off|"
        r"not (?:add|order|confirm|place|cancel)|mat (?:karo|karna))\b",
        raw,
    ):
        return "I haven't changed anything. What would you like instead? Please repeat any restrictions."
    if re.search(r"\bor\b", raw):
        return "Which option should I use? Please give one choice and repeat any restrictions."
    if not re.search(r"[?？؟…]|\.\s*\.|^(?:should|could|can|would) (?:i|we)\b", raw):
        return None

    if re.search(r"\bcancel\b", raw):
        return "Do you want to cancel your latest order? Nothing was cancelled. Type “cancel my order” to proceed."
    if re.search(r"\b(?:yes|haan|confirm|place|checkout)\b", raw):
        return "No order was placed. Would you like to review your cart? Type “preview” before confirming."
    if re.search(r"\b(?:change|set|raise)\b.*\bbudget\b", raw):
        return "Your budget is unchanged. What limit should I use? Type “change budget to” followed by the amount."
    if re.search(r"\b(?:add|remove|delete|replace|swap|make|isko)\b", raw):
        return "Your cart is unchanged. Which cart action do you want? Please give one clear instruction."
    # Preserve explicit discovery, cart inspection and tracking questions.
    if re.match(r"^(?:please )?(?:show|suggest|find|recommend)\b", raw):
        return None
    if re.search(r"\b(?:view|check|what.*in)\b.*\bcart\b", raw):
        return None
    if re.fullmatch(
        r"cart|(?:please )?track(?: my| the)? order(?: please)?", raw.strip("!?.")
    ):
        return None
    return "Are you browsing or ordering? Say “show” or “order” followed by a dish and any restrictions."


def parse_count(word: str) -> int:
    return int(word) if word.isdigit() else COUNTS[word]


def quantity(text):
    if re.match(r"^(don|do) .+ add (kar|karo)$", text):
        return 2
    match = re.search(
        rf"\b(?:make (?:it|that)|for|order|add|get(?: me)?|isko)\s+({COUNT_PATTERN})\b(?!\s*(?:min|ke|rupees))",
        text,
    )
    return parse_count(match[1]) if match else 1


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


async def filters(text, previous, names):
    predicted, usage = await providers.plan(text, previous)
    if predicted is None:
        return None, usage
    specific = local_filters(text, names)
    old = previous if re.search(r"\b(that|same|instead|cheaper|those)\b", text) else {}
    fields = old | predicted | specific
    fields.update(
        combine(limits(text), Filters(**predicted).model_dump(exclude_unset=True))
    )
    return Filters(**fields).model_dump(exclude_none=True, exclude_defaults=True), usage
