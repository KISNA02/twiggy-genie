import asyncio
import re
import time
from contextlib import suppress

from sqlalchemy import select

from .. import config
from ..database import transaction
from ..models import Conversation, Dish, Order
from ..schemas import CartLimits
from ..services import commerce as shop
from ..services import discovery as find
from ..services import plans
from ..services.guardrails import Problem, combine, require
from .cart_edits import ORDINALS, ask_for_line, parse_edit, resolve_line
from .client import connect
from .language import action_clarification, budget, filters, limits, quantity
from .providers import mode

# Striped locks bound memory and serialize turns for a given user in one worker.
locks = [asyncio.Lock() for _ in range(128)]
YES = {
    "yes",
    "yes confirm",
    "yes place order",
    "confirm",
    "confirm order",
    "place order",
    "haan",
    "haan confirm",
    "confirm again",
}


def proposed_budget(current, cap, approved=False):
    if cap is None:
        return current
    require(0 < cap <= 1000000, "budget", "Please specify a positive budget.")
    require(
        approved or current is None or cap <= current,
        "budget",
        f"Your active limit is ₹{current}. Say ‘change budget to {cap}’ to approve the increase.",
    )
    return cap


class Turn:
    def __init__(self, uid, message, send, received):
        self.received = received
        self.uid, self.message, self.send = uid, message, send
        self.text = re.sub(
            r"\s+", " ", message.lower().strip().strip("!?.").replace(", ", " ")
        )
        self.count = 0
        with transaction() as db:
            self.state = db.get(Conversation, uid).state.copy()
            self.latest = db.scalar(
                select(Order.id)
                .where(Order.user_id == uid)
                .order_by(Order.created.desc())
            )

    async def call(self, name, **args):
        self.count += 1
        require(
            self.count <= 8,
            "limit",
            "Too many tool calls. Please try a shorter request.",
        )
        self.send("tool_started", {"tool": name})
        started = time.perf_counter()
        result = await self.session.call_tool(name, args)
        elapsed = round((time.perf_counter() - started) * 1000, 2)
        data = result.structuredContent or {}
        if result.isError or not data.get("ok"):
            err = data.get(
                "error",
                {
                    "code": "arguments",
                    "message": "Please check your quantities and filters.",
                },
            )
            self.send("tool_error", {"tool": name, **err})
            raise Problem(err["code"], err["message"])
        self.send("tool_completed", {"tool": name, "ms": elapsed})
        if name in ("add_to_cart", "view_cart"):
            self.send("cart", data)
        return data

    def constrain(self, extra, cap, approved=False):
        with transaction(True) as db:
            u = shop.user(db, self.uid)
            c = shop.cart(db, u)
            rule = combine(c.restrictions, extra)
            current = c.request_budget if c.request_budget is not None else u.budget
            active = proposed_budget(current, cap, approved)
            if rule != c.restrictions or (cap is not None and cap != c.request_budget):
                c.restrictions = rule
                if cap is not None:
                    c.request_budget = cap
                shop.invalidate(db, c)
            return active

    def remember_options(self, rows, selection=None):
        self.state.pop("selection", None)
        if not rows:
            self.state.pop("options", None)
            self.state.pop("suggested", None)
            return
        self.state["options"] = [r["id"] for r in rows]
        self.state["suggested"] = rows[0]["id"]
        if selection:
            self.state["selection"] = selection

    async def preview(self):
        cart = await self.call("view_cart")
        if not cart["items"]:
            return "Your cart is empty. What would you like to eat?"
        p = await self.call("preview_order")
        self.state["pending"] = {
            k: p[k]
            for k in (
                "confirmation_id",
                "high_value_required",
                "total",
                "version",
                "expires_at",
            )
        }
        self.send(
            "confirmation_required",
            {k: v for k, v in p.items() if k != "confirmation_id"},
        )
        items = ", ".join(
            f"{i['quantity']} × {i['name']} (₹{i['subtotal']})" for i in p["items"]
        )
        extra = " This needs two confirmations." if p["high_value_required"] else ""
        return f"{items}. Total ₹{p['total']} · {p['eta_minutes']} min to {p['address']}.{extra} Reply “Yes, confirm” to continue."

    async def run(self):
        t = self.text
        pending = self.state.pop("pending", None)
        question = action_clarification(self.message)
        if question:
            self.remember_options([])
            self.send("clarification", {})
            return question
        listed_version = self.state.pop("listed_version", None)
        if t in YES:
            if not pending or self.received <= pending.get("shown", 0):
                return "There’s no active preview. Would you like to preview your cart?"
            if pending["high_value_required"] and not pending.get("first"):
                current = await self.call("view_cart")
                require(
                    current["version"] == pending["version"],
                    "changed",
                    "Your cart changed. Preview again.",
                )
                self.state["pending"] = pending | {"first": True}
                self.send(
                    "confirmation_required", {"second": True, "total": pending["total"]}
                )
                return f"Your total is ₹{pending['total']}, above ₹2,000. Please confirm again to place the order."
            order = await self.call(
                "place_order",
                confirmation_id=pending["confirmation_id"],
                high_value_ack=pending.get("first", False),
            )
            self.state = {}
            self.send("order_placed", order)
            return f"Order {order['order_id']} placed for ₹{order['total']}. Estimated delivery in {order['eta_minutes']} minutes. Tracking is simulated."
        if t in ("no", "stop", "never mind", "cancel", "no thanks"):
            return "I stopped checkout. Your cart has not been cleared."
        if re.fullmatch(
            r"(?:please )?(track|cancel)(?: my| the)? order(?: please)?|mera order track karo|majha order kuthe aahe",
            t,
        ):
            if not self.latest:
                return "You have no orders yet."
            order = await self.call(
                "cancel_order"
                if t.startswith(("cancel", "please cancel"))
                else "track_order",
                order_id=self.latest,
            )
            self.send("order_status", order)
            return f"Order {self.latest} · {order['status'].replace('_', ' ')} · ₹{order['total']}."
        if t in (
            "preview",
            "preview order",
            "checkout",
            "order food",
            "place my order",
            "order",
            "order now",
        ):
            return await self.preview()
        if re.search(r"\b(show|view|check|what.*in)\b.*cart|^cart$", t):
            c = await self.call("view_cart")
            self.state["listed_version"] = c["version"]
            return (
                " · ".join(
                    f"{n}. {d['quantity']} × {d['name']}"
                    for n, d in enumerate(c["items"], 1)
                )
                or "Your cart is empty"
            ) + f" · ₹{c['total']}."
        if (
            re.search(r"\b(allerg\w*|intoleran\w*)\b", t)
            and not limits(t)["exclude_allergens"]
        ):
            return "Which supported allergen should I exclude? I can’t check an unknown allergy."
        edit = parse_edit(t)
        if edit:
            current = await self.call("view_cart")
            items = current["items"]
            changed = (
                listed_version is not None and listed_version != current["version"]
            )
            line = resolve_line(items, edit.reference)
            if changed or not line:
                self.state["listed_version"] = current["version"]
                self.send("clarification", {})
                return ("Your cart changed. " if changed else "") + ask_for_line(items)
            if edit.action == "set" and not 1 <= edit.amount <= 100:
                self.send("clarification", {})
                return "What quantity would you like? Enter a number from 1 to 100."
            if edit.action == "swap":
                return await self.search(
                    edit.replacement, line["quantity"], replacing=line, current=current
                )
            await self.call(
                "add_to_cart",
                dish_id=line["id"],
                operation=edit.action,
                quantity=edit.amount,
            )
            if edit.action == "remove":
                self.remember_options([])
                return f"Removed {line['name']} from your cart."
            return await self.preview()
        cap = budget(t)
        approved = bool(
            re.fullmatch(r"(?:change|set|raise) (?:my )?budget to ₹?[\d,]+", t)
        )
        if approved:
            self.constrain({}, cap, True)
            return f"Cart budget set to ₹{cap}. What would you like to order?"
        if re.fullmatch(
            r"(?:peanuts?|milk|eggs?|soy|gluten|tree nuts?|dairy|shellfish) nahi chahiye",
            t,
        ):
            self.constrain(limits(t), cap)
            return (
                "I’ll exclude "
                + ", ".join(limits(t)["exclude_allergens"])
                + " from this cart. What would you like?"
            )
        if t.startswith("reorder") or "my usual" in t or "previous dinner" in t:
            self.constrain(limits(t), cap)
            from datetime import datetime, timedelta

            from ..services.insights import IST

            with transaction(True) as db:
                u = shop.user(db, self.uid)
                orders = [o for o in find.history(db, u) if not o.cancelled]
                if "yesterday" in t:
                    yesterday = datetime.now(IST).date() - timedelta(days=1)
                    orders = [
                        o
                        for o in orders
                        if datetime.fromtimestamp(o.created, IST).date() == yesterday
                    ]
                if "dinner" in t:
                    orders = [
                        o
                        for o in orders
                        if datetime.fromtimestamp(o.created, IST).hour >= 18
                    ]
                if not orders:
                    return (
                        "No matching order found. Would you like to explore the menu?"
                    )
                if "usual" in t:
                    from collections import Counter

                    def basket(o):
                        return tuple(
                            sorted((i["id"], i["quantity"]) for i in o.summary["items"])
                        )

                    freq = Counter(map(basket, orders))
                    orders.sort(key=lambda o: -freq[basket(o)])
                if "similar" in t:
                    from ..planning_types import Browse

                    source = orders[0].summary["items"][0]
                    rows = find.browse(
                        db, u, Browse(mode="similar", ids=[source["id"]])
                    )["dishes"][:3]
                    if not rows:
                        return (
                            "No matching alternatives found for your previous dinner."
                        )
                    self.remember_options(rows)
                    self.send("alternatives", rows)
                    return (
                        "Alternatives to "
                        + source["name"]
                        + ". Which one would you like?"
                    )
                proposal = plans.reorder(db, u, orders[0].id)
            self.send("reorder", proposal)
            return (
                "Review today’s menu and prices below. Apply the proposal to your cart, then preview to confirm."
                if proposal["options"]
                else "This meal needs changes. Check current restrictions, budget or group assignments."
            )
        offered = self.state.get("options", [])
        choose = re.fullmatch(
            r"add (?:the )?(first|second|third)(?: one| option| dish)?", t
        )
        if choose or t in ("add it", "add that"):
            pos = ORDINALS[choose[1]] if choose else 0
            if pos >= len(offered) or (not choose and len(offered) != 1):
                self.send("clarification", {})
                if not offered:
                    return "Which dish? Ask me to show options first."
                return "Which suggestion should I add? Choose one of the options by position."
            kwargs = (
                {"selection": self.state["selection"]}
                if "selection" in self.state
                else {}
            )
            await self.call("add_to_cart", dish_id=offered[pos], quantity=1, **kwargs)
            self.state.pop("selection", None)
            return await self.preview()
        if t.removeprefix("please ").removesuffix(" please") in (
            "make it less spicy",
            "make that less spicy",
        ):
            return await self.search(
                t, 1, similar=True, current=await self.call("view_cart")
            )
        if t.startswith("compare "):
            indexes = [ORDINALS[w] for w in t.split() if w in ORDINALS]
            if len(indexes) < 2 or max(indexes) >= len(offered):
                return "Which two previous suggestions should I compare?"
            extra = limits(t)
            selection = self.state.get("selection", {})
            if cap is not None or any(extra.values()):
                self.constrain(extra, cap)
            with transaction() as db:
                u = shop.user(db, self.uid)
                c = shop.cart(db, u)
                active = c.request_budget if c.request_budget is not None else u.budget
                if selection and selection["cart_version"] != c.version:
                    self.remember_options([])
                    return "Your cart changed. Shall I search again?"
                rule = combine(
                    c.restrictions,
                    selection,
                    less_spicy=selection.get("less_spicy", False),
                )
                selections = [
                    i
                    for d, i in find.records(db, u, [offered[j] for j in indexes])
                    if not find.excluded(d, i, u, rule, active)
                ]
            if len(selections) < 2:
                return "The earlier choices no longer match. Shall I search again?"
            self.send("recommendations", selections)
            self.remember_options(selections, selection)
            return " · ".join(
                f"{i['name']} ₹{i['price']} ({i['eta_minutes']} min)"
                for i in selections
            )
        self.constrain(limits(t), cap)
        similar = bool(re.search("similar|ki jagah|less spicy|sasta|cheaper", t))
        return await self.search(t, quantity(t), similar=similar)

    async def search(self, t, qty, *, similar=False, replacing=None, current=None):
        # A swap searches only its destination. The source is already a cart ID.
        with transaction() as db:
            names = {
                s.split(" (")[0].lower()
                for s in db.scalars(select(Dish.name).distinct())
            }
        try:
            args, usage = await filters(t, self.state.get("filters", {}), names)
        except Exception:
            self.send("provider_error", {})
            return "I couldn’t process the request. Please check the AI connection or try a simpler request."
        if usage:
            self.send(
                "usage",
                {
                    k: usage.get(k)
                    for k in ("prompt_tokens", "completion_tokens", "total_tokens")
                },
            )
        if similar and args is not None:
            args = {
                k: v
                for k, v in args.items()
                if k not in ("dish_name", "restaurant_name", "cuisine")
            }
        if args is None or (
            not similar
            and not args.get("dish_name")
            and not args.get("cuisine")
            and not args.get("restaurant_name")
            and not re.search(
                r"lunch|dinner|meal|food|spicy|breakfast|dessert|snack|teekha|batao|khana|dakhav|dikhao|pahije",
                t,
            )
        ):
            self.send("clarification", {})
            return "What dish or cuisine would you like?"
        # Swaps and milder suggestions are speculative. The first cart write
        # must include both the selected item and its proposed limits.
        selection = None
        cap = budget(t)
        if current is not None:
            active = proposed_budget(current["budget"], cap)
            milder = "less spicy" in t
            if milder:
                args.pop("min_spice_level", None)
            selection = {k: v for k, v in args.items() if k in CartLimits.model_fields}
            selection.update(cart_version=current["version"], less_spicy=milder)
        else:
            active = self.constrain(args, cap)
        search_args = args.copy()
        if selection and selection["less_spicy"]:
            search_args["less_spicy"] = True
        results = await self.call("search_restaurants", **search_args)
        choices = [
            d
            for r in results["restaurants"]
            for d in r["dishes"]
            if d["available"] and (not replacing or d["id"] != replacing["id"])
        ]
        if not choices:
            self.remember_options([])
            self.send("refusal", {"reason": "no_match"})
            if selection:
                return "No match fits those limits. Your cart is unchanged. Try a different dish?"
            from ..planning_types import Browse

            with transaction(True) as db:
                u = shop.user(db, self.uid)
                remaining = (
                    None
                    if active is None
                    else active - shop.summary(db, u, shop.cart(db, u))["total"]
                )
                other = (
                    find.browse(
                        db,
                        u,
                        Browse(mode="home", budget=remaining, people=min(12, qty)),
                    )
                    if qty > 0 and qty <= 12 and (remaining is None or remaining > 0)
                    else {}
                )
            if other.get("dishes"):
                options = other["dishes"][:3]
                self.send("alternatives", options)
                self.remember_options(options)
                return "No exact match is available with those limits. Here are different options within the active restrictions. Would you like one instead?"

            return "No matching dish is available with your current filters. Would you like a different dish?"
        choices.sort(key=lambda i: (i["price"], -i["rating"], i["eta_minutes"]))
        c = current if current is not None else await self.call("view_cart")
        remaining = (
            None
            if active is None
            else active - c["total"] + (replacing["subtotal"] if replacing else 0)
        )
        if remaining is not None and choices[0]["price"] * qty > remaining:
            self.remember_options([])
            cost = choices[0]["price"] * qty
            self.send("refusal", {"reason": "budget"})
            return f"{qty} would cost at least ₹{cost}. You have ₹{remaining} left. Change the quantity or budget?"
        choices = [
            d for d in choices if remaining is None or d["price"] * qty <= remaining
        ]
        if similar:
            previous = self.state.get("suggested")
            reference = next((i for i in choices if i["id"] == previous), None) or (
                c["items"][-1] if c["items"] else None
            )
            if not reference and previous:
                with transaction() as db:
                    found = find.records(db, shop.user(db, self.uid), [previous])
                    if found:
                        reference = found[0][1]
            if "ki jagah" in t:
                choices = [
                    i
                    for i in choices
                    if t.split(" ki jagah")[0] not in i["name"].lower()
                ]
            if reference:
                choices = [i for i in choices if i["id"] != reference["id"]]
                if re.search("sasta|cheaper", t):
                    choices = [i for i in choices if i["price"] < reference["price"]]
                else:
                    choices.sort(key=lambda i: -find.similarity(i, reference))
            if not choices:
                return "No suitable alternative fits your current limits. Try another dish?"
        if self.count >= 6:
            return "Please preview the cart to continue."
        # Keep the commerce ordering of exact hits. Attach explanations for displayed choices only.
        from ..planning_types import Browse

        with transaction(True) as db:
            u = shop.user(db, self.uid)
            taste = find.taste(db, u)
            learned = find.learned(db, u, taste)
            preferences = Browse(
                cuisine=(args.get("cuisine") or "")[:80],
                query=(args.get("dish_name") or "")[:80],
            )
            for i, d in enumerate(choices[:3]):
                choices[i] = find.score(d, preferences, remaining, taste, learned)
        show_options = (
            re.search(
                r"\b(suggest|show|find|options|batao|recommendations|recommend)\b", t
            )
            or similar
            or "allergic" in t
            or re.search(r"\b(dikhao|dakhav|sujhao)\b", t)
        )
        if show_options and replacing:
            self.remember_options([])
            self.send("clarification", {})
            return "Which dish should replace it? Please name the replacement and any limits."
        if not show_options:
            self.remember_options([])
            kwargs = (
                {
                    "replace_id": replacing["id"],
                    "request_budget": cap,
                    "selection": selection,
                }
                if replacing
                else {}
            )
            await self.call(
                "add_to_cart", dish_id=choices[0]["id"], quantity=qty, **kwargs
            )
        self.state["filters"] = args
        self.state["quantity"] = qty
        if show_options:
            self.remember_options(choices[:3], selection)
            self.send("recommendations", choices[:3])
            if selection and c["items"] and c["limits"].get("min_spice_level", 0) > 2:
                return "Here are milder options. Your cart is unchanged. To replace a dish, say “swap item 1 for something less spicy”."
            return "These options match the recorded filters. Which would you like?"
        self.remember_options(choices[:1])
        self.send("recommendations", choices[:1])
        return await self.preview()


