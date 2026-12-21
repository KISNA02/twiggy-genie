from typing import Annotated, Literal

from pydantic import Field

from .schemas import Allergy, Diet, Money, Quantity, Strict

Short = Annotated[str, Field(max_length=80)]
ID = Annotated[str, Field(pattern=r"^D[0-9]{4}$")]
Priority = Literal[
    "balanced", "affordability", "speed", "ratings", "familiar", "variety"
]
Spice = Annotated[int, Field(ge=0, le=5)]


class Settings(Strict):
    priority: Priority = "balanced"
    cuisine: Short = ""
    spice: Spice | None = None
    monthly: Money | None = None
    weekly: Money | None = None
    daily: Money | None = None
    threshold: int = Field(80, ge=1, le=100)


class Signal(Strict):
    action: Literal[
        "favourites",
        "restaurants",
        "compare",
        "like",
        "dislike",
        "less",
        "view",
        "clear_compare",
        "clear",
        "reset",
    ]
    id: Short = ""


class Preferences(Strict):
    diet: Diet | None = None
    exclude_allergens: list[Allergy] = Field(default_factory=list, max_length=12)
    budget: Money | None = None
    max_eta_minutes: int | None = Field(None, ge=1, le=1440)
    arrival: float | None = Field(None, gt=0, lt=1e11)
    buffer: int = Field(0, ge=0, le=120)
    min_spice_level: Spice = 0
    max_spice_level: Spice = 5
    spice: Spice | None = None
    cuisine: Short = ""
    priority: Priority | None = None
    query: Short = ""
    mood: Literal[
        "",
        "Quick breakfast",
        "Comfort food",
        "Spicy craving",
        "Something sweet",
        "Light meal",
        "College lunch break",
        "Hostel dinner",
        "Family dinner",
        "Celebration",
        "Budget meal",
        "Late evening snack",
    ] = ""
    people: int = Field(1, ge=1, le=12)
    restaurant: Short = ""


class Browse(Preferences):
    mode: Literal["explore", "decide", "compare", "favourites", "similar", "home"] = (
        "explore"
    )
    ids: list[ID] = Field(default_factory=list, max_length=4)
    sort: Literal["match", "price", "speed", "rating"] = "match"
    offset: int = Field(0, ge=0, le=3000)


class Pick(Strict):
    id: ID
    quantity: Quantity = 1
    preferences: Preferences = Preferences()


class Member(Strict):
    name: str = Field(min_length=1, max_length=40)
    diet: Diet = "nonveg"
    exclude_allergens: list[Allergy] = Field(default_factory=list, max_length=12)
    budget: Money | None = None
    spice: Spice | None = None
    cuisine: Short = ""
    preferred: Short = ""
    dislike: Short = ""


class Squad(Preferences):
    name: Short = "Dinner"
    members: list[Member] = Field(min_length=2, max_length=12)
    restaurants: int = Field(3, ge=1, le=12)
    budget: Money


class Fit(Preferences):
    items: dict[ID, Quantity] = Field(min_length=1, max_length=14)
    budget: Money
    same_restaurant: bool = False


class Apply(Strict):
    option: int = Field(ge=0, le=5)
    approve: Literal[True]
