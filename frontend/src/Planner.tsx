import { useState } from "react";
import { Plus, Trash2, ArrowRight, ShieldCheck } from "lucide-react";
import {
  Fields,
  Select,
  Num,
  Allergies,
  useApp,
  cuisines,
  diets,
  useData,
  Item,
} from "./Discover";
import { Photo } from "./Photo";
import { api } from "./api";

function Split({ option: o }: { option: Fields }) {
  const [mode, set] = useState("By item"),
    [values, edit] = useState<number[]>(o.rows.map((r: Fields) => r.price));
  const n = o.rows.length;
  const shares: number[] = o.rows.map((r: Fields, i: number) =>
    mode === "Equal"
      ? Math.floor(o.total / n) + Number(i < o.total % n)
      : mode === "By item"
        ? r.price
        : values[i],
  );
  const rest = o.total - shares.reduce((a, b) => a + b, 0);
  return (
    <div className="split">
      <h3>Split the bill</h3>
      <div className="wrap my-3">
        {["By item", "Equal", "Custom"].map((x) => (
          <button
            key={x}
            className={"chip " + (x === mode ? "chosen" : "")}
            onClick={() => set(x)}
          >
            {x}
          </button>
        ))}
      </div>
      {o.rows.map((r: Fields, i: number) => (
        <div className="between mb-2" key={i}>
          <span>
            {r.member}{" "}
            {r.remaining != null && shares[i] > r.remaining + r.price && (
              <small className="late">Over personal limit</small>
            )}
          </span>
          {mode === "Custom" ? (
            <input
              type="number"
              aria-label={r.member + " share"}
              min={0}
              value={values[i]}
              onChange={(e) =>
                edit(
                  values.map((v, j) =>
                    i === j ? Math.max(0, Math.round(+e.target.value)) : v,
                  ),
                )
              }
            />
          ) : (
            <b>₹{shares[i]}</b>
          )}
        </div>
      ))}
      <small>
        {rest === 0
          ? "Fully allocated"
          : rest > 0
            ? "₹" + rest + " unallocated"
            : "₹" + -rest + " overallocated"}{" "}
        · Calculation only
      </small>
    </div>
  );
}

export function Proposal({
  plan,
  dismiss,
}: {
  plan: Fields;
  dismiss?: () => void;
}) {
  const { apply, busy, visit } = useApp();
  const [idx, choose] = useState(0),
    o = plan.options[idx];
  const squad = plan.kind === "squad",
    reorder = plan.kind === "reorder";
  return (
    <section className="sheet proposal">
      <div className="between">
        <h3>
          {squad ? plan.name : reorder ? "Reorder review" : "Make It Fit"}
        </h3>
        <small>
          {squad ? "Individual top picks" : "Original"} · ₹{plan.total}
          {plan.eta ? " · " + plan.eta + " min" : ""}
        </small>
      </div>
      {plan.original?.map((r: Fields) => (
        <div className="between my-2" key={r.id}>
          <small>
            {r.quantity} × {r.name} · ₹{r.price} each{" "}
            {reorder ? "→ ₹" + (r.current ?? "unavailable") : ""}{" "}
            {r.blocked?.join(", ")}
          </small>
          {!!r.blocked?.length && (
            <button className="chip" onClick={() => visit(16, { ids: [r.id] })}>
              Alternatives
            </button>
          )}
        </div>
      ))}
      {!o ? (
        <p>
          {plan.group
            ? "Rebuild group meals in Squad to check each person’s restrictions."
            : "Review blocked items and your current budget. The cart hasn’t changed."}
        </p>
      ) : (
        <>
          <div className="wrap my-4">
            {plan.options.map((v: Fields, k: number) => (
              <button
                key={k}
                className={"chip " + (idx === k ? "chosen" : "")}
                onClick={() => choose(k)}
              >
                {v.label}
              </button>
            ))}
          </div>
          <div className="totals">
            <div>
              New total<b>₹{o.total}</b>
            </div>
            <div>
              {o.savings >= 0 ? "Saved" : "Extra"}
              <b>₹{Math.abs(o.savings)}</b>
            </div>
            {plan.budget && (
              <div>
                Remaining<b>₹{plan.budget - o.total}</b>
              </div>
            )}
            <div>
              Estimated<b>{o.eta} min</b>
            </div>
            <div>
              Match<b>{o.match}%</b>
            </div>
          </div>
          {o.rows.map((r: Fields, i: number) => (
            <div key={i} className="mealrow">
              <Photo name={r.name} />
              <div>
                {r.member && (
                  <b className="match">
                    {r.member} ·{" "}
                    {plan.members[i].diet === "nonveg"
                      ? "All diets"
                      : plan.members[i].diet}{" "}
                    · {r.match}%
                  </b>
                )}
                {r.changed && <small>{r.source} →</small>}
                <h3>
                  {r.quantity} × {r.name}
                </h3>
                <small>
                  {r.restaurant_name} · {r.eta_minutes} min · Spice{" "}
                  {r.spice_level}/5 · ★ {r.rating}
                </small>
                <small>
                  {r.change} {r.veg_type}
                  {r.jain_friendly ? " · Jain" : ""} · Allergen flags ·{" "}
                  {r.flagged_allergens.join(", ") || "None listed"}
                </small>
                {r.member && <small>{r.reasons.join(" · ")}</small>}
              </div>
              <div>
                <b>₹{r.price * r.quantity}</b>
                {r.member && r.remaining != null && (
                  <small>₹{r.remaining} left</small>
                )}
              </div>
            </div>
          ))}
          <p className="note">
            <ShieldCheck size={16} /> Diet and allergen filters applied ·
            Cross-contact unknown
          </p>
          <p className="note">
            {o.restaurants.join(" · ")}
            {plan.examined
              ? " · " + plan.feasible + " complete combinations checked"
              : ""}
          </p>
          {squad && <Split key={idx} option={o} />}
          <div className="wrap mt-4">
            <button
              disabled={busy}
              className="primary"
              onClick={() => apply(plan.plan_id, idx)}
            >
              Apply changes to cart <ArrowRight size={15} />
            </button>
            {dismiss && (
              <button className="chip" onClick={dismiss}>
                Keep original selection
              </button>
            )}
          </div>
          <small>
            Replaces your whole cart. Review and confirm separately. Plans
            expire after 15 minutes.
          </small>
        </>
      )}
    </section>
  );
}

