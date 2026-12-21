import { useState } from "react";
import {
  Clock,
  ShoppingBag,
  ShieldCheck,
  Trash2,
  Plus,
  Minus,
  Search,
  Star,
  Copy,
  CircleCheck,
  Flame,
  Soup,
  IceCreamBowl,
  Salad,
} from "lucide-react";
import { api, Cart, Dish, Order } from "./api";
import { errorText } from "./Welcome";

export type Edit = (dish: Dish, operation?: string, qty?: number) => void;
export function Food({ dish: d, edit }: { dish: Dish; edit: Edit }) {
  const Icon =
    d.cuisine === "Desserts"
      ? IceCreamBowl
      : d.cuisine === "Healthy"
        ? Salad
        : Soup;
  return (
    <article className="food">
      <div className="flex items-center gap-3">
        <i>
          <Icon size={24} />
        </i>
        <div className="grow">
          <h3>{d.name}</h3>
          <small>
            {d.restaurant_name} · {d.cuisine}
          </small>
        </div>
        <strong>₹{d.price}</strong>
      </div>
      <div className="meta">
        <span>
          <Star size={14} />
          {d.rating}
        </span>
        <span>
          <Clock size={14} />
          {d.eta_minutes} min
        </span>
        <span>
          <Flame size={14} />
          {d.spice_level}/5
        </span>
        <span>
          {d.veg_type} {d.jain_friendly ? "· Jain" : ""}
        </span>
      </div>
      <div className="flex items-center gap-2 justify-between">
        <small>
          Allergens · {d.allergens.join(", ") || "None listed"}
          {d.flagged_allergens.some((t) => !d.allergens.includes(t)) &&
            " · Also flagged " +
              d.flagged_allergens
                .filter((t) => !d.allergens.includes(t))
                .join(", ")}
        </small>
        <button className="chip chosen" onClick={() => edit(d)}>
          <Plus size={15} />
          Add
        </button>
      </div>
    </article>
  );
}
export function Explore({ edit }: { edit: Edit }) {
  const [q, set] = useState(""),
    [dishes, show] = useState<Dish[]>([]),
    [message, note] = useState(
      "Search for a dish, cuisine or restaurant, or browse everything.",
    );
  async function find() {
    try {
      note("Checking menus…");
      const data = await api("restaurants");
      const choices: Dish[] = data.restaurants
        .flatMap((r: any) => r.dishes)
        .filter((d: Dish) =>
          [d.name, d.cuisine, d.restaurant_name]
            .join(" ")
            .toLowerCase()
            .includes(q.trim().toLowerCase()),
        );
      show(choices);
      note(
        choices.length
          ? choices.length + " matches · Open now"
          : "No matching dishes. Try another search.",
      );
    } catch (e) {
      note(errorText(e));
    }
  }
  return (
    <>
      <h2>Explore restaurants</h2>
      <form
        className="searchbar"
        onSubmit={(e) => {
          e.preventDefault();
          find();
        }}
      >
        <input
          aria-label="Search"
          value={q}
          placeholder="Dosa, Chinese, Chaat Hub…"
          onChange={(e) => set(e.target.value)}
        />
        <button className="dark">
          <Search size={16} />
          {q ? "Search" : "Browse all"}
        </button>
      </form>
      <p className="sub">{message}</p>
      {dishes.map((d) => (
        <Food key={d.id} dish={d} edit={edit} />
      ))}
    </>
  );
}
export function Basket({
  cart: c,
  edit,
  reset,
  preview,
  disabled,
}: {
  cart: Cart;
  edit: Edit;
  reset: () => void;
  preview: () => void;
  disabled: boolean;
}) {
  const safe =
    c.allergen_ok &&
    c.budget_ok &&
    c.diet_ok &&
    c.available &&
    c.constraints_ok;
  return (
    <>
      <div className="flex items-center justify-between">
        <h3 className="flex items-center gap-2">
          <ShoppingBag size={20} /> Your cart ({c.items.length})
        </h3>
        <button className="sub" onClick={reset}>
          Reset
        </button>
      </div>
      {!c.items.length ? (
        <div className="empty">
          <i>
            <ShoppingBag size={32} />
          </i>
          <h3>Your cart is empty</h3>
          <p>Ask Genie for a suggestion or browse restaurants.</p>
        </div>
      ) : (
        c.items.map((d) => (
          <div className="line" key={d.id}>
            <div className="flex justify-between gap-2">
              <b>{d.name}</b>
              <b>₹{d.subtotal}</b>
            </div>
            <small>
              {d.restaurant_name} · ₹{d.price} each
            </small>
            <div className="flex justify-between mt-2">
              <div className="step">
                <button
                  aria-label="Decrease"
                  disabled={disabled}
                  onClick={() =>
                    edit(
                      d,
                      d.quantity === 1 ? "remove" : "set",
                      Math.max(1, d.quantity - 1),
                    )
                  }
                >
                  <Minus size={15} />
                </button>
                {d.quantity}
                <button
                  aria-label="Increase"
                  disabled={disabled}
                  onClick={() => edit(d, "set", d.quantity + 1)}
                >
                  <Plus size={15} />
                </button>
              </div>
              <button aria-label="Remove" onClick={() => edit(d, "remove")}>
                <Trash2 size={16} />
              </button>
            </div>
          </div>
        ))
      )}
      <div className="checks">
        <span>
          <ShieldCheck size={17} />
          {c.diet_ok ? "Diet check passed" : "Diet conflict"}
        </span>
        <span>
          <ShieldCheck size={17} />
          {c.allergen_ok ? "Allergen filters applied" : "Allergen conflict"}
        </span>
        <small>Cross-contact cannot be ruled out.</small>
      </div>
      <p className="sub">
        {c.budget
          ? "Budget · ₹" + c.total + " of ₹" + c.budget
          : "No budget set"}
      </p>
      {c.budget && <progress value={c.total} max={c.budget} />}
      <h3 className="flex justify-between mt-4 mb-4">
        Total <span>₹{c.total}</span>
      </h3>
      {!safe && (
        <p role="alert">
          Cart needs review. Check availability, filters and budget.
        </p>
      )}
      <button
        className="primary w-full"
        disabled={disabled || !c.items.length || !safe}
        onClick={preview}
      >
        Preview order {c.total > 0 ? "· " + c.eta_minutes + " min" : ""}
      </button>
      <small className="block text-center mt-3">
        Reset clears the cart and chat filters.
      </small>
    </>
  );
}
export function Tracking({
  orders,
  cancel,
}: {
  orders: Order[];
  cancel: (o: Order) => void;
}) {
  return (
    <>
      <h2>My orders</h2>
      <p className="sub">Accelerated simulation · No real deliveries</p>
      {!orders.length && (
        <div className="empty">
          Your first confirmed order will appear here.
        </div>
      )}
      {orders.map((o) => (
        <article className="food" key={o.order_id}>
          <b>Order {o.order_id}</b>
          <h3 className="my-2">
            {o.status.replaceAll("_", " ")} · ₹{o.total}
          </h3>
          {o.items.map((d) => (
            <p key={d.id}>
              {d.quantity} × {d.name}
            </p>
          ))}
          <p>Estimated delivery · {o.eta_minutes} min</p>
          <div className="timeline">
            {o.timeline.map((s) => (
              <div key={s.status}>
                <CircleCheck size={16} />
                {s.status.replaceAll("_", " ")} ·{" "}
                {new Date(s.at).toLocaleTimeString()}
              </div>
            ))}
          </div>
          {o.can_cancel && (
            <button className="chip" onClick={() => cancel(o)}>
              Cancel order
            </button>
          )}
        </article>
      ))}
    </>
  );
}
export function Integration() {
  const [note, set] = useState("");
  const url = location.origin + "/mcp";
  const config = JSON.stringify(
    {
      mcpServers: {
        twiggy: {
          type: "http",
          url,
          headers: { Authorization: "Bearer <TOKEN>" },
        },
      },
    },
    null,
    2,
  );
  return (
    <section className="integration">
      <h2>MCP integration</h2>
      <p>
        Choose Streamable HTTP in MCP Inspector. Connect to <b>{url}</b> with
        the Authorization header set to Bearer followed by a space and your
        token.
      </p>
      <h3>Generate an isolated test token</h3>
      <pre>
        {"POST " +
          location.origin +
          '/api/eval/token\nContent-Type: application/json\n\n{"diet":"veg","city":"Bengaluru","allergens":["peanut"],"budget":500}'}
      </pre>
      <h3>Example client configuration</h3>
      <pre>{config}</pre>
      <button
        className="chip"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(config);
            set("Copied");
          } catch {
            set("Select and copy the example manually.");
          }
        }}
      >
        <Copy size={15} /> Copy configuration
      </button>{" "}
      {note}
      <p>
        Replace the placeholder locally. Never commit the token. See the README
        for Cursor and Inspector.
      </p>
      <h3>Eight available tools</h3>
      <div className="flex gap-2 flex-wrap">
        {"search_restaurants get_menu add_to_cart view_cart preview_order place_order track_order cancel_order"
          .split(" ")
          .map((t) => (
            <code key={t}>{t}</code>
          ))}
      </div>
    </section>
  );
}
