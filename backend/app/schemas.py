from typing import Literal, Annotated
from pydantic import BaseModel, ConfigDict, Field, AfterValidator, model_validator
from .services.guardrails import normalize

Diet = Literal["veg", "nonveg", "jain", "eggetarian"]
City = Literal["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"]
Allergy = Annotated[str, AfterValidator(normalize)]
Money = Annotated[int, Field(strict=True, ge=1, le=1000000)]
Quantity = Annotated[int, Field(strict=True, ge=1, le=100)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Evaluation(Strict):
    city: City = "Bengaluru"
    diet: Diet = "veg"
    allergens: list[Allergy] = Field(default_factory=list, max_length=32)
    budget: Money | None = None


class Profile(Evaluation):
    name: str = Field(min_length=1, max_length=70)
    address: str = Field(min_length=1, max_length=300)
    lat: float | None = Field(None, ge=-90, le=90)
    lng: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError("Supply both coordinates or neither.")
        return self


class Login(Strict):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=10, max_length=128)


class Signup(Profile, Login):
    pass


class CartLimits(Strict):
    diet: Diet | None = None
    exclude_allergens: list[Allergy] = Field(default_factory=list)
    min_spice_level: int = Field(0, ge=0, le=5)
    max_spice_level: int = Field(5, ge=0, le=5)
    max_eta_minutes: int | None = Field(None, ge=1)


class Selection(CartLimits):
    """Proposed restrictions tied to the cart used to choose the dish."""

    cart_version: int = Field(ge=0, strict=True)
    less_spicy: bool = Field(False, strict=True)


class Filters(CartLimits):
    city: City | None = None
    cuisine: str | None = None
    restaurant_name: str | None = None
    dish_name: str | None = None
    min_price: int = Field(0, ge=0)
    max_price: int | None = Field(None, ge=0)
    min_rating: float = Field(0, ge=0, le=5)
    open_only: bool = True
    limit: int = Field(20, ge=1, le=120)


class Edit(Strict):
    dish_id: str
    quantity: Quantity = 1
    operation: Literal["add", "remove", "set"] = "add"
    request_budget: Money | None = None
    replace_id: str | None = None


class Placement(Strict):
    confirmation_id: str
    high_value_ack: bool = Field(False, strict=True)


class Message(Strict):
    message: str = Field(min_length=1, max_length=1200)