export function FitPage() {
  const { cart, seed, visit, run } = useApp();
  const [items, set] = useState<Record<string, number>>(() => {
    const v = Object.fromEntries(cart.items.map((d) => [d.id, d.quantity]));
    if (seed.add) v[seed.add] = (v[seed.add] || 0) + seed.quantity;
    return v;
  });
  const { add, quantity, ...limits } = seed;
  const [budget, cap] = useState<number | null>(
      limits.budget || cart.budget || 550,
    ),
    [same, restrict] = useState(false);
  const [plan, show] = useState<Fields>(),
    [q, search] = useState("");
  const records = useData(
    "discover",
    Object.keys(items).length && Object.keys(items).length <= 4
      ? { ids: Object.keys(items) }
      : { mode: "home" },
  );
  const options = useData(q ? "discover" : "", { query: q });
  const [known, remember] = useState<Fields>({});
  const names = Object.fromEntries(
    (records?.dishes || []).map((d: Item) => [d.id, d]),
  );
  const rows = {
    ...names,
    ...Object.fromEntries(cart.items.map((d) => [d.id, d])),
    ...known,
  };
  function update(id: string, n: number) {
    const v = { ...items };
    if (n > 0) v[id] = n;
    else delete v[id];
    set(v);
    show(undefined);
  }
  return (
    <>
      <h2>Make It Fit</h2>
      <p className="sub mb-5">
        Build a proposal without changing your cart. Keep quantities and find
        similar, lower-priced dishes.
      </p>
      <div className="sheet">
        <div className="between mb-4">
          <h3>Proposed meal</h3>
          <button
            className="chip"
            onClick={() => {
              set({ D2110: 1, D2118: 1 });
              cap(550);
              restrict(true);
              show(undefined);
            }}
          >
            Try the dosa example
          </button>
        </div>
        {Object.entries(items).map(([id, n]) => (
          <div className="mealrow" key={id}>
            {rows[id] ? <Photo name={rows[id].name} /> : <div>{id}</div>}
            <div>
              {rows[id]?.name || "Check availability"}
              <small>
                {id}{" "}
                {rows[id]
                  ? " · " + rows[id].restaurant_name + " · ₹" + rows[id].price
                  : ""}
              </small>
            </div>
            <div className="wrap">
              <input
                type="number"
                aria-label={"Units " + id}
                min="1"
                max="100"
                value={n}
                onChange={(e) => update(id, +e.target.value)}
              />
              <button aria-label={"Remove " + id} onClick={() => update(id, 0)}>
                <Trash2 size={16} />
              </button>
            </div>
          </div>
        ))}
        <label>
          Add another dish
          <input
            type="search"
            value={q}
            onChange={(e) => search(e.target.value)}
            placeholder="Find a dish by name or ID"
          />
        </label>
        {q &&
          options?.dishes?.slice(0, 6).map((d: Item) => (
            <button
              className="result"
              key={d.id}
              onClick={() => {
                remember({ ...known, [d.id]: d });
                update(d.id, (items[d.id] || 0) + 1);
                search("");
              }}
            >
              <Plus size={14} />
              {d.name} · ₹{d.price} · {d.restaurant_name}
            </button>
          ))}
        <div className="fields">
          <Num
            label="Target budget (₹)"
            value={budget ?? undefined}
            on={(v) => {
              cap(v);
              show(undefined);
            }}
          />
          <label className="toggle">
            <input
              type="checkbox"
              checked={same}
              onChange={(e) => {
                restrict(e.target.checked);
                show(undefined);
              }}
            />
            Keep restaurants
          </label>
        </div>
        <div className="wrap">
          <button
            className="dark"
            disabled={!budget || !Object.keys(items).length}
            onClick={() =>
              run(async () =>
                show(
                  await api("plans/fit", "POST", {
                    ...limits,
                    items,
                    budget,
                    same_restaurant: same,
                  }),
                ),
              )
            }
          >
            Find combinations
          </button>
          <button className="chip" onClick={() => visit(1)}>
            Explore menus
          </button>
        </div>
      </div>
      {plan && (
        <Proposal
          key={plan.plan_id}
          plan={plan}
          dismiss={() => show(undefined)}
        />
      )}
    </>
  );
}
const member = (index: number) => ({
  name: "Member " + (index + 1),
  diet: "nonveg",
});
export function Squad() {
  const { user, cart, run, busy, visit } = useApp();
  const [form, set] = useState<Fields>({
    name: "Dinner together",
    budget: cart.budget || 600,
    restaurants: 2,
    members: [member(0), member(1)],
  });
  const [plan, show] = useState<Fields>();
  function update(k: string, v: any) {
    set({ ...form, [k]: v });
    show(undefined);
  }
  function change(i: number, k: string, v: any) {
    update(
      "members",
      form.members.map((m: Fields, j: number) =>
        i === j ? { ...m, [k]: v } : m,
      ),
    );
  }
  return (
    <>
      <h2>Genie Squad</h2>
      <p className="sub mb-4">
        One dish per member. The organizer’s {user.diet} profile and exclusions
        apply to everyone. No portion sizes assumed.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          run(async () => show(await api("plans/squad", "POST", form)));
        }}
      >
        <section className="sheet">
          <div className="between">
            <h3>Group preferences</h3>
            <button type="button" onClick={() => visit(3)}>
              {user.city} · Edit location
            </button>
          </div>
          <div className="fields">
            <label>
              Group name
              <input
                maxLength={80}
                value={form.name}
                onChange={(e) => update("name", e.target.value)}
              />
            </label>
            <Num
              label="Total budget (₹)"
              value={form.budget}
              on={(v) => update("budget", v)}
              required
            />
            <Num
              label="Max restaurants"
              max={12}
              value={form.restaurants}
              on={(v) => update("restaurants", v)}
              required
            />
            <Num
              label="Max ETA (min)"
              max={1440}
              value={form.max_eta_minutes}
              on={(v) => update("max_eta_minutes", v)}
            />
            <Select
              label="Preferred cuisine"
              options={cuisines}
              empty="Any"
              value={form.cuisine}
              on={(v) => update("cuisine", v)}
            />
          </div>
        </section>
        <div className="participants">
          {form.members.map((m: Fields, i: number) => (
            <div key={i} className="sheet">
              <div className="between">
                <h3>Member {i + 1}</h3>
                {form.members.length > 2 && (
                  <button
                    type="button"
                    aria-label={"Remove member " + (i + 1)}
                    onClick={() =>
                      update(
                        "members",
                        form.members.filter((_: any, j: number) => j !== i),
                      )
                    }
                  >
                    <Trash2 size={18} />
                  </button>
                )}
              </div>
              <div className="fields">
                <label>
                  Display name
                  <input
                    maxLength={40}
                    value={m.name}
                    required
                    onChange={(e) => change(i, "name", e.target.value)}
                  />
                </label>
                <Num
                  label="Limit (₹)"
                  value={m.budget}
                  on={(v) => change(i, "budget", v)}
                />
                <Select
                  label="Diet"
                  options={diets}
                  value={m.diet}
                  on={(v) => change(i, "diet", v)}
                />
                <Num
                  label="Spice target (0–5)"
                  min={0}
                  max={5}
                  value={m.spice}
                  on={(v) => change(i, "spice", v)}
                />
              </div>
              <Allergies
                value={m.exclude_allergens}
                on={(v) => change(i, "exclude_allergens", v)}
              />
              <details>
                <summary>Tastes and dislikes</summary>
                <div className="grid gap-3 mt-3">
                  <Select
                    label="Cuisine"
                    options={cuisines}
                    empty="Any"
                    value={m.cuisine}
                    on={(v) => change(i, "cuisine", v)}
                  />
                  <label>
                    Preferred dish
                    <input
                      value={m.preferred || ""}
                      onChange={(e) => change(i, "preferred", e.target.value)}
                    />
                  </label>
                  <label>
                    Avoid names (comma separated)
                    <input
                      value={m.dislike || ""}
                      onChange={(e) => change(i, "dislike", e.target.value)}
                    />
                  </label>
                </div>
              </details>
            </div>
          ))}
        </div>
        <div className="wrap mb-5">
          <button
            type="button"
            className="chip"
            disabled={form.members.length >= 12}
            onClick={() =>
              update("members", [...form.members, member(form.members.length)])
            }
          >
            <Plus size={16} />
            Add member
          </button>
          <button disabled={busy} className="primary">
            Plan for {form.members.length}
          </button>
        </div>
      </form>
      {plan && (
        <Proposal
          key={plan.plan_id}
          plan={plan}
          dismiss={() => show(undefined)}
        />
      )}
    </>
  );
}
