import {
  createContext,
  useContext,
  useEffect,
  useState,
  ReactNode,
} from "react";
import {
  ArrowRight,
  Heart,
  Plus,
  Scale,
  SlidersHorizontal,
  Sparkles,
  Clock3,
  Users,
  IndianRupee,
  Dices,
  Search,
  ChevronRight,
  Flame,
  Star,
  Check,
  ShieldCheck,
  LayoutGrid,
  Rows3,
} from "lucide-react";
import { api, Profile, Cart, Order, Dish } from "./api";
import { Photo } from "./Photo";
import bowl from "./bowl.png";

export type Fields = Record<string, any>;
export type Item = Dish & {
  restaurant_id: string;
  label?: string;
  ordered?: number;
  match?: number;
  reasons?: string[];
  parts?: Record<string, { points: number; weight: number }>;
  priority?: string;
  remaining?: number;
  difference?: number;
  minutes_difference?: number;
  similarity?: number;
  prep_minutes: number;
  distance_km: number;
};
type Context = {
  user: Profile;
  cart: Cart;
  orders: Order[];
  taste: Fields;
  busy: boolean;
  visit: (id: number, params?: Fields) => void;
  signal: (action: string, id?: string) => void;
  pick: (d: Item, p: Fields, n: number) => void;
  run: (fn: () => Promise<unknown>) => void;
  fail: (e: string) => void;
  apply: (id: string, i: number) => void;
  seed: Fields;
  send: (m: string) => void;
};
export const State = createContext<Context>(null!);
export const useApp = () => useContext(State);
export const priorities = [
  "balanced",
  "affordability",
  "speed",
  "ratings",
  "familiar",
  "variety",
];
export const diets = ["veg", "jain", "eggetarian", "nonveg"];
export const moods = [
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
];
export const cuisines = [
  "South Indian",
  "North Indian",
  "Chinese",
  "Desserts",
  "Street Food",
  "Healthy",
  "Seafood",
  "Biryani",
];
export const amount = (v: string) => (v === "" ? null : Number(v));
export function Select({
  label,
  value,
  options,
  on,
  empty,
}: {
  label: string;
  value?: string;
  options: string[];
  on: (s: string) => void;
  empty?: string;
}) {
  return (
    <label>
      {label}
      <select value={value ?? ""} onChange={(e) => on(e.target.value)}>
        {empty && <option value="">{empty}</option>}
        {options.map((x) => (
          <option key={x} value={x}>
            {x === "nonveg"
              ? "All diets"
              : x === "veg"
                ? "Vegetarian"
                : x[0].toUpperCase() + x.slice(1)}
          </option>
        ))}
      </select>
    </label>
  );
}
export function Num({
  label,
  value,
  on,
  max = 1000000,
  min = 1,
  required = false,
}: {
  label: string;
  value?: number;
  on: (v: number | null) => void;
  max?: number;
  min?: number;
  required?: boolean;
}) {
  return (
    <label>
      {label}
      <input
        value={value ?? ""}
        type="number"
        min={min}
        max={max}
        placeholder={required ? "Required" : "Optional"}
        required={required}
        onChange={(e) => on(amount(e.target.value))}
      />
    </label>
  );
}
export function Allergies({
  value = [],
  on,
}: {
  value?: string[];
  on: (x: string[]) => void;
}) {
  return (
    <fieldset>
      <legend>Exclude allergens</legend>
      <div className="wrap mt-2">
        {[
          "dairy",
          "gluten",
          "soy",
          "peanut",
          "tree_nut",
          "egg",
          "shellfish",
        ].map((x) => (
          <button
            type="button"
            className={"chip " + (value.includes(x) ? "chosen" : "")}
            aria-pressed={value.includes(x)}
            key={x}
            onClick={() =>
              on(
                value.includes(x)
                  ? value.filter((v) => v !== x)
                  : [...value, x],
              )
            }
          >
            {value.includes(x) && <Check size={13} />}
            {x.replace("_", " ")}
          </button>
        ))}
      </div>
    </fieldset>
  );
}
export function useData(path: string, body?: Fields, trigger = "") {
  const { fail } = useApp(),
    [data, set] = useState<Fields>();
  const key = JSON.stringify(body);
  useEffect(() => {
    let live = true;
    set(undefined);
    if (path)
      api(path, body ? "POST" : "GET", body)
        .then((x) => {
          if (live) set(x);
        })
        .catch((e) => {
          if (live) {
            fail(e.message);
            set({ error: true });
          }
        });
    return () => {
      live = false;
    };
  }, [path, key, trigger]);
  return data;
}
export function timeLabel(t: number) {
  return new Date(t * 1000).toLocaleTimeString("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "numeric",
    minute: "2-digit",
  });
}
export function useClock(enabled: boolean) {
  const [now, set] = useState(Date.now() / 1000);
  useEffect(() => {
    if (enabled) {
      const t = setInterval(() => set(Date.now() / 1000), 1000);
      return () => clearInterval(t);
    }
  }, [enabled]);
  return now;
}
export function Card({
  d,
  p = {},
  now = Date.now() / 1000,
}: {
  d: Item;
  p?: Fields;
  now?: number;
}) {
  const { visit, pick, signal, taste, cart, user, busy } = useApp();
  const [n, num] = useState<number>(p.people || 1);
  const s = taste.signals || {},
    liked = s.favourites?.includes(d.id),
    compared = s.compare?.includes(d.id);
  const left = p.arrival
    ? Math.floor((p.arrival - now) / 60) - d.eta_minutes - (p.buffer || 0)
    : null;
  const flags = d.flagged_allergens.filter((x) => !d.allergens.includes(x));
  const budget =
    p.budget && cart.budget
      ? Math.min(p.budget, cart.budget)
      : p.budget || cart.budget;
  return (
    <article className="food dish">
      <div className="shot">
        <Photo name={d.name} />
        {d.label && <b className="tag">{d.label}</b>}
        <button
          title="Favourite dish"
          aria-label={"Favourite " + d.name}
          aria-pressed={!!liked}
          className="fav"
          onClick={() => signal("favourites", d.id)}
        >
          <Heart size={18} fill={liked ? "currentColor" : "none"} />
        </button>
      </div>
      <div className="details">
        <div className="between">
          <small className="diet">
            <span className={d.veg_type} />{" "}
            {d.veg_type === "veg" ? "Veg" : d.veg_type}
            {d.jain_friendly ? " · Jain" : ""}
          </small>
          {d.match != null && <b className="match">{d.match}% match</b>}
        </div>
        <h3>{d.name}</h3>
        <button
          className="venue"
          onClick={() =>
            visit(1, { ...p, query: "", restaurant: d.restaurant_id })
          }
        >
          {d.restaurant_name}
          <ChevronRight size={13} />
        </button>
        <div className="meta">
          <span>
            <Star size={14} fill="currentColor" />
            {d.rating}
          </span>
          <span>
            <Clock3 size={14} />
            {d.eta_minutes} min
          </span>
          <span>
            <Flame size={14} />
            {d.spice_level}/5
          </span>
        </div>
        {left !== null && (
          <p className={left < 0 ? "late" : left < 5 ? "closeTo" : "early"}>
            {timeLabel(now + 60 * d.eta_minutes)} IST ·{" "}
            {left < 0 ? "Misses cutoff" : left + " min spare"}
          </p>
        )}
        {budget && (
          <small>
            {budget >= n * d.price
              ? "₹" + (budget - n * d.price) + " left for this selection"
              : "₹" + (n * d.price - budget) + " over budget"}
          </small>
        )}
        {d.difference != null && (
          <p className="note">
            {d.similarity}% name overlap · {d.difference > 0 ? "+" : ""}₹
            {d.difference} · {Number(d.minutes_difference) > 0 ? "+" : ""}
            {d.minutes_difference} min
          </p>
        )}
        <div className="between purchase">
          <strong>₹{d.price}</strong>
          <div className="wrap">
            <select
              aria-label={"Quantity for " + d.name}
              value={n}
              onChange={(e) => num(+e.target.value)}
            >
              {Array.from({ length: 12 }, (_, k) => (
                <option key={k}>{k + 1}</option>
              ))}
            </select>
            <button
              className="add"
              disabled={busy || (left !== null && left < 0)}
              onClick={() => pick(d, p, n)}
            >
              <Plus size={16} />
              Add
            </button>
          </div>
        </div>
        <small>
          Allergens · {d.allergens.join(", ") || "None listed"}
          {flags.length ? " · Flagged " + flags.join(", ") : ""}
        </small>
        <details
          onToggle={(e) => {
            if (e.currentTarget.open) signal("view", d.id);
          }}
        >
          <summary>Why this dish?</summary>
          <p className="note">
            {d.id} · {d.cuisine} · {d.distance_km} km · {d.prep_minutes} min
            prep
          </p>
          <p>
            Screened for {user.diet} and active exclusions. Cross-contact is
            unknown.
          </p>
          {budget && <p>Selection limit · ₹{budget}</p>}
          {d.reasons?.map((r) => (
            <p key={r}>{r}</p>
          ))}
          {d.parts && (
            <>
              <b>
                {d.priority} · {d.match}/100
              </b>
              {Object.entries(d.parts).map(([k, v]) => (
                <div key={k}>
                  <div className="between">
                    {k}
                    <span>
                      {v.points} / {v.weight}
                    </span>
                  </div>
                  <progress value={v.points} max={v.weight} />
                </div>
              ))}
            </>
          )}
          <div className="wrap">
            {["like", "dislike", "less"].map((x) => (
              <button
                key={x}
                onClick={() => signal(x, d.id)}
                className={"chip " + (s.feedback?.[d.id] === x ? "chosen" : "")}
              >
                {x === "less" ? "Show less" : x}
              </button>
            ))}
          </div>
        </details>
        <div className="between links">
          <button
            onClick={() => signal("compare", d.id)}
            aria-pressed={!!compared}
          >
            <Scale size={15} />
            {compared ? "Selected" : "Compare"}
          </button>
          <button
            onClick={() =>
              visit(16, { ...p, query: "", restaurant: "", ids: [d.id] })
            }
          >
            Find similar
          </button>
          <button
            title="Add to proposed meal"
            onClick={() => visit(9, { ...p, add: d.id, quantity: n })}
          >
            Plan +
          </button>
        </div>
      </div>
    </article>
  );
}
export function Cards({
  dishes,
  p,
  now,
}: {
  dishes: Item[];
  p?: Fields;
  now?: number;
}) {
  return (
    <div className="cards">
      {dishes.map((d) => (
        <Card key={d.id} d={d} p={p} now={now} />
      ))}
    </div>
  );
}

