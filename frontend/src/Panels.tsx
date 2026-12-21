import { Proposal } from "./Planner";
import { Fields, useApp, timeLabel } from "./Discover";
import { Photo } from "./Photo";
import { useState } from "react";
import {
  ShoppingBag,
  ShieldCheck,
  Trash2,
  Plus,
  Minus,
  Copy,
  CircleCheck,
} from "lucide-react";
import { api, Cart, Dish, Order } from "./api";

export type Edit = (dish: Dish, operation?: string, qty?: number) => void;
export function Basket({
  fit,
  cart: c,
  edit,
  reset,
  preview,
  disabled,
}: {
  fit: () => void;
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
            <Photo name={d.name} />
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
      <div className={"checks " + (safe ? "" : "needs")}>
        <b>Food Safety Guard</b>
        <span>
          {c.available ? "Restaurants available" : "Restaurant unavailable"} ·{" "}
          {c.budget_ok ? "Budget OK" : "Over budget"}
        </span>
        {c.limits?.diet && c.limits.diet !== "nonveg" && (
          <span>Active diet · {c.limits.diet}</span>
        )}
        {!!c.limits?.exclude_allergens?.length && (
          <span>Excluding · {c.limits.exclude_allergens.join(", ")}</span>
        )}
        {c.limits?.max_eta_minutes && (
          <span>ETA limit · {c.limits.max_eta_minutes} min</span>
        )}
        {c.limits?.deadline && (
          <span>Estimated cutoff {timeLabel(c.limits.deadline)} IST</span>
        )}
        {c.items.map((d) => (
          <small key={d.id}>
            {d.id} · Declared {d.allergens?.join(", ") || "none listed"} · Extra
            flags{" "}
            {d.flagged_allergens
              .filter((k) => !d.allergens?.includes(k))
              .join(", ") || "none"}
          </small>
        ))}
        {!c.constraints_ok && (
          <span>Check delivery time, spice or group limits</span>
        )}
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
      {c.items.length > 0 && !c.group_meal && (
        <button className="chip mt-3" onClick={fit}>
          Make It Fit
        </button>
      )}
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
  const { run } = useApp();
  const [plan, set] = useState<Fields>();
  return (
    <>
      <h2>My orders</h2>
      <p className="sub">Accelerated simulation · No real deliveries</p>
      {!orders.length && (
        <div className="empty">
          Your first confirmed order will appear here.
        </div>
      )}
      {plan && (
        <Proposal
          key={plan.plan_id}
          plan={plan}
          dismiss={() => set(undefined)}
        />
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
          {o.status === "DELIVERED" && (
            <button
              className="chip"
              onClick={() =>
                run(async () =>
                  set(await api("orders/" + o.order_id + "/reorder", "POST")),
                )
              }
            >
              Review reorder
            </button>
          )}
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
