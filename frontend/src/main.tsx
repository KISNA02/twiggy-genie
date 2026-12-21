import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Sparkles,
  Compass,
  ShoppingBag,
  User,
  PlugZap,
  Settings,
  LogOut,
  SendHorizontal,
  Mic,
  MapPin,
  Menu,
  X,
  ArrowUpRight,
  Soup,
  Clock,
  Flame,
  ShieldCheck,
  Volume2,
  Home as House,
  WandSparkles,
  Users,
  Wallet,
  Scale,
  Heart,
  SlidersHorizontal,
  AudioLines,
  Timer,
  Utensils,
  ChevronDown,
} from "lucide-react";
import { Account, Welcome, Logo, errorText } from "./Welcome";
import { api, events, Cart, ChatLine, Profile, Order } from "./api";
import { Basket, Integration, Tracking, Edit } from "./Panels";
import bowl from "./bowl.png";
import "@fontsource-variable/dm-sans";
import "./style.css";
import "./studio.css";
import { State, Home, BrowsePage, Fields, Card, Item } from "./Discover";
import { FitPage, Squad, Proposal } from "./Planner";
import { Compare, Preferences, Activity } from "./Insights";

const pages = [
  "Genie chat",
  "Explore restaurants",
  "My orders",
  "Profile",
  "MCP integration",
  "Settings",
  "Home",
  "Genie Decide",
  "Genie Squad",
  "Make It Fit",
  "Compare",
  "Favourites",
  "Taste profile",
  "Wallet insights",
  "Genie activity",
  "Eat Before",
  "Alternatives",
];
const icons = [
  Sparkles,
  Compass,
  ShoppingBag,
  User,
  PlugZap,
  Settings,
  House,
  WandSparkles,
  Users,
  Utensils,
  Scale,
  Heart,
  SlidersHorizontal,
  Wallet,
  AudioLines,
  Timer,
  Sparkles,
];
const quick = [
  ["Something spicy", "Suggest something spicy under ₹300", Flame],
  ["Ready in 30 min", "Find food within 30 minutes", Clock],
  ["A sweet treat", "Show desserts under ₹250", Soup],
] as const;
function App() {
  const [logged, sign] = useState(!!sessionStorage.getItem("token"));
  const [taste, setTaste] = useState<Fields>({}),
    [seed, seedPage] = useState<Fields>({});
  const [page, go] = useState(6),
    [drawer, open] = useState(""),
    [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const [user, profile] = useState<Profile>(),
    [cart, basket] = useState<Cart>(),
    [orders, track] = useState<Order[]>([]);
  const [mode, setMode] = useState("demo"),
    [speak, voice] = useState(false);
  const [messages, show] = useState<ChatLine[]>([]),
    [draft, type] = useState("");
  const end = useRef<HTMLDivElement>(null);
  const controller = useRef<AbortController | null>(null);
  const orderKey = orders
    .filter((o) => !["DELIVERED", "CANCELLED"].includes(o.status))
    .map((o) => o.order_id)
    .join(",");
  function visit(p: number, options: Fields = {}) {
    seedPage(options);
    go(p);
    open("");
    fail("");
  }
  function logout() {
    controller.current?.abort();
    sessionStorage.removeItem("token");
    sign(false);
    voice(false);
    profile(undefined);
    basket(undefined);
    track([]);
    show([]);
    type("");
    visit(6);
    setTaste({});
  }
  async function refresh() {
    const [c, o, t] = await Promise.all([
      api("cart"),
      api("orders"),
      api("taste"),
    ]);
    setTaste(t);
    basket(c);
    track(o);
  }
  async function load() {
    try {
      const [u, h] = await Promise.all([api("profile"), api("chat")]);
      profile(u);
      setMode(h.mode);
      show(h.history);
      await refresh();
    } catch (e) {
      fail(errorText(e));
    }
  }
  useEffect(() => {
    if (logged) load();
  }, [logged]);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, page, busy]);
  useEffect(() => {
    if (!orderKey || !logged) return;
    const abort = new AbortController();
    for (const id of orderKey.split(",")) {
      let first = true;
      events("orders/" + id + "/events", abort.signal, (_, o: Order) => {
        track((current) => current.map((a) => (a.order_id === id ? o : a)));
        if (!first)
          show((prev) => [
            ...prev,
            {
              role: "assistant",
              text:
                "Order " +
                o.order_id +
                " · " +
                o.status.replaceAll("_", " ") +
                " (simulation)",
            },
          ]);
        first = false;
      }).catch(() => {
        if (!abort.signal.aborted)
          fail("Tracking interrupted. Refresh the page to reconnect.");
      });
    }
    return () => abort.abort();
  }, [orderKey, logged]);
  async function change(fn: () => Promise<unknown>) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      await fn();
      await refresh();
    } catch (e) {
      fail(errorText(e));
    } finally {
      wait(false);
    }
  }
  const edit: Edit = (d, operation = "add", quantity = 1) =>
    change(() =>
      api("cart/items", "POST", { dish_id: d.id, operation, quantity }),
    );
  async function send(raw: string) {
    const message = raw.trim();
    if (busy || !message) return;
    visit(0);
    type("");
    wait(true);
    const line: ChatLine = { role: "assistant", text: "", trace: [] };
    const idx = messages.length + 1;
    show([...messages, { role: "user", text: message }, line]);
    const ctrl = new AbortController();
    controller.current = ctrl;
    try {
      await events(
        "chat",
        ctrl.signal,
        (name, value) => {
          if (name === "text") line.text += value;
          if (name === "tool_started")
            line.trace!.push(
              "Calling " + value.tool.replaceAll("_", " ") + "…",
            );
          if (name === "tool_completed" || name === "tool_error")
            line.trace![line.trace!.length - 1] =
              (name === "tool_error" ? "Failed · " : "✓ ") +
              value.tool.replaceAll("_", " ");
          if (name === "cart") basket(value);
          if (name === "recommendations" || name === "alternatives")
            line.dishes = value;
          if (name === "reorder") line.plan = value;
          if (name === "tool_completed" && value.ms != null)
            line.trace![line.trace!.length - 1] += " · " + value.ms + " ms";
          if (name === "confirmation_required") line.approve = true;
          if (name === "error") fail(value.message);
          show((prev) => prev.map((m, i) => (i === idx ? { ...line } : m)));
        },
        message,
      );
      if (speak && window.speechSynthesis)
        window.speechSynthesis.speak(new SpeechSynthesisUtterance(line.text));
      await refresh();
    } catch (e) {
      if (!ctrl.signal.aborted) fail(errorText(e));
    } finally {
      wait(false);
    }
  }
  function listen() {
    const Recognition =
      (window as any).SpeechRecognition ||
      (window as any).webkitSpeechRecognition;
    if (!Recognition) {
      fail(
        "Voice input isn’t supported in this browser. Please type your request.",
      );
      return;
    }
    const rec = new Recognition();
    rec.lang = "en-IN";
    rec.onresult = (e: any) => type(e.results[0][0].transcript);
    rec.onerror = () =>
      fail("Couldn’t hear you. Check microphone permission or type instead.");
    try {
      rec.start();
    } catch {
      fail("Microphone unavailable. Please type instead.");
    }
  }
  if (!logged) return <Welcome onSuccess={() => sign(true)} />;
  if (!user || !cart)
    return (
      <div className="authbox">
        <Logo />
        <p className="my-6">{error || "Loading your preferences…"}</p>
        <button className="dark" onClick={logout}>
          Return to sign in
        </button>
      </div>
    );
  const composer = (
    <div className="composer">
      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(draft);
        }}
      >
        <button type="button" aria-label="Dictate" onClick={listen}>
          <Mic size={21} />
        </button>
        <input
          aria-label="Message"
          maxLength={1200}
          placeholder={
            window.innerWidth < 500
              ? "Tell Genie your craving…"
              : "Tell Genie what you are craving today…"
          }
          value={draft}
          onChange={(e) => type(e.target.value)}
        />
        <button
          className="primary"
          disabled={busy || !draft.trim()}
          aria-label="Send"
        >
          <SendHorizontal size={18} />
        </button>
      </form>
      <small>
        Simulated orders · Review the total and ingredients before confirming
      </small>
    </div>
  );
  const signal = async (action: string, id = "") => {
    try {
      const signals = await api("signals", "POST", { action, id });
      if (action === "clear") show([]);
      setTaste((prev) => ({ ...prev, signals }));
      if (action === "reset") await refresh();
    } catch (e) {
      fail(errorText(e));
    }
  };
  const apply = (id: string, i: number) =>
    change(async () => {
      await api("plans/" + id + "/apply", "POST", { option: i, approve: true });
      visit(0);
      if (window.innerWidth <= 860) open("cart");
    });
  const pick = (d: Item, p: Fields, n: number) =>
    change(async () => {
      try {
        await api("pick", "POST", { id: d.id, quantity: n, preferences: p });
      } catch (e) {
        if (errorText(e).includes("exceeds"))
          visit(9, { ...p, add: d.id, quantity: n });
        throw e;
      }
      if (page !== 0 || window.innerWidth <= 860) open("cart");
    });
  return (
    <State.Provider
      value={{
        user,
        cart,
        orders,
        taste,
        busy,
        visit,
        signal,
        apply,
        pick,
        run: change,
        fail,
        seed,
        send,
      }}
    >
      <div className={"layout " + (page === 0 ? "chatLayout" : "studio")}>
        <div className="mobile">
          <button aria-label="Navigation" onClick={() => open("nav")}>
            <Menu />
          </button>
          <Logo />
          <button aria-label="Cart" onClick={() => open("cart")}>
            <ShoppingBag size={20} />
            {cart.items.length}
          </button>
        </div>
        {drawer && (
          <button
            aria-label="Close"
            className="shade"
            onClick={() => open("")}
          />
        )}
        <aside className={"side " + (drawer === "nav" ? "shown" : "")}>
          <Logo />
          <nav>
            {[
              [6, 0, 1, 11],
              [7, 15, 8, 9, 10],
              [2, 12, 13, 3],
              [14, 4, 5],
            ].map((section, group) => (
              <div key={group}>
                <h4>
                  {["Discover", "Meal tools", "Your account", "System"][group]}
                </h4>
                {section.map((i) => {
                  const Icon = icons[i];
                  return (
                    <button
                      key={i}
                      onClick={() => visit(i)}
                      className={page === i ? "selected" : ""}
                    >
                      <Icon size={18} />
                      {pages[i]}
                      {i === 10 && !!taste.signals?.compare?.length && (
                        <b>{taste.signals.compare.length}</b>
                      )}
                    </button>
                  );
                })}
              </div>
            ))}
          </nav>
          <div className="person">
            <button onClick={() => visit(3)}>
              <i>{user.name[0].toUpperCase()}</i>
              <div>
                <b>{user.name}</b>
                <small>
                  {user.diet} · {user.city}
                </small>
              </div>
            </button>
            <button aria-label="Log out" onClick={logout}>
              <LogOut size={17} />
            </button>
          </div>
        </aside>
        <section className="centre">
          <div className="top">
            <button className="city" onClick={() => visit(3)}>
              <MapPin size={17} />
              {user.city}
              <ChevronDown size={14} />
            </button>
            <div className="wrap">
              <span className="badge">
                <Sparkles size={14} />
                {mode === "demo"
                  ? "Rule-based demo · AI off"
                  : mode + " · AI search"}
              </span>
              {page !== 0 && (
                <button className="cartButton" onClick={() => open("cart")}>
                  <ShoppingBag size={17} /> Cart · {cart.items.length}
                  {cart.total ? " / ₹" + cart.total : ""}
                </button>
              )}
            </div>
          </div>
          {error && (
            <button className="error" role="alert" onClick={() => fail("")}>
              {error}
              <X size={16} />
            </button>
          )}
          {page === 0 ? (
            <>
              <section className="scroll chat">
                {messages.length === 0 ? (
                  <div className="hello">
                    <img src={bowl} alt="Illustrated rice bowl" />
                    <h2>
                      What are you <em>craving?</em>
                    </h2>
                    <p>I’ll check the menu against your preferences.</p>
                    <span className="badge">
                      <ShieldCheck size={15} />
                      {user.diet} ·{" "}
                      {user.allergens.length
                        ? "Excluding " + user.allergens.join(", ")
                        : "No allergens selected"}
                    </span>
                    <div className="prompts">
                      {quick.map(([title, text, Icon]) => (
                        <button key={title} onClick={() => send(text)}>
                          <Icon size={20} />
                          {title}
                          <ArrowUpRight size={16} />
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  messages.map((m, i) => (
                    <div
                      key={i}
                      className={m.role === "user" ? "mine" : "reply"}
                    >
                      {m.role === "assistant" && (
                        <b className="flex gap-1 items-center mb-1">
                          <Sparkles size={16} />
                          Genie
                        </b>
                      )}
                      {m.trace?.length ? (
                        <details className="trace">
                          <summary>{m.trace.length} MCP tool calls</summary>
                          {m.trace.map((t, k) => (
                            <div key={k}>{t}</div>
                          ))}
                        </details>
                      ) : null}
                      <div>{m.text || "Checking…"}</div>
                      {m.dishes?.map((d) => (
                        <Card key={d.id} d={d as Item} />
                      ))}
                      {m.plan && <Proposal plan={m.plan} />}
                      {m.approve && i === messages.length - 1 && !busy && (
                        <div className="flex gap-2 mt-3">
                          <button
                            className="dark"
                            onClick={() => send("Yes, confirm")}
                          >
                            Yes, confirm
                          </button>
                          <button className="chip" onClick={() => send("No")}>
                            Stop
                          </button>
                        </div>
                      )}
                    </div>
                  ))
                )}
                <div ref={end} />
              </section>
              {composer}
            </>
          ) : (
            <div
              className={"scroll panel p" + page}
              key={page + JSON.stringify(seed)}
            >
              {page === 6 && <Home>{composer}</Home>}
              {[1, 7, 11, 15, 16].includes(page) && <BrowsePage page={page} />}
              {page === 8 && <Squad />}
              {page === 9 && <FitPage />}
              {page === 10 && <Compare />}
              {(page === 12 || page === 13) && (
                <Preferences wallet={page === 13} />
              )}
              {page === 14 && <Activity />}
              {page === 2 && (
                <Tracking
                  orders={orders}
                  cancel={(o) =>
                    change(() =>
                      api("orders/" + o.order_id + "/cancel", "POST"),
                    )
                  }
                />
              )}
              {page === 3 && (
                <>
                  <h2>Delivery profile</h2>
                  <Account
                    user={user}
                    onSuccess={() => {
                      load();
                      visit(0);
                    }}
                  />
                </>
              )}
              {page === 4 && <Integration />}
              {page === 5 && (
                <>
                  <h2>Settings</h2>
                  <button className="chip" onClick={() => voice(!speak)}>
                    <Volume2 size={17} /> Read replies aloud ·{" "}
                    {speak ? "On" : "Off"}
                  </button>
                  <p className="sub mt-4">
                    Voice support depends on your browser. Its speech service
                    may process your audio. Type instead to avoid microphone
                    access.
                  </p>
                  <p className="sub mt-4">
                    The server stores your profile, cart, orders and recent
                    chat. In AI mode, food requests and previous search filters
                    go to the configured provider. Use fictional demo details.
                  </p>
                  <button className="dark mt-6" onClick={logout}>
                    Log out
                  </button>
                </>
              )}
            </div>
          )}
        </section>
        <aside className={"basket " + (drawer === "cart" ? "shown" : "")}>
          <button
            aria-label="Close cart"
            className="mobileclose"
            onClick={() => open("")}
          >
            <X size={18} />
          </button>
          <Basket
            fit={() => visit(9)}
            cart={cart}
            disabled={busy}
            edit={edit}
            reset={() =>
              change(async () => {
                await api("cart", "DELETE");
                open("");
              })
            }
            preview={() => send("Preview order")}
          />
        </aside>
      </div>
    </State.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
