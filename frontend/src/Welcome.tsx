import { useState } from "react";
import {
  ArrowRight,
  Soup,
  Sparkles,
  ShieldCheck,
  PlugZap,
  Check,
  MapPin,
  ArrowLeft,
} from "lucide-react";
import bowl from "./bowl.png";
import { Profile, api } from "./api";
export function Logo() {
  return (
    <span className="logo">
      <i>
        <Soup size={25} />
      </i>
      Twiggy <em>Genie</em>
    </span>
  );
}
const cities = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"];
const diets = ["veg", "jain", "eggetarian", "nonveg"];
const tags = [
  "peanut",
  "tree_nut",
  "dairy",
  "gluten",
  "egg",
  "soy",
  "shellfish",
];
export const errorText = (e: unknown) =>
  e instanceof Error ? e.message : "Unable to connect.";
export function Account({
  user,
  onSuccess,
  signup = true,
}: {
  user?: Profile;
  onSuccess: () => void;
  signup?: boolean;
}) {
  const [allergens, set] = useState<string[]>(user?.allergens || []);
  const [error, fail] = useState("");
  const [busy, wait] = useState(false);
  async function submit(form: HTMLFormElement) {
    wait(true);
    fail("");
    const data: Record<string, any> = Object.fromEntries(new FormData(form));
    if (signup) {
      for (const k of ["budget", "lat", "lng"])
        data[k] = data[k] ? Number(data[k]) : null;
      data.allergens = allergens;
    }
    try {
      const result = await api(
        user ? "profile" : signup ? "auth/signup" : "auth/login",
        user ? "PATCH" : "POST",
        data,
      );
      if (!user) sessionStorage.setItem("token", result.token);
      onSuccess();
    } catch (e) {
      fail(errorText(e));
    } finally {
      wait(false);
    }
  }
  return (
    <form
      className="account grid gap-4"
      onSubmit={(e) => {
        e.preventDefault();
        submit(e.currentTarget);
      }}
    >
      {signup && (
        <label>
          Name
          <input
            name="name"
            required
            defaultValue={user?.name}
            placeholder="Your name"
          />
        </label>
      )}
      {!user && (
        <>
          <label>
            Email
            <input
              name="email"
              type="email"
              required
              autoComplete="email"
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <input
              type="password"
              name="password"
              minLength={10}
              required
              autoComplete={signup ? "new-password" : "current-password"}
              placeholder="At least 10 characters"
            />
          </label>
        </>
      )}
      {signup && (
        <>
          <div className="grid grid-cols-2 gap-3">
            <label>
              Delivery city
              <select name="city" defaultValue={user?.city}>
                {cities.map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
            <label>
              Diet
              <select name="diet" defaultValue={user?.diet}>
                {diets.map((x) => (
                  <option key={x}>{x}</option>
                ))}
              </select>
            </label>
          </div>
          <label>
            Delivery address
            <input
              required
              name="address"
              defaultValue={user?.address}
              placeholder="Use a fictional address for this demo"
            />
          </label>
          <details>
            <summary>Coordinates for ETA (optional)</summary>
            <div className="grid grid-cols-2 gap-3">
              <label>
                Latitude
                <input
                  name="lat"
                  type="number"
                  step="any"
                  min="-90"
                  max="90"
                  defaultValue={user?.lat ?? ""}
                />
              </label>
              <label>
                Longitude
                <input
                  name="lng"
                  type="number"
                  step="any"
                  min="-180"
                  max="180"
                  defaultValue={user?.lng ?? ""}
                />
              </label>
            </div>
          </details>
          <label>
            Default budget (₹)
            <input
              type="number"
              min="1"
              max="1000000"
              defaultValue={user?.budget ?? ""}
              name="budget"
              placeholder="Optional"
            />
          </label>
          <fieldset>
            <legend>Allergens to exclude</legend>
            <div className="flex flex-wrap gap-2 mt-2">
              {tags.map((t) => (
                <button
                  type="button"
                  key={t}
                  className={"chip " + (allergens.includes(t) ? "chosen" : "")}
                  aria-pressed={allergens.includes(t)}
                  onClick={() =>
                    set(
                      allergens.includes(t)
                        ? allergens.filter((a) => a != t)
                        : [...allergens, t],
                    )
                  }
                >
                  {allergens.includes(t) && <Check size={14} />}
                  {t.replace("_", " ")}
                </button>
              ))}
            </div>
          </fieldset>
          <small>
            City centre used if coordinates are blank. Ingredient data cannot
            rule out cross-contact.
          </small>
        </>
      )}
      {error && <p role="alert">{error}</p>}
      <button className="primary" disabled={busy}>
        {busy
          ? "Please wait…"
          : user
            ? "Save profile"
            : signup
              ? "Create account"
              : "Log in"}{" "}
        <ArrowRight size={18} />
      </button>
    </form>
  );
}
export function Welcome({ onSuccess }: { onSuccess: () => void }) {
  const [page, go] = useState("home");
  const [err, fail] = useState("");
  async function demo() {
    try {
      const x = await api("eval/token", "POST", {
        city: "Bengaluru",
        diet: "veg",
        allergens: [],
      });
      sessionStorage.setItem("token", x.token);
      onSuccess();
    } catch (e) {
      fail(errorText(e));
    }
  }
  const highlights = [
    {
      Icon: Sparkles,
      title: "Just say what you crave",
      text: "Ask for a cuisine, a spice level or dinner under ₹300.",
    },
    {
      Icon: ShieldCheck,
      title: "You’re in control",
      text: "Set ingredient filters and review the total before ordering.",
    },
    {
      Icon: PlugZap,
      title: "Connect with MCP",
      text: "Use the same eight ordering tools in a compatible assistant.",
    },
  ];
  return (
    <div className="welcome">
      <header>
        <Logo />
        <div className="flex gap-6 items-center">
          <button onClick={() => go("login")}>Log in</button>
          <button className="dark" onClick={() => go("signup")}>
            Sign up <ArrowRight size={16} />
          </button>
        </div>
      </header>
      {page === "home" ? (
        <>
          <main className="landing">
            <div>
              <div className="eyebrow">
                <Sparkles size={17} /> Your cravings. Your rules. One
                conversation.
              </div>
              <h1>
                Good food
                <br />
                starts with a<br />
                <em>conversation.</em>
              </h1>
              <p>
                Tell Genie what you’re in the mood for. Discover dishes that fit
                your diet, budget and delivery time.
              </p>
              <div className="flex flex-wrap items-center gap-5">
                <button className="primary" onClick={() => go("signup")}>
                  Start ordering <ArrowRight size={19} />
                </button>
                <button className="link" onClick={demo}>
                  Try a demo
                </button>
              </div>
              {err && <p role="alert">{err}</p>}
            </div>
            <div className="art">
              <img
                src={bowl}
                alt="Illustration of a smiling bowl of pulao and paneer"
              />
              <span>
                <MapPin size={16} /> 6 cities across India
              </span>
            </div>
          </main>
          <section className="features">
            {highlights.map(({ Icon, title, text }) => (
              <article key={title}>
                <i>
                  <Icon size={21} />
                </i>
                <div>
                  <h3>{title}</h3>
                  <p>{text}</p>
                </div>
              </article>
            ))}
          </section>
          <footer>
            Simulated orders only · Demo mode uses rules · Preview accounts and
            orders may reset.
          </footer>
        </>
      ) : (
        <div className="authbox">
          <button className="sub" onClick={() => go("home")}>
            <ArrowLeft size={16} /> Back
          </button>
          <h2>{page === "signup" ? "Set your preferences" : "Welcome back"}</h2>
          {page === "signup" && (
            <small>
              Use fictional details and a unique test password. Preview accounts
              may reset.
            </small>
          )}
          <Account
            key={page}
            signup={page === "signup"}
            onSuccess={onSuccess}
          />
          <button
            className="link mt-5"
            onClick={() => go(page === "login" ? "signup" : "login")}
          >
            {page === "login"
              ? "Create an account"
              : "Already registered? Log in"}
          </button>
        </div>
      )}
    </div>
  );
}