export function Home({ children }: { children: ReactNode }) {
  const { user, visit, cart, orders, taste } = useApp();
  const data = useData("discover", { mode: "home" }, String(cart.version));
  const [index, shift] = useState(0);
  const quick = [
    ["Decide for me", Sparkles, 7, {}],
    ["Under ₹300", IndianRupee, 1, { budget: 300 }],
    ["Plan a group meal", Users, 8, {}],
    ["Eat before", Clock3, 15, {}],
    ["Surprise me", Dices, 7, { surprise: true, priority: "variety" }],
  ] as const;
  return (
    <>
      <section className="hero">
        <img src={bowl} alt="Genie, the rice bowl mascot" />
        <div className="greeting">
          <Sparkles size={16} />{" "}
          {user.name === "Evaluation"
            ? "Welcome to Twiggy Genie"
            : "Hi, " + user.name.split(" ")[0]}
        </div>
        <h2>
          What are you <em>craving?</em>
        </h2>
        {children}
      </section>
      <div className="quick">
        {quick.map(([label, Icon, id, seed]) => (
          <button key={label} onClick={() => visit(id, seed)}>
            <Icon size={17} />
            {label}
          </button>
        ))}
      </div>
      {!data ? (
        <p>Checking nearby menus…</p>
      ) : data.dishes?.length ? (
        <>
          <div className="sectionhead">
            <div>
              <h2>Picked for you</h2>
              <small>
                {user.city} · {user.diet} ·{" "}
                {user.allergens.length
                  ? "Excludes " + user.allergens.join(", ")
                  : "No allergens selected"}
                {cart.budget ? " · ₹" + cart.budget + " limit" : ""}
              </small>
            </div>
            <button
              onClick={() => shift(index ? 0 : 3)}
              disabled={data.dishes.length <= 3}
            >
              More picks <ArrowRight size={17} />
            </button>
          </div>
          <Cards dishes={data.dishes.slice(index, index + 3)} />
          <div className="sectionhead">
            <h2>Explore by cuisine</h2>
            <button onClick={() => visit(1)}>
              See menus <ArrowRight size={17} />
            </button>
          </div>
          <div className="wrap">
            {data.categories.map((c: string) => (
              <button
                key={c}
                className="chip"
                onClick={() => visit(1, { query: c })}
              >
                {c}
              </button>
            ))}
          </div>
          <div className="sectionhead">
            <h2>Easy on the wallet</h2>
          </div>
          <Cards dishes={data.value} />
          <div className="sectionhead">
            <h2>Quickest to arrive</h2>
          </div>
          <Cards dishes={data.fast} />
        </>
      ) : (
        <p>No eligible dishes. Check your active limits or delivery profile.</p>
      )}
      <div className="wrap my-6">
        {!!orders.length && (
          <button className="dark" onClick={() => visit(2)}>
            Review your last order
          </button>
        )}
        {!!taste.signals?.favourites?.length && (
          <button className="chip" onClick={() => visit(11)}>
            Your favourites
          </button>
        )}
      </div>
    </>
  );
}

