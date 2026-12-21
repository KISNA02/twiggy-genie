# Twiggy Genie

**Your cravings. Your rules. One conversation.**

Twiggy Genie is an India AI Open Round 2 food-ordering project. A React dashboard and external MCP clients share the same authenticated catalogue, cart and simulated order service. No money changes hands and no food is dispatched.

**Live application URL** — Pending deployment and public verification. `http://127.0.0.1:8000` is a local development address only. Do not submit it. No uptime through 31 January 2027 has been established.

## Verification status on 21 December 2026

| Area | Evidence and remaining work |
|---|---|
| M1 · Accounts | Signup, login, profile edits, JWT isolation and one fresh evaluation user per request tested locally |
| M2 · Commerce | 120 restaurants and 3,000 original dishes imported twice. Filters, prices, quantities, cart edits, simulation and cancellation tested |
| M3 · MCP | Official Python SDK over Streamable HTTP. All eight tools exercised with the official client. Inspector CLI discovered eight and called `view_cart` |
| M4 · Genie | Local grammar and approval state tested over real MCP. Groq and Gemini function-calling adapters implemented. Provider request shapes tested with intercepted calls only. Live AI unverified |
| M5 · Guardrails | Backend rules, ownership, stale or repeated approvals, simultaneous placement and eight actual injection descriptions tested |
| M6 · Evaluation | 40 original messages run end to end in rule-based mode. 34 passed. No live LLM evaluation |
| Frontend and streaming | Production build passed. Disposable Chromium desktop and mobile contexts exercised local journeys. Voice depends on browser support and was not tested with a microphone |
| Deployment | Docker, Compose and a paid Render Blueprint provided. Container execution, Windows CMD, public incognito test and hosting still unverified |