async def stream(uid, token, message):
    received = time.time()
    queue = asyncio.Queue()

    def send(event, data):
        queue.put_nowait((event, data))

    async def process():
        async with locks[hash(uid) % len(locks)]:
            turn = Turn(uid, message, send, received)
            try:
                async with connect(f"http://127.0.0.1:{config.PORT}", token) as session:
                    turn.session = session
                    try:
                        answer = await turn.run()
                    except Problem as e:
                        answer = e.message
                        send("refusal", {"reason": e.code})
            except Exception:
                send(
                    "error",
                    {
                        "message": "MCP connection failed. Check the cart before retrying."
                    },
                )
                answer = "I couldn’t finish this request. Please check your cart."
                turn.state.pop("pending", None)
            for part in re.findall(r"\S+\s*", answer):
                send("text", part)
                await asyncio.sleep(0.007)
            if "pending" in turn.state:
                turn.state["pending"]["shown"] = time.time()
            with transaction(True) as db:
                chat = db.get(Conversation, uid)
                chat.state = turn.state
                chat.history = (
                    chat.history
                    + [
                        {"role": "user", "text": message},
                        {"role": "assistant", "text": answer},
                    ]
                )[-30:]
            send("done", {"mode": mode(), "calls": turn.count})

    task = asyncio.create_task(process())
    task.add_done_callback(lambda _: send(None, None))
    try:
        while True:
            event, data = await queue.get()
            if event is None:
                await task
                break
            yield event, data
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
