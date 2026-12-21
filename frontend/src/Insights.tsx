import { useState, useEffect } from "react";
import { api } from "./api";
import {
  useData,
  useApp,
  Select,
  Num,
  cuisines,
  priorities,
  Item,
  Fields,
  Card,
} from "./Discover";
import { Photo } from "./Photo";
import { Proposal } from "./Planner";

export function Compare() {
  const { taste, cart, signal, visit } = useApp();
  const ids: string[] = taste.signals?.compare || [];
  const data = useData(
    "discover",
    { mode: "compare" },
    ids.join() + cart.version,
  );
  const ds: Item[] = data?.dishes || [];
  const [why, explain] = useState("");
  const { pick } = useApp();
  const criteria: [string, (d: Item) => string | number, ("min" | "max")?][] = [
    ["Restaurant", (d) => d.restaurant_name],
    ["Cuisine", (d) => d.cuisine],
    ["Price (₹)", (d) => d.price, "min"],
    ["ETA (min)", (d) => d.eta_minutes, "min"],
    ["Rating", (d) => d.rating, "max"],
    ["Match (%)", (d) => d.match || 0, "max"],
    ["Spice", (d) => d.spice_level + "/5"],
    ["Distance (km)", (d) => d.distance_km],
    ["Prep (min)", (d) => d.prep_minutes],
    ["Diet", (d) => d.veg_type + (d.jain_friendly ? " · Jain" : "")],
    [
      "Allergens & flags",
      (d) => d.flagged_allergens.join(", ") || "None listed",
    ],
    ["Budget left (₹)", (d) => d.remaining ?? "—"],
  ];
  return (
    <>
      <div className="between">
        <h2>Compare food</h2>
        <button className="chip" onClick={() => visit(1)}>
          Add dishes
        </button>
      </div>
      <p className="note">
        Select up to four dishes. Green highlights the best value in each row.
      </p>
      {ids.length > 0 && (
        <div className="wrap my-4">
          {ids.map((id) => (
            <button
              className="chip"
              key={id}
              onClick={() => signal("compare", id)}
            >
              Remove {id}
            </button>
          ))}
          <button onClick={() => signal("clear_compare")}>Clear all</button>
        </div>
      )}
      {!!data?.examples?.length && (
        <p>
          Removed from view due to active limits ·{" "}
          {data.examples
            .map((d: Fields) => d.id + " " + d.reasons.join(", "))
            .join(" · ")}
        </p>
      )}
      {ds.length > 0 && (
        <div className="sheet tablewrap">
          <table>
            <thead>
              <tr>
                <th>Dish</th>
                {ds.map((d) => (
                  <th key={d.id}>
                    <Photo name={d.name} />
                    {d.name} · {d.id}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {criteria.map(([label, render, goal]) => (
                <tr key={label}>
                  <th>{label}</th>
                  {ds.map((d) => (
                    <td
                      className={
                        goal &&
                        render(d) ===
                          Math[goal](...ds.map((x) => Number(render(x))))
                          ? "winner"
                          : ""
                      }
                      key={d.id}
                    >
                      {render(d)}
                    </td>
                  ))}
                </tr>
              ))}
              <tr>
                <th>Actions</th>
                {ds.map((d) => (
                  <td key={d.id}>
                    <button className="add" onClick={() => pick(d, {}, 1)}>
                      Add
                    </button>
                    <button
                      className="block mt-2"
                      onClick={() => explain(d.id)}
                    >
                      Why this dish?
                    </button>
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}
      {ds.length > 1 && (
        <p>
          Price spread ₹
          {Math.max(...ds.map((d) => d.price)) -
            Math.min(...ds.map((d) => d.price))}{" "}
          · Arrival spread{" "}
          {Math.max(...ds.map((d) => d.eta_minutes)) -
            Math.min(...ds.map((d) => d.eta_minutes))}{" "}
          min · Top match {ds[0].name}
        </p>
      )}
      {ds
        .filter((d) => why === d.id)
        .map((d) => (
          <Card key={d.id} d={d} />
        ))}
    </>
  );
}
function Bars({ rows }: { rows: Fields }) {
  const pairs = Object.entries(rows).sort((a, b) => b[1] - a[1]);
  return (
    <>
      {pairs.map(([k, v]) => (
        <div key={k}>
          <div className="between">
            {k}
            <b>₹{v}</b>
          </div>
          <progress value={v} max={pairs[0][1]} />
        </div>
      ))}
    </>
  );
}
function Donut({ rows }: { rows: Fields }) {
  const pairs = Object.entries(rows).sort((a, b) => b[1] - a[1]);
  const [selected, set] = useState(0);
  const total = pairs.reduce((a, [, v]) => a + v, 0);
  if (!total) return <p>No spending this month.</p>;
  let start = 0;
  const colors = [
    "#e57419",
    "#24644d",
    "#f9bb3c",
    "#bb624e",
    "#8c78b2",
    "#277f96",
    "#538946",
    "#934522",
  ];
  const stops = pairs.map(([, v], i) => {
    const end = start + (100 * v) / total;
    const stop = colors[i % colors.length] + " " + start + "% " + end + "%";
    start = end;
    return stop;
  });
  const [name, amount] = pairs[selected] || pairs[0];
  return (
    <div>
      <div
        className="ring"
        style={{ background: "conic-gradient(" + stops.join(",") + ")" }}
      >
        <div>
          <b>{Math.round((100 * amount) / total)}%</b>
          <small>{name}</small>
        </div>
      </div>
      {pairs.map(([k, v], i) => (
        <button className="between w-full mb-2" key={k} onClick={() => set(i)}>
          <span
            style={{
              borderLeft: "10px solid " + colors[i % colors.length],
              paddingLeft: 8,
            }}
          >
            {k}
          </span>
          ₹{v}
        </button>
      ))}
    </div>
  );
}
function Trend({ data }: { data: Fields }) {
  const entries = Object.entries(data);
  const max = Math.max(1, ...Object.values(data));
  const [day, pick] = useState(entries.length - 1);
  const position = (i: number) => [
    5 + (290 * i) / Math.max(1, entries.length - 1),
    95 - (90 * entries[i][1]) / max,
  ];
  return (
    <div className="sheet">
      <h3>Daily spending</h3>
      <svg
        viewBox="0 0 300 100"
        role="img"
        aria-label="Daily spending this month"
      >
        <polyline
          fill="none"
          stroke="#f07326"
          strokeWidth="2"
          points={entries.map((_, i) => position(i).join(",")).join(" ")}
        />
        {entries.map(([k], i) => (
          <circle
            key={k}
            cx={position(i)[0]}
            cy={position(i)[1]}
            r={day === i ? 4 : 2}
            fill={day === i ? "#152a20" : "#f07326"}
            onMouseEnter={() => pick(i)}
          />
        ))}
      </svg>
      <label>
        {entries[day][0]} · ₹{entries[day][1]}
        <input
          type="range"
          min="0"
          max={entries.length - 1}
          value={day}
          onChange={(e) => pick(+e.target.value)}
        />
      </label>
      {entries.length >= 7 && (
        <div className="wrap mt-4">
          {entries.map(([date, value], i) => (
            <button
              key={date}
              title={date + " · ₹" + value}
              style={{
                background:
                  "rgba(247,128,32," + (0.1 + (0.75 * value) / max) + ")",
              }}
              className="chip"
              onClick={() => pick(i)}
            >
              {i + 1}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

export function Preferences({ wallet = false }: { wallet?: boolean }) {
  const { taste, run, user, visit, signal, orders } = useApp();
  const [form, set] = useState<Fields>(taste.settings || {}),
    [saved, save] = useState(false);
  const w = useData(
    wallet ? "wallet" : "",
    undefined,
    JSON.stringify(taste.settings),
  );
  const [plan, show] = useState<Fields>();
  function update(k: string, v: any) {
    set({ ...form, [k]: v });
    save(false);
  }
  const completed = orders.filter(
    (o) =>
      o.status === "DELIVERED" &&
      Date.parse(o.timeline[0].at) > (taste.signals?.since || 0) * 1000,
  );
  const items = completed.flatMap((o) => o.items);
  const units = items.reduce((a, d) => a + d.quantity, 0);
  const restaurants: Record<string, number> = {},
    bands: Record<string, number> = {};
  for (const i of items) {
    restaurants[i.restaurant_name] =
      (restaurants[i.restaurant_name] || 0) + i.quantity;
    const band =
      i.price < 150 ? "Below ₹150" : i.price < 300 ? "₹150–299" : "₹300 and up";
    bands[band] = (bands[band] || 0) + i.quantity;
  }
  const frequent = (x: Record<string, number>) =>
    Object.entries(x).sort((a, b) => b[1] - a[1])[0]?.[0];
  const top = Object.entries(taste.ordered || {}).sort(
    (a, b) => Number(b[1]) - Number(a[1]),
  )[0]?.[0];
  return (
    <>
      <h2>{wallet ? "Wallet insights" : "Taste profile"}</h2>
      {wallet && w && !w.error && (
        <>
          <p className="note">
            Simulated expenditure · Only delivered orders count. Periods use
            IST.
          </p>
          <div className="totals my-4">
            {[
              ["This month", w.monthly],
              ["This week", w.weekly],
              ["Today", w.daily],
              ["All time", w.total],
              ["Average", w.average],
              ["Largest", w.maximum],
            ].map(([k, v]) => (
              <div key={k}>
                {k}
                <b>₹{v}</b>
              </div>
            ))}
          </div>
          {w.remaining != null && (
            <div className="sheet">
              <div className="between">
                <h3>₹{w.remaining} left this month</h3>
                <button
                  className="chip"
                  disabled={!w.allowance}
                  onClick={() => visit(1, { budget: w.allowance })}
                >
                  Browse up to ₹{w.allowance}
                </button>
              </div>
              <progress value={w.monthly} max={taste.settings.monthly} />
              <small>
                {w.days} days including today · Suggested allowance ₹
                {w.allowance}/day
              </small>
            </div>
          )}
          {["monthly", "weekly", "daily"]
            .filter(
              (k) =>
                taste.settings[k] &&
                (100 * w[k]) / taste.settings[k] >= taste.settings.threshold,
            )
            .map((k) => (
              <p key={k} className="closeTo">
                You’ve used {Math.round((100 * w[k]) / taste.settings[k])}% of
                your {k} target.
              </p>
            ))}
          {w.count ? (
            <>
              <h3>
                {w.count} completed {w.count === 1 ? "order" : "orders"} · This
                month’s breakdown
              </h3>
              <Trend data={w.calendar} />
              <div className="participants">
                <section className="sheet">
                  <h3>Cuisine</h3>
                  <Donut rows={w.cuisines} />
                </section>
                <section className="sheet">
                  <h3>Restaurant</h3>
                  <Bars rows={w.restaurants} />
                </section>
              </div>
            </>
          ) : (
            <p className="sheet">
              No completed orders yet. Spending charts will appear after your
              first delivery.
            </p>
          )}
        </>
      )}
      <form
        className="sheet"
        onSubmit={(e) => {
          e.preventDefault();
          run(async () => {
            await api("taste", "PUT", form);
            save(true);
          });
        }}
      >
        <h3>{wallet ? "Spending targets" : "Your priorities"}</h3>
        <div className="fields">
          {wallet ? (
            <>
              {["monthly", "weekly", "daily", "threshold"].map((k) => (
                <Num
                  key={k}
                  label={k === "threshold" ? "Alert threshold (%)" : k + " (₹)"}
                  max={k === "threshold" ? 100 : 1000000}
                  required={k === "threshold"}
                  value={form[k]}
                  on={(v) => update(k, v)}
                />
              ))}
            </>
          ) : (
            <>
              <Select
                label="Ranking"
                options={priorities}
                value={form.priority}
                on={(v) => update("priority", v)}
              />
              <Select
                label="Cuisine"
                options={cuisines}
                value={form.cuisine}
                empty="Any"
                on={(v) => update("cuisine", v)}
              />
              <Num
                label="Spice target (0–5)"
                value={form.spice}
                min={0}
                max={5}
                on={(v) => update("spice", v)}
              />
            </>
          )}
        </div>
        <div className="wrap">
          <button className="dark">
            {saved ? "Saved" : "Save preferences"}
          </button>
          <button type="button" onClick={() => visit(3)}>
            Edit diet & per-order budget{" "}
            {user.budget ? " · ₹" + user.budget : ""}
          </button>
        </div>
      </form>
      {!wallet && (
        <>
          <div className="sheet">
            <h3>Food memory</h3>
            <p className="note">
              Delivered dishes, favourites and feedback affect ranking. Your
              safety profile stays separate.
            </p>
            {units ? (
              <>
                <p>Most ordered · {items.find((i) => i.id === top)?.name}</p>
                <p>Most frequent restaurant · {frequent(restaurants)}</p>
                <p>Typical price · {frequent(bands)}</p>
                <p>
                  Average order · ₹
                  {Math.round(
                    completed.reduce((a, o) => a + o.total, 0) /
                      completed.length,
                  )}
                </p>
                <p>
                  Average spice ·{" "}
                  {(
                    items.reduce((a, i) => a + i.quantity * i.spice_level, 0) /
                    units
                  ).toFixed(1)}
                  /5
                </p>
                <p>
                  Average ETA ·{" "}
                  {Math.round(
                    completed.reduce((a, o) => a + o.eta_minutes, 0) /
                      completed.length,
                  )}{" "}
                  min
                </p>
                {Object.entries(taste.cuisines).map(([c, n]) => (
                  <span key={c}>
                    {c} × {String(n)} ·{" "}
                  </span>
                ))}
              </>
            ) : (
              <p>No learned orders yet.</p>
            )}
            <div className="wrap mt-4">
              {Object.entries(taste.signals?.feedback || {}).map(([id, v]) => (
                <button
                  className="chip"
                  key={id}
                  onClick={() => visit(1, { query: id })}
                >
                  {id} · {String(v)}
                </button>
              ))}
            </div>
            <div className="wrap my-3">
              <button className="chip" onClick={() => signal("reset")}>
                Reset learned preferences
              </button>
              <button className="chip" onClick={() => signal("clear")}>
                Clear chat & discovery history
              </button>
            </div>
            <small>Order records and saved favourites are retained.</small>
          </div>
          {taste.plans?.length > 0 && (
            <div className="sheet">
              <h3>Recent plans</h3>
              <p className="note">
                Historical estimates. Applying a plan checks availability again.
              </p>
              {taste.plans.map((o: Fields) => (
                <button
                  key={o.id}
                  className="result"
                  onClick={() =>
                    run(async () => show(await api("plans/" + o.id)))
                  }
                >
                  {o.name} · {new Date(o.created * 1000).toLocaleString()}
                </button>
              ))}
            </div>
          )}
          {plan && <Proposal key={plan.plan_id} plan={plan} />}
        </>
      )}
    </>
  );
}

export function Activity() {
  const [technical, toggle] = useState(false),
    [rows, show] = useState<Fields[]>([]);
  const { fail } = useApp();
  useEffect(() => {
    let live = true;
    const check = () =>
      api("activity")
        .then((r) => {
          if (live) show(r);
        })
        .catch((e) => {
          if (live) fail(e.message);
        });
    check();
    const id = setInterval(check, 2000);
    return () => {
      live = false;
      clearInterval(id);
    };
  }, []);
  return (
    <>
      <h2>Genie activity</h2>
      <div className="between mb-5">
        <small>Recent MCP executions · Refreshes every 2s</small>
        <button className="chip" onClick={() => toggle(!technical)}>
          {technical ? "Simple view" : "Technical view"}
        </button>
      </div>
      {!rows.length && (
        <p className="sheet">
          Ask Genie to find a dish or connect an MCP client to see tool calls
          here.
        </p>
      )}
      {rows.map((r, i) => (
        <div className="event" key={r.time + "." + i}>
          <div className="between">
            <b>{technical ? r.tool : r.tool.replaceAll("_", " ")}</b>
            <small>{new Date(r.time * 1000).toLocaleTimeString()}</small>
          </div>
          <span className={r.error ? "late" : "early"}>
            {r.error || "Completed"}
          </span>{" "}
          · {r.count} dishes · {r.ms} ms
          {technical && (
            <pre>
              {JSON.stringify({ filters: r.inputs, result: r.checks }, null, 2)}
            </pre>
          )}
        </div>
      ))}
    </>
  );
}