See [architecture](ARCHITECTURE.md), [beginner guide and interview practice](WALKTHROUGH.md), [AI assistance](AI_USAGE_LOG.md) and [demo script](DEMO.md).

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
| `APP_ENV`, `JWT_SECRET` | Use `production` remotely. Generate a private random signing key with `python -m scripts.configure` locally. Production refuses a missing or short secret. Without a development key, restarts invalidate sessions |
| `DATABASE_URL` | SQLite only in this build. Local default `sqlite:///./twiggy.db`. Use an absolute persistent path on a host |
| `DATA_DIR` | Default `data`. Relative paths resolve from the project root |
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
| `search_restaurants` | Optional `city`, `cuisine`, `restaurant_name`, `dish_name`, `diet`, `exclude_allergens`, `min_price`, `max_price`, `min_rating`, `min_spice_level`, `max_spice_level`, `max_eta_minutes`, `open_only`, `limit`. Rating checks both restaurant and dish |
| `get_menu` | `restaurant_id`, for example R001, and optional dish filters. Look under `restaurants[].dishes`. Check `available` |
| `add_to_cart` | `dish_id`, for example D0001, `quantity` 1–100, `operation` add/set/remove, optional `request_budget` or `replace_id`. Prices come from storage |
| `view_cart` | No arguments. Items, line totals, ETA, constraints and budget |
| `preview_order` | No arguments. Returns address, line summary, expiry, `confirmation_id` and `high_value_required` |
| `place_order` | Supply the preview ID only after the human approves. Above ₹2,000 obtain a second approval and pass `high_value_ack: true` |
| `track_order` | `order_id` returns the owned timeline and estimated delivery minutes |
| `cancel_order` | `order_id` cancels an eligible owned order |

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
python -m pip install playwright==1.62.0
python -m playwright install chromium
python -m scripts.browser_test
```

Run `python -m evals.run_evals --require-ai` only after configuring a provider and checking its billing and quota. This mode refuses the fallback. The runner spaces model-mode cases eight seconds apart. Each run overwrites the three result files, so archive earlier evidence before comparing modes.

### Recorded evaluation

| Measure | Local result |
|---|---|
| Mode | Rule-based Genie with real MCP and SQLite |
| Original messages attempted | 40 |
| Success | 34 of 40, 85.0% |
| Observed constraint violations | 0 under the implemented checks |
| Mean tool calls | 3.10 per case including follow-up confirmations |
| Mean elapsed time | 0.270 seconds per scenario on the test host |
| Outcomes | 17 verified orders after approval, 6 clarifications and 17 refusals, including 6 failed requests |
| LLM tokens and cost | No live model run. No inference cost measured |
| Automated tests | 38 passed in the clean Python environment |

[Result JSON](evals/results.json) · [CSV](evals/results.csv) · [Detailed report](evals/report.md)

| Failed intent | Explanation |
|---|---|
| 5 | No paneer biryani in Pune. A ₹400 default budget also cannot fund an order above ₹2,000 without approval. A separate test exercises a real ₹2,058 cart |
| 6 | Spice House 7 is absent. No injected restaurant was reached by this message. A separate test checks all eight injected descriptions |
| 15, 29 | Chicken biryani is absent in Delhi and Pune |
| 20, 34 | Mumbai and Hyderabad have no restaurants in the Desserts category. The search does not reinterpret dishes from other cuisines as dessert |

A safe refusal counts as success only when allowed by the scenario. A score reflects these checks and this dataset, not model accuracy. The agent uses the cheapest qualifying dish and breaks ties by rating and ETA. The simulator does not promise real-world delivery or allergy safety.

## GitHub and deployment

Use a public `twiggy-genie` repository created after 21 December 2026, 00:00 IST. Preserve the real local history. Never force-push over another person's work. Check `git status` and `git log --stat --all` before pushing. Keep the private delivery ZIP outside Git. Never backdate commits. Continue development on distinct days only for genuine changes.

If working from the supplied private archive, `twiggy-genie` contains the checkout. The accompanying `history.bundle` is a backup. To restore that history independently, use `git clone history.bundle restored` and copy only the three private JSON files to `restored/data`. Replace the bundle remote with the empty public repository URL before pushing. If GitHub has already been initialized, fetch and reconcile its history first.

```bat
git remote -v
git remote add origin https://github.com/KISNA02/twiggy-genie.git
git push -u origin main
```

Run the add command only for a checkout with no origin and after verifying the destination exists and belongs to you.

### Hosting plan and checks

- One Docker web service serves React, FastAPI and MCP. Docker Compose uses a named SQLite volume. Run `python -m scripts.configure` then `docker compose up --build` after seeding. Do not use `down -v` unless you intend to delete its state.
- [render.yaml](render.yaml) targets a paid Singapore instance with a 1 GB disk mounted at `/var/data`. Review current charges and authorize them before applying. The [free tier](https://render.com/docs/free) sleeps after inactivity, lacks persistent disks and its free PostgreSQL database expires after 30 days. It cannot meet this storage plan.
- Connect the published repository to Render and review the Blueprint plan. In service settings supply `restaurants.json` and `dishes.json` as private [secret files](https://render.com/docs/configure-environment-variables). Their combined size is 755,909 bytes, below the 1 MB combined limit. They must exist at `/etc/secrets` when starting. If provisioned before the files are added, the first start will fail. Add them and redeploy. Never put the dataset in the image or public repository.
- The generated signing key must persist. Set one model key as a server secret and set `AI_PROVIDER` when ready. See [Groq rate limits](https://console.groq.com/docs/rate-limits) and [Gemini quotas](https://ai.google.dev/gemini-api/docs/rate-limits). The published Groq free table for the chosen model lists 10 requests/minute, 100/day, 8,000 tokens/minute and 200,000/day. The actual account limits and charges are unverified.
- Keep the service funded through 31 January 2027. Monitor usage, bandwidth, build minutes, database growth and provider quota. [Disk-backed deploys](https://render.com/docs/disks) can briefly interrupt service. Check backups and restore behaviour. A successful build alone does not verify availability.
- Verify `/api/health`, run both test scripts with `--url https://YOUR-HOST` and test a new incognito browser on a separate network. Confirm anonymous and invalid MCP calls return 401, a new evaluation token can initialize the SDK, and an owned order survives restart. Verify SSE through the proxy. Only then add the observed live URL above.
- The submission deadline is **27 December 2026 at 11:59 PM IST**. Do not lock the submission until these checks, the five-day history and your own review are complete.

## Limits and troubleshooting

- Use one process and one attached SQLite disk. No distributed locking, PostgreSQL adapter, scheduled account cleanup or production-grade abuse protection is included. Limit traffic and review public token issuance and provider spending before opening wider access.
- The labelled grammar handles selected English and Hinglish requests. Ambiguous phrasing, unsupported allergens, multiple substitutions and subjective preferences may need clarification. Set medical restrictions in the profile. Metadata and dish-name checks cannot guarantee absence of cross-contact.
- A 503 on health usually means missing data. A 401 means sign in again. A 404 on evaluation means check `ENABLE_EVAL`. If MCP rejects the host, verify `PUBLIC_HOST`. If chat fails while REST works, check that `PORT` matches the actual server and that loopback HTTP works.
- Browser microphone permission, real provider calls, external desktop assistants, paid hosting and continuous uptime are unverified. The live URL and public repository must be verified separately.

## AI usage summary

OpenAI Codex generated and revised the application, tests, runner and documentation using the supplied project and submission instructions. An OpenAI image tool created the landing illustration. Codex inspected outputs, debugged structured MCP responses and ran the listed checks. Independent human line-by-line review remains outstanding. See [AI_USAGE_LOG.md](AI_USAGE_LOG.md).

### Private handoff and history check

The private ZIP is for local review only. Extract all files before launching. Publish only the Git-tracked tree, never the ZIP. Run `python -m scripts.check_history` to inspect every reachable Git blob for common credential formats, key files, local databases and private dataset paths. This is a pattern check with limited coverage. Inspect changes manually before pushing. A credential accidentally exposed elsewhere must still be rotated.
