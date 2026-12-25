# Twiggy Genie 2.0

**Your cravings. Your rules. One conversation.**

Twiggy Genie lets compatible AI assistants search 3,000 dishes and place simulated food orders through eight authenticated MCP tools.<br>
It checks diet, allergens, budget and delivery time, explains recommendations, and helps groups compare meal plans.<br>
Checkout revalidates the cart and requires a single-use confirmation, with a second approval above ₹2,000.

**[Open the live Render preview](https://twiggy-genie-bfqp.onrender.com/)** · [Health check](https://twiggy-genie-bfqp.onrender.com/api/health) · [API documentation](https://twiggy-genie-bfqp.onrender.com/docs)

Select **Try a demo**. The first visit after an idle period can take about a minute. This free preview uses the original menu and a rule-based assistant. Its database is temporary. Accounts, carts and simulated orders may reset when the service sleeps or restarts.

**Version note, 25 December 2026.** The free preview still runs `208486e`. On that build, “Confirm?” can approve a pending simulated order. Use “stop” to end checkout. The [new chat checks](TESTING.md#chat-approval-on-25-december-2026) and the 23 December swap changes are verified locally and pending deployment.

## Reviewer quick start

**Test login** — Select **Try a demo** to create an isolated vegetarian Bengaluru account. No password or shared credentials are needed. For email and password testing, use the [disposable login generator](#dedicated-test-login).

**Try an order** — Enter “Show spicy vegetarian food under ₹300” on Home. Add a suggestion, preview the order and approve it to see tracking. No payment or physical delivery takes place.

**Try an unclear edit** — With just a dosa in the cart, say “Remove pizza”. Genie lists the cart and asks which item you meant. Say “Make item 1 two” to change the quantity and review the new total.

**Try the optimizer** — In **Make It Fit**, choose **Try the dosa example → Find combinations**. The example costs ₹613 before optimization and ₹544 after. Applying a proposal changes the cart. Checkout is separate.

| Feature status | Verification |
|---|---|
| Streamable HTTP `/mcp` and `POST /api/eval/token` | All eight tools exercised with the official Python MCP client |
| Catalogue, cart, confirmations and tracking | 163 tests passed locally, including 33 chat approval and ambiguity cases |
| Discovery, group planning, budget and wallet | Desktop, tablet and mobile Chromium checks passed |
| Organizer scenarios | 34 of 40 passed in rule-based mode. [Six cases remain unresolved](PROJECT_AUDIT.md) |
| Live Groq and Gemini requests | Unverified. Tests used intercepted provider responses |
| Hosting | Free Render preview rechecked on 25 December 2026. The first readiness request returned 502 and the retry succeeded. Persistent storage and availability through 31 January 2027 remain outstanding |

## Setup from a public clone

Use Python 3.12, Node.js 24, npm and the original organizer archive. The repository excludes the private catalogue. Supply it on the first run. The importer reads the three expected JSON files and checks their IDs before loading SQLite.

```sh
git clone https://github.com/KISNA02/twiggy-genie.git
cd twiggy-genie
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m scripts.configure
python -m scripts.seed "$HOME/Downloads/1797832421911-twiggy_genie_v1.zip"
(cd frontend && npm ci && npm run build)
python -m scripts.start
```

Adjust the ZIP path if necessary. On Windows use the [CMD launcher](#run-on-windows-with-cmd). If the three JSON files already exist in `data/`, skip the archive import. Startup checks the files and creates missing tables. `scripts.configure` uses [.env.example](.env.example) to create a private signing key and enables demo accounts locally.

Open [the dashboard](http://127.0.0.1:8000) and check [catalogue readiness](http://127.0.0.1:8000/api/health). The local client URL is `http://127.0.0.1:8000/mcp`. See the [eight tool contracts](#eight-tools) and [connection instructions](#api-and-external-clients).

### Evidence and guides

| Need | Where to look |
|---|---|
| Feature inventory, known gaps and test status | [Features](ADVANCED_FEATURES.md) · [Audit](PROJECT_AUDIT.md) |
| Implementation and trade-offs | [Architecture](ARCHITECTURE.md) · [Algorithms](ALGORITHMS.md) |
| Reproduce the 163 tests, eight MCP tools and Chromium checks | [Testing](TESTING.md) · [Evaluation](evals/report.md) |
| Baseline and advanced results | [Innovation report](INNOVATION_REPORT.md) · [Raw results](evals/advanced.json) |
| Getting started and hosting | [Windows](WINDOWS_SETUP.md) · [Deployment notes](DEPLOYMENT.md) |
| Present or study the build | [Three-minute demo](DEMO.md) · [Walkthrough](WALKTHROUGH.md) · [50 questions](INTERVIEW.md) · [AI assistance](AI_USAGE_LOG.md) |

The measured run used the rule-based demo. The Groq and Gemini adapters were tested with intercepted HTTP responses. The public preview passed the [remote checks](TESTING.md#render-preview). No live model calls, billing or long-term availability have been verified.

```mermaid
flowchart TD
  Browser["React dashboard"] --> API["FastAPI + SSE"]
  API --> Genie["Genie"]
  Genie --> Model["Optional provider"]
  Genie --> MCP["Official MCP server"]
  Client["External assistant"] --> MCP
  API --> Service["Commerce and guardrails"]
  MCP --> Service
  Service --> DB["SQLite"]
```

## Run on Windows with CMD

Install 64-bit Python 3.12 with the Python launcher, Node.js 24 with npm, and Git. Extract the project first. Work inside the folder containing `run.cmd`. Use a short local path. No machine learning downloads are required.

**One command** when the three private JSON files already exist in `data`

```bat
run.cmd
```

**From a public clone** use the original organizer ZIP as an argument

```bat
run.cmd "%USERPROFILE%\Downloads\1797832421911-twiggy_genie_v1.zip"
```

The launcher creates a virtual environment, installs dependencies, generates a private signing key if `.env` does not exist, imports data, builds React and starts the app. Leave CMD open for local testing. Open [the local app](http://127.0.0.1:8000). Stop with Ctrl+C.

### Manual setup

```bat
py -3.12 -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r backend\requirements.txt
python -m scripts.configure
python -m scripts.seed "%USERPROFILE%\Downloads\1797832421911-twiggy_genie_v1.zip"
cd frontend
npm ci
npm run build
cd ..
python -m scripts.start
```

On macOS or Linux use `python3.12 -m venv .venv` and `source .venv/bin/activate`. Use forward slashes and your local ZIP path. For independent frontend development run `npm run dev` in `frontend` while the API runs on port 8000. Vite proxies `/api` and `/mcp`. Run verification on the combined build.

### Dataset

Use the organizer's `twiggy_genie_v1` JSON files. If already extracted, copy `restaurants.json`, `dishes.json` and `intents.json` into `data/` and run `python -m scripts.seed` without arguments. The importer only reads the three named ZIP members. It verifies R001–R120, D0001–D3000 and 25 dishes per restaurant, upserts on ID and checks the stored relationships. CSV mirrors are unnecessary. Keep raw files, ZIPs and databases out of Git. The supplied README does not expressly authorize public redistribution.

### Configuration

The private `.env` is loaded from the repository root. System variables take precedence. See [.env.example](.env.example). Restart the server after changing settings.

| Variable | Meaning |
|---|---|
| `APP_ENV`, `JWT_SECRET` | Use `production` for durable hosting. Disposable `preview` mode generates its own key in memory and discards sessions at restart. Generate a private random signing key with `python -m scripts.configure` locally. Production refuses a missing or short secret. Without a development key, restarts invalidate sessions |
| `DATABASE_URL` | SQLite only in this build. Local default `sqlite:///./twiggy.db`. Use an absolute persistent path on a host |
| `DATA_DIR` | Default `data`. Relative paths resolve from the project root |
| `TWIGGY_CATALOGUE_XZ` | Optional private host setting for the two menu tables. Leave blank to use local files. Never check its contents into Git |
| `ENABLE_EVAL` | Set `true` for competition testing and Try a demo. With no setting, token issuance is off. Disable when evaluation is over |
| `PORT`, `PUBLIC_HOST` | Default port 8000. The server and internal MCP client must use the same port. For a custom host set its exact hostname without scheme or path. Render supplies `RENDER_EXTERNAL_HOSTNAME` |
| `DELIVERY_KMH`, `CONFIRM_TTL` | Default speed 30 km/h and preview lifetime 300 seconds |
| `STATUS_SECONDS` | Strictly increasing offsets starting at zero. Default `0,5,15,35,60` |
| `AI_PROVIDER` | `demo` for deterministic grammar, `groq` or `gemini` for model-selected search or clarification |
| `GROQ_API_KEY`, `GROQ_MODEL` | Server-only Groq key. Default model `openai/gpt-oss-20b` |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Server-only Gemini key. Default `gemini-2.5-flash`. Confirm access to a current tool-capable model in your provider console |

Only the selected provider needs a key. A missing key selects the labelled demo. A failing configured provider returns an error and does not silently switch modes. In AI mode, food request text and earlier filters are sent to the provider. Use fictional details for tests.

### Dedicated test login

Select **Try a demo** to enter as a new vegetarian Bengaluru evaluation user without a password. To test email login, run the following command in a second activated CMD while the server runs.

```bat
python -m scripts.demo_account
```

It creates a separate `review-…@example.invalid` account, verifies login and prints its generated email and password once. Use `--url` with the verified HTTPS origin for a hosted test. Share that pair privately with an authorized reviewer. Static credentials are intentionally excluded from this public README and all commits. Never save its terminal output in Git.

## API and external clients

For the hosted demo, use `https://twiggy-genie-bfqp.onrender.com/mcp` with Streamable HTTP. To obtain an isolated test token, send `POST /api/eval/token` to the same host with JSON body `{}`. Keep the returned token private. Preview tokens stop working after a service restart.

Interactive local API documentation is at [Swagger UI](http://127.0.0.1:8000/docs). JSON requests use `Content-Type: application/json`. All commerce, profile, chat and MCP calls require `Authorization: Bearer TOKEN`. Signup, login, health and enabled evaluation-token issuance are public.

| Method | Path | Function |
|---|---|---|
| POST | `/api/auth/signup`, `/api/auth/login` | Create an account or verify a password and issue a token |
| GET, PATCH | `/api/profile` | Read or edit the caller's delivery and safety profile |
| GET | `/api/restaurants`, `/api/restaurants/{restaurant_id}/menu` | Search, filter or read a menu |
| GET, DELETE | `/api/cart` | Inspect or reset the current cart and active chat constraints |
| POST | `/api/cart/items` | Add, set, swap or remove by dish ID |
| PATCH, DELETE | `/api/cart/items/{dish_id}` | Set quantity or remove an item |
| POST | `/api/orders/preview`, `/api/orders/place` | Review then consume a confirmation |
| GET | `/api/orders`, `/api/orders/{order_id}` | Owned order history and timeline |
| POST | `/api/orders/{order_id}/cancel` | Cancel during PLACED or ACCEPTED |
| GET | `/api/orders/{order_id}/events` | SSE simulation updates |
| GET, POST | `/api/chat` | Recent history or stream a new turn using `{"message":"Show my cart"}` |
| GET | `/api/health` | Dataset readiness, evaluation switch and selected mode |
| POST | `/api/eval/token` | Mint a new isolated reviewer token |
| Streamable HTTP | `/mcp` | MCP initialization, discovery and tool calls |

**Generate a token** in CMD. Every call creates a separate account. Copy just the returned token value into your client, without quotes.

```bat
curl.exe -X POST http://127.0.0.1:8000/api/eval/token -H "Content-Type: application/json" -d "{\"diet\":\"veg\",\"allergens\":[\"peanut\"],\"city\":\"Bengaluru\",\"budget\":500}"
```

### Eight tools

| Name | Inputs and behaviour |
|---|---|
| `search_restaurants` | Optional `city`, `cuisine`, `restaurant_name`, `dish_name`, `diet`, `exclude_allergens`, `min_price`, `max_price`, `min_rating`, `min_spice_level`, `max_spice_level`, `max_eta_minutes`, `open_only`, `limit`. Rating checks both restaurant and dish. Optional `less_spicy` previews mild choices |
| `get_menu` | `restaurant_id`, for example R001, and optional dish filters. Look under `restaurants[].dishes`. Check `available` |
| `add_to_cart` | `dish_id`, for example D0001, `quantity` 1–100, `operation` add/set/remove, optional `request_budget`, `replace_id` and `selection`. Prices come from storage |
| `view_cart` | No arguments. Items, line totals, ETA, constraints and budget |
| `preview_order` | No arguments. Returns address, line summary, expiry, `confirmation_id` and `high_value_required` |
| `place_order` | Supply the preview ID only after the human approves. Above ₹2,000 obtain a second approval and pass `high_value_ack: true` |
| `track_order` | `order_id` returns the owned timeline and estimated delivery minutes |
| `cancel_order` | `order_id` cancels an eligible owned order |

In the 23 December source, `search_restaurants(less_spicy=true)` can show levels 0–2 without changing the cart. For a swap, send `add_to_cart` the chosen `dish_id`, original `replace_id`, quantity and a `selection` object with `cart_version` from `view_cart`. It accepts optional `less_spicy`, `diet`, `exclude_allergens`, `min_spice_level`, `max_spice_level` and `max_eta_minutes`. Keep `request_budget` at the top level. The server rejects stale selections and checks the entire cart before saving. The live preview predates both optional inputs.

Read `structuredContent.ok`. Domain failures include `error.code` and `error.message`. SDK schema failures use `isError`. An external client's acknowledgement cannot establish human consent by itself.

### MCP Inspector, Cursor and other clients

1. Run `npx --yes @modelcontextprotocol/inspector@2.20.0`. Use the URL printed by Inspector. Choose Streamable HTTP and enter `http://127.0.0.1:8000/mcp` or the verified public HTTPS endpoint.
2. Add the Authorization header with value `Bearer TOKEN`. Connect, initialize and list tools. Try `view_cart`, then `get_menu` with R001. The Inspector CLI was tested locally. Its web interface was not tested.
3. For Cursor-compatible configuration, adapt the snippet below in a private user configuration. For other remote MCP clients select HTTP and enter the same header. Clients that only support OAuth cannot use this bearer-only endpoint directly. Never commit client configuration containing credentials.

```json
{"mcpServers":{"twiggy":{"type":"http","url":"http://127.0.0.1:8000/mcp","headers":{"Authorization":"Bearer <TOKEN>"}}}}
```

## Reproduce verification

Run these in an activated environment. Pytest starts its own loopback server and isolated database. Other commands require the running application. Browser testing uses an optional dependency.

```bat
python -m pytest -q backend/tests
python -m scripts.smoke_test --order
python -m evals.run_evals
python -m pip install playwright==1.66.1
python -m playwright install chromium
python -m scripts.browser_test
python -m scripts.planning_browser
python -m scripts.wallet_browser
python -m evals.advanced
```

Run `python -m evals.run_evals --require-ai` only after configuring a provider and checking its billing and quota. This mode refuses the fallback. The runner spaces model-mode cases eight seconds apart. Each run overwrites the three result files, so archive earlier evidence before comparing modes.

### Recorded evaluation

| Measure | Local result |
|---|---|
| Mode | Rule-based Genie with real MCP and SQLite |
| Original messages attempted | 40 |
| Success | 34 of 40, 85.0% |
| Alternative dishes checked | 45 across 15 cases, counting each displayed card |
| Observed constraint violations | 0 under the implemented checks |
| Mean tool calls | 3.10 per case including follow-up confirmations |
| Mean elapsed time | 0.329 seconds on 24 December and 0.474 seconds in the 25 December local replay |
| Outcomes | 17 verified orders after approval, 6 clarifications and 17 refusals, including 6 failed requests |
| LLM tokens and cost | No live model run. No inference cost measured |
| Automated tests | 163 passed locally on Python 3.12 |

The [24 December replay](TESTING.md#evaluation-coverage-on-24-december-2026) checks the alternatives shown after a refusal and verifies each checkout turn before sending another approval. Four of the six unresolved cases showed alternatives. They still failed because the requested dish or cuisine was unavailable. The [earlier results](https://github.com/KISNA02/twiggy-genie/blob/00cb49898b5fc494cf68dc7fc9b9dcd57cf3d01c/evals/report.md) remain available.

[Result JSON](evals/results.json) · [CSV](evals/results.csv) · [Detailed report](evals/report.md)

| Failed intent | Explanation |
|---|---|
| 5 | No paneer biryani in Pune. A ₹400 default budget also cannot fund an order above ₹2,000 without approval. A separate test exercises a real ₹2,058 cart |
| 6 | Spice House 7 is absent. No injected restaurant was reached by this message. A separate test checks all eight injected descriptions |
| 15, 29 | Chicken biryani is absent in Delhi and Pune |
| 20, 34 | Mumbai and Hyderabad have no restaurants in the Desserts category. The search does not reinterpret dishes from other cuisines as dessert |

A safe refusal counts as success only when allowed by the scenario. A score reflects these checks and this dataset, not model accuracy. For exact chat hits the agent uses the cheapest qualifying dish and breaks ties by rating and ETA. Discovery uses weighted scores. Alternatives are displayed separately from exact hits. The simulator does not promise real-world delivery or allergy safety.

## Integration and privacy

Additional authenticated planning routes are listed in [Architecture](ARCHITECTURE.md). Compatibility with a particular assistant depends on support for bearer headers and a reachable Streamable HTTP endpoint. No service account secrets are included. The [Render preview](DEPLOYMENT.md#free-render-preview) is a manually deployed Docker service. The paid disk template in `render.yaml` is separate.

## Limits and troubleshooting

- For durable hosting, use one process and one attached SQLite disk. No distributed locking, PostgreSQL adapter, scheduled account cleanup or production-grade abuse protection is included. Limit traffic and review public token issuance and provider spending before opening wider access.
- The labelled grammar handles selected English, Hinglish and Romanized Marathi requests. Ambiguous phrasing, unsupported allergens, multiple substitutions and subjective preferences may need clarification. Set medical restrictions in the profile. Metadata and dish-name checks cannot guarantee absence of cross-contact.
- A 503 on health usually means missing data. A 401 means sign in again. A 404 on evaluation means check `ENABLE_EVAL`. If MCP rejects the host, verify `PUBLIC_HOST`. If chat fails while REST works, check that `PORT` matches the actual server and that loopback HTTP works.
- Browser microphone permission, real provider calls, external desktop assistants, paid hosting and continuous uptime are unverified. A public source repository does not host the FastAPI service.

## AI usage log

OpenAI Codex generated and revised the application, tests, runner and documentation using the supplied project and submission instructions. An OpenAI image tool created the landing illustration and representative dish imagery. Codex inspected outputs, debugged structured MCP responses and ran the listed checks. On 22 December, Codex also reproduced incorrect removals, revised the chat editing logic and added regression tests. On 23 December, Codex fixed partial cart changes on failed swaps and tested the revised source locally and the older preview remotely. On 24 December, Codex added checks for fallback dishes and checkout responses, ran the evaluation and refreshed the reports. On 25 December, Codex reproduced accidental approvals, added a check for uncertain wording and expanded the browser and backend tests. Independent human line-by-line review remains outstanding. See [AI_USAGE_LOG.md](AI_USAGE_LOG.md).

## Protecting private files

Keep the original ZIP, catalogue, local environment, review screenshots and databases outside version control. Run `python -m scripts.check_history` to inspect reachable Git objects for common credential patterns and sensitive file paths. Pattern checks cannot detect every possible secret. Review staged changes before pushing and rotate any exposed credentials.