export function BrowsePage({ page }: { page: number }) {
  const { seed, cart, visit, user, taste, signal } = useApp();
  const mode =
    page === 7
      ? "decide"
      : page === 11
        ? "favourites"
        : page === 16
          ? "similar"
          : "explore";
  const [list, toggle] = useState(false);
  const { surprise, ...initial } = seed;
  const [form, set] = useState<Fields>(initial),
    [value, search] = useState<Fields | undefined>(
      page === 15 || (page === 7 && !surprise) ? undefined : initial,
    );
  const [arrival, arrive] = useState(""),
    [mins, minutes] = useState<number | null>(35),
    [buffer, pad] = useState<number | null>(5);
  const update = (k: string, v: any) => set({ ...form, [k]: v });
  const data = useData(
    value ? "discover" : "",
    value && { ...value, mode },
    String(cart.version) +
      (page === 11 ? JSON.stringify(taste.signals?.favourites) : ""),
  );
  const now = useClock(page === 15 || !!value?.arrival);
  const { sort, offset, ids, ...prefs } = value || {};
  const delta = Math.ceil((prefs.arrival || now) - now);
  const menu = data?.menus?.find((r: Fields) => r.id === prefs.restaurant);
  const compare = taste.signals?.compare || [];
  const [choice, random] = useState(Math.random);
  const pool = data?.dishes?.filter((d: Item) => !d.ordered) || [];
  const dishes: Item[] = surprise
    ? pool.length
      ? [pool[Math.floor(choice * pool.length)]]
      : []
    : data?.dishes || [];
  function submit() {
    let v = { ...form, offset: 0 };
    if (page === 15) {
      const current = new Date((now + 19800) * 1000).toISOString().slice(0, 10);
      const deadline = arrival
        ? Date.parse(current + "T" + arrival + ":00+05:30") / 1000
        : now + 60 * (mins || 0);
      Object.assign(v, { arrival: deadline, buffer: buffer || 0 });
    }
    search(v);
    random(Math.random());
  }
  return (
    <>
      <div className="between">
        <h2>
          {page === 7
            ? surprise
              ? "Surprise me"
              : "Genie Decide"
            : page === 15
              ? "Eat Before"
              : page === 11
                ? "Favourites"
                : page === 16
                  ? "Genie Alternatives"
                  : "Explore restaurants"}
        </h2>
        {!!compare.length && (
          <button className="chip chosen" onClick={() => visit(10)}>
            Compare ({compare.length})
          </button>
        )}
      </div>
      {page === 1 && (
        <div className="wrap mb-4">
          {cuisines.map((k) => (
            <button
              className={"chip " + (value?.query === k ? "chosen" : "")}
              key={k}
              onClick={() => {
                const v = { ...form, restaurant: "", query: k, offset: 0 };
                set(v);
                search(v);
              }}
            >
              {k}
            </button>
          ))}
        </div>
      )}
      {page === 16 && data?.original && (
        <div className="sheet">
          Alternatives to <b>{data.original.name}</b> · ₹{data.original.price} ·{" "}
          {data.original.eta_minutes} min
          <p>
            {data.blocked.join(" · ") || "Available with your current limits"}
          </p>
        </div>
      )}
      {page === 11 && !!taste.signals?.restaurants?.length && (
        <div className="wrap mb-5">
          {taste.signals.restaurants.map((id: string) => (
            <button
              key={id}
              className="chip"
              onClick={() => visit(1, { restaurant: id })}
            >
              Open {id}
            </button>
          ))}
        </div>
      )}
      {menu && (
        <div className="banner">
          <Photo name={menu.cover} />
          <div>
            <h3>{menu.name}</h3>
            <small>
              {menu.cuisine} · ★ {menu.rating} · {menu.distance} km
            </small>
          </div>
          <button
            className="chip"
            onClick={() => signal("restaurants", menu.id)}
          >
            {taste.signals?.restaurants?.includes(menu.id) ? "Saved" : "Save"}
          </button>
          <button onClick={() => visit(1)}>Exit menu</button>
        </div>
      )}
      {![11, 16].includes(page) && (
        <form
          className="sheet filter"
          onSubmit={(e) => {
            e.preventDefault();
            submit();
          }}
        >
          {page === 15 && (
            <>
              <p>
                Delivery to {user.city} · {timeLabel(now)} IST · Estimates only,
                without live traffic.
              </p>
              <div className="fields">
                <label>
                  Arrive by today (IST)
                  <input
                    type="time"
                    value={arrival}
                    onChange={(e) => arrive(e.target.value)}
                  />
                </label>
                {!arrival && (
                  <Num
                    label="Or available minutes"
                    value={mins ?? undefined}
                    on={minutes}
                    max={1440}
                    required
                  />
                )}
                <Num
                  label="Safety buffer (min)"
                  value={buffer ?? undefined}
                  on={pad}
                  max={120}
                  min={0}
                />
              </div>
            </>
          )}
          <div className="searchbar">
            <Search size={18} />
            <input
              aria-label="Search"
              maxLength={80}
              placeholder="Dish, cuisine, restaurant or dish ID"
              value={form.query || ""}
              onChange={(e) => update("query", e.target.value)}
            />
            {page === 1 && <button className="dark">Search</button>}
          </div>
          <details open={page !== 1}>
            <summary>
              <SlidersHorizontal size={15} /> Filters & preferences
            </summary>
            <div className="fields">
              <Num
                label="Budget (₹)"
                value={form.budget}
                on={(v) => update("budget", v)}
              />
              <Select
                label="Additional diet"
                empty={"Profile · " + user.diet}
                options={diets}
                value={form.diet}
                on={(v) => update("diet", v || null)}
              />
              <Select
                label="Preferred cuisine"
                value={form.cuisine}
                options={cuisines}
                empty="Any"
                on={(v) => update("cuisine", v)}
              />
              <Num
                label="Min spice (0–5)"
                value={form.min_spice_level}
                min={0}
                max={5}
                on={(v) => update("min_spice_level", v ?? 0)}
              />
              <Num
                label="Max spice (0–5)"
                value={form.max_spice_level}
                min={0}
                max={5}
                on={(v) => update("max_spice_level", v ?? 5)}
              />
              {page !== 15 && (
                <Num
                  label="Max ETA (min)"
                  on={(v) => update("max_eta_minutes", v)}
                  value={form.max_eta_minutes}
                  max={1440}
                />
              )}
              <Select
                label="Craving mode"
                value={form.mood}
                options={moods}
                empty="Anything"
                on={(v) => update("mood", v)}
              />
              <Select
                label="Prioritize"
                options={priorities}
                value={form.priority}
                empty="My taste profile"
                on={(v) => update("priority", v || null)}
              />
              {page === 7 ? (
                <Num
                  label="Units per choice"
                  max={12}
                  value={form.people || 1}
                  on={(v) => update("people", v || 1)}
                />
              ) : (
                <Select
                  label="Sort by"
                  value={form.sort}
                  options={["match", "price", "rating", "speed"]}
                  on={(v) => update("sort", v)}
                />
              )}
            </div>
            <Allergies
              value={form.exclude_allergens}
              on={(v) => update("exclude_allergens", v)}
            />
          </details>
          <div className="between mt-4">
            <small>Profile and cart limits apply.</small>
            <button className="primary">
              {page === 15
                ? "Check arrival"
                : page === 7
                  ? "Decide for me"
                  : "Apply filters"}
            </button>
          </div>
        </form>
      )}
      {page === 1 && !form.query && !!taste.signals?.recent?.length && (
        <div className="wrap">
          Recent{" "}
          {taste.signals.recent.map((x: string) => (
            <button
              key={x}
              className="chip"
              onClick={() => {
                const v = { ...form, query: x };
                set(v);
                search(v);
              }}
            >
              {x}
            </button>
          ))}
        </div>
      )}
      {prefs.arrival && (
        <div className={"sheet " + (delta <= 0 ? "late" : "early")}>
          {delta <= 0
            ? "Deadline passed"
            : Math.floor(delta / 60) + "m " + (delta % 60) + "s left"}{" "}
          · Target {timeLabel(prefs.arrival)} IST · {prefs.buffer} min buffer.
          Checkout rechecks the estimate.
        </div>
      )}
      {value && !data && <p className="note">Checking menus…</p>}
      {data && !data.error && (
        <>
          {page === 1 && !prefs.restaurant && data.menus?.length > 0 && (
            <div className="strip">
              {data.menus.map((m: Fields) => (
                <button
                  key={m.id}
                  onClick={() =>
                    visit(1, { ...prefs, restaurant: m.id, query: "" })
                  }
                >
                  <Photo name={m.cover} />
                  <div>
                    {m.name}
                    <small>
                      ★ {m.rating} · {m.distance} km
                    </small>
                  </div>
                </button>
              ))}
            </div>
          )}
          <div className="between my-5">
            <small>
              <ShieldCheck size={15} /> {data.count} matches ·{" "}
              {data.budget ? "₹" + data.budget + " cap" : "Open now"} ·
              Cross-contact unknown
            </small>
            <button aria-label="Change layout" onClick={() => toggle(!list)}>
              {list ? <LayoutGrid size={19} /> : <Rows3 size={19} />}
            </button>
          </div>
          {dishes.length === 0 && (
            <div className="sheet">
              <h3>
                {page === 11
                  ? "No eligible favourites"
                  : surprise
                    ? "No unfamiliar picks in this set"
                    : "No matching dishes"}
              </h3>
              <p>
                Check the name, location, budget or time window. Safety filters
                still apply.
              </p>
              <div className="wrap mt-3">
                {data.suggestions.map((x: string) => (
                  <button
                    key={x}
                    className="chip"
                    onClick={() => visit(1, { ...prefs, query: x })}
                  >
                    Try {x}
                  </button>
                ))}
              </div>
            </div>
          )}
          {data.examples.length > 0 && (
            <details className="exclusions">
              <summary>Why were dishes excluded?</summary>
              {Object.entries(data.excluded).map(([k, v]) => (
                <span key={k}>
                  {k} ({String(v)}) ·{" "}
                </span>
              ))}
              {data.examples.map((d: Fields) => (
                <p key={d.id}>
                  {d.id} {d.name} — {d.reasons.join(", ")}
                </p>
              ))}
            </details>
          )}
          <div className={list ? "list" : ""}>
            <Cards dishes={dishes} p={prefs} now={now} />
          </div>
          {page === 1 && (
            <div className="wrap my-5">
              {offset > 0 && (
                <button
                  className="chip"
                  onClick={() => search({ ...value, offset: offset - 24 })}
                >
                  Previous page
                </button>
              )}
              {data.count > (offset || 0) + 24 && (
                <button
                  className="chip"
                  onClick={() =>
                    search({ ...value, offset: (offset || 0) + 24 })
                  }
                >
                  Next page
                </button>
              )}
            </div>
          )}
        </>
      )}
    </>
  );
}
