"""Stateless Streamable HTTP transport. Each request carries its own JWT."""

import time
from typing import Any, Literal

from mcp.server.fastmcp import Context, FastMCP
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import ValidationError
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import auth, config
from .database import transaction
from .schemas import (
    Allergy,
    City,
    Diet,
    Edit,
    Filters,
    Money,
    Placement,
    Quantity,
    Selection,
)
from .services import commerce as shop
from .services import simulator
from .services.guardrails import Problem
from .services.insights import record

hosts = ["localhost:*", "127.0.0.1:*", "[::1]:*", "localhost", "127.0.0.1"]
origins = ["http://localhost:*", "http://127.0.0.1:*"]
if config.HOST:
    hosts.append(config.HOST)
    origins.append("https://" + config.HOST)
server = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    json_response=True,
    transport_security=TransportSecuritySettings(
        allowed_hosts=hosts, allowed_origins=origins
    ),
    log_level="WARNING",
)


def public_filters(fields):
    allowed = {
        "city",
        "diet",
        "max_price",
        "max_eta_minutes",
        "min_spice_level",
        "max_spice_level",
        "exclude_allergens",
    }
    return {k: v for k, v in fields.items() if k in allowed and v is not None}


def execute(ctx, tool, fn, write=False, inputs=None):
    started = time.perf_counter()
    uid = ctx.request_context.request.scope["twiggy_user"]
    try:
        with transaction(write) as db:
            result = {"ok": True, **fn(db, shop.user(db, uid))}
    except Problem as e:
        result = {"ok": False, "error": {"code": e.code, "message": e.message}}
    except ValidationError:
        result = {
            "ok": False,
            "error": {
                "code": "arguments",
                "message": "Check quantities, filters and allergen names.",
            },
        }

    record(uid, tool, started, result, inputs)
    return result


@server.tool()
def search_restaurants(
    ctx: Context,
    city: City | None = None,
    cuisine: str | None = None,
    restaurant_name: str | None = None,
    dish_name: str | None = None,
    diet: Diet | None = None,
    exclude_allergens: list[Allergy] | None = None,
    min_price: int = 0,
    max_price: int | None = None,
    min_rating: float = 0,
    min_spice_level: int = 0,
    max_spice_level: int = 5,
    max_eta_minutes: int | None = None,
    open_only: bool = True,
    limit: int = 20,
    less_spicy: bool = False,
) -> dict[str, Any]:
    """Search by city, cuisine, names, INR per dish, rating, 0–5 spice and ETA. less_spicy previews levels 0–2 without the old spice minimum. All other restrictions still apply."""
    fields = locals().copy()
    fields.pop("ctx")
    fields.pop("less_spicy")
    fields["exclude_allergens"] = exclude_allergens or []
    return execute(
        ctx,
        "search_restaurants",
        lambda db, u: shop.search(db, u, Filters(**fields), less_spicy=less_spicy),
        inputs=public_filters(fields),
    )


@server.tool()
def get_menu(
    ctx: Context,
    restaurant_id: str,
    dish_name: str | None = None,
    diet: Diet | None = None,
    exclude_allergens: list[Allergy] | None = None,
    min_price: int = 0,
    max_price: int | None = None,
    min_rating: float = 0,
    min_spice_level: int = 0,
    max_spice_level: int = 5,
    max_eta_minutes: int | None = None,
    open_only: bool = False,
) -> dict[str, Any]:
    """Read a restaurant menu using its original ID. Filtered dishes still carry an availability indicator. Unknown allergens fail closed."""
    fields = locals().copy()
    fields.pop("ctx")
    fields.pop("restaurant_id")
    fields["exclude_allergens"] = exclude_allergens or []
    return execute(
        ctx,
        "get_menu",
        lambda db, u: shop.search(db, u, Filters(**fields), restaurant_id),
        inputs=public_filters(fields),
    )


@server.tool()
def add_to_cart(
    ctx: Context,
    dish_id: str,
    quantity: Quantity = 1,
    operation: Literal["add", "set", "remove"] = "add",
    request_budget: Money | None = None,
    replace_id: str | None = None,
    selection: Selection | None = None,
) -> dict[str, Any]:
    """Add by ID, set quantity or remove. replace_id swaps atomically. request_budget caps the cart in INR. Optional selection applies proposed limits with an add or swap only if the cart version still matches."""
    return execute(
        ctx,
        "add_to_cart",
        lambda db, u: shop.edit(
            db,
            u,
            Edit(
                dish_id=dish_id,
                quantity=quantity,
                operation=operation,
                request_budget=request_budget,
                replace_id=replace_id,
            ),
            selection=selection,
        ),
        True,
        inputs={"quantity": quantity, "operation": operation},
    )


@server.tool()
def view_cart(ctx: Context) -> dict[str, Any]:
    """Inspect the caller's cart, line prices, ETA, total, active budget, diet and allergen checks."""
    return execute(
        ctx, "view_cart", lambda db, u: shop.summary(db, u, shop.cart(db, u))
    )


@server.tool()
def preview_order(ctx: Context) -> dict[str, Any]:
    """Revalidate cart and issue a short-lived single-use confirmation. Show the summary, address and total to the human and wait for approval."""
    return execute(ctx, "preview_order", shop.preview, True)


@server.tool()
def place_order(
    ctx: Context, confirmation_id: str, high_value_ack: bool = False
) -> dict[str, Any]:
    """Place once after human approval of this exact preview. Above INR 2000 obtain a second explicit approval, then set high_value_ack true."""
    return execute(
        ctx,
        "place_order",
        lambda db, u: shop.place(
            db,
            u,
            Placement(confirmation_id=confirmation_id, high_value_ack=high_value_ack),
        ),
        True,
    )


@server.tool()
def track_order(ctx: Context, order_id: str) -> dict[str, Any]:
    """Get one owned simulated order's timestamped timeline, ETA and cancellation eligibility."""
    return execute(ctx, "track_order", lambda db, u: simulator.track(db, u, order_id))


@server.tool()
def cancel_order(ctx: Context, order_id: str) -> dict[str, Any]:
    """Cancel one owned PLACED or ACCEPTED order when explicitly requested. Preparation and later states are final."""
    return execute(
        ctx, "cancel_order", lambda db, u: simulator.track(db, u, order_id, True), True
    )


transport = server.streamable_http_app()


async def protected(scope, receive, send):
    if scope["type"] == "http" and scope["path"].rstrip("/") == "/mcp":
        scheme, _, token = (
            Request(scope).headers.get("authorization", "").partition(" ")
        )
        try:
            scope["twiggy_user"] = auth.identify(
                token if scheme.lower() == "bearer" else ""
            )
        except Problem:
            return await JSONResponse(
                {"error": "unauthorized"}, 401, headers={"WWW-Authenticate": "Bearer"}
            )(scope, receive, send)
    await transport(scope, receive, send)
