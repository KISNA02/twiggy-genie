# Explaining Twiggy Genie

## Start with one order

Imagine a vegetarian in Bengaluru asking for a spicy dinner under ₹300 in 30 minutes, without peanuts. The system searches actual menus and checks the price, preparation time, distance, diet and allergen flags. In the measured local run it picked a ₹272 Mysore Masala Dosa (Regular) with a 17-minute ETA. The preview was shown before a controlled confirmation placed the simulated order. Changing the address or catalogue can change the result.

A short interview introduction is “I’m presenting a conversational ordering project built with AI assistance. The browser and external assistants share eight MCP tools and the same backend rules. I can demonstrate the live local ordering path and explain how we prevent duplicate or unsafe orders. The measured run used the deterministic mode.”

## Reading order

| Module | Open this first | What it does and why |
|---|---|---|
| `frontend/src/Welcome.tsx` | `Welcome`, `Account` | Renders the landing page and validated login, signup and profile forms. The demo button creates an isolated evaluation identity |
| `frontend/src/api.ts` | `api`, `events` | Adds the tab's bearer token, checks HTTP responses and reassembles SSE messages even when a network chunk ends in the middle of an event |
| `frontend/src/main.tsx` | `App`, `send`, `change`, `refresh` | Holds the current screen, chat and server-returned cart. Updates chat while events arrive. A separate listener watches active orders |
| `frontend/src/Panels.tsx` | `Basket`, `Tracking`, `Integration` | Shows prices, filters, quantity controls, history, cancellation and copyable MCP setup. The food illustration is decorative |
| `frontend/src/style.css` and `vite.config.ts` | Layout rules and development proxy | CSS and Tailwind handle the three-column and mobile layouts. Vite builds browser assets and proxies development requests |
| `backend/app/config.py` | `CENTRES`, `TIMES`, `TTL` | Loads environment values and rejects invalid configuration before serving traffic |
| `backend/app/models.py` | `User`, `Cart`, `Confirmation`, `Order` | Defines how Python objects map to database rows. Restaurant and Dish preserve organizer IDs |
| `backend/app/database.py` | `transaction` | Opens a session, acquires the write lock when necessary and commits or rolls back as one unit |
| `scripts/seed.py` | `seed` | Checks expected IDs and relationships, then adds or updates records without duplicates |
| `backend/app/schemas.py` | `Filters`, `Edit`, `Placement` | Pydantic turns untrusted inputs into validated values. Unknown top-level fields are rejected |
| `backend/app/auth.py` | `create`, `login`, `identify` | Hashes passwords, issues signed tokens and derives identity. Evaluation users skip password login |
| `backend/app/main.py` | `lifespan`, `chat`, `updates` | Starts the SDK, routes REST calls, streams events and serves the built frontend |
| `backend/app/services/guardrails.py` | `normalize`, `checks`, `combine`, `travel` | Normalizes allergies, intersects safety limits and computes travel time |
| `backend/app/services/commerce.py` | `search`, `summary`, `edit`, `preview`, `place` | Performs real catalogue filtering, pricing, validation, atomic swaps and exactly-once consumption of a preview |
| `backend/app/services/simulator.py` | `status`, `track` | Derives the timeline from saved timestamps. Checks ownership and cancellation windows |
| `backend/app/mcp_server.py` | `protected`, `execute`, eight decorated tools | Verifies bearer authentication before MCP processing. Translates typed tool inputs into commerce calls and returns structured results |
| `backend/app/agent/client.py` | `connect` | Opens the official Streamable HTTP client, initializes a session and closes it after use |
| `backend/app/agent/providers.py` | `mode`, `plan` | Builds an OpenAI-compatible function-calling request for Groq or Gemini. Only search and clarification choices are accepted |
| `backend/app/agent/language.py` | `action_clarification`, `limits`, `budget`, `quantity`, `filters` | Parses common English and Hinglish phrases and merges validated model suggestions with exact local constraints |
| `backend/app/agent/cart_edits.py` | `parse_edit`, `resolve_line`, `ask_for_line` | Recognizes one cart command, looks for exactly one matching line and shows numbered choices when the target is unclear |
| `backend/app/agent/genie.py` | `Turn.run`, `call`, `search`, `preview`, `stream` | Chooses the next action, calls the real MCP client, checks approval timing and streams factual results |
| `evals/run_evals.py` | `chat`, `evaluate`, `run` | Starts a fresh account per case, feeds original text to the service and checks state before and after confirmation |
| `evals/checks.py` | `check_menu`, `preview_matches`, `second_prompt_matches` | Checks displayed dishes against the catalogue, matches the preview to the cart and verifies the extra approval prompt |
| `backend/tests` | `conftest.py`, `test_system.py` | Boots a temporary server with an isolated database. Exercises HTTP, MCP, validation and concurrency |
| `scripts` | `start`, `configure`, `demo_account`, `smoke_test`, `browser_test` | Launches the app, prepares private configuration, verifies demo credentials and tests SDK and browser journeys |
| `Dockerfile`, `docker-compose.yml`, `render.yaml` | Build stages, volume and runtime variables | Packages the frontend and backend together. The database lives outside the disposable application image |

React separates screens into reusable pieces. TypeScript catches mismatched data shapes while building. Lucide supplies consistent icons. FastAPI turns type hints into API validation and documentation. SQLAlchemy centralizes database operations. SQLite avoids a separate local database server. HTTPX supports both REST tests and MCP transport. Pytest gives isolated, repeatable assertions.

## Follow one tool call

1. Type “Show my cart”. React calls `POST /api/chat`.
2. `Turn.run` recognizes a read request. `Turn.call` emits a tool-start event and sends `view_cart` with no user ID.
3. The official client sends the bearer token to `/mcp`. The server verifies the signature and uses the subject to look up a single cart.
4. `summary` reads the current menu rows, computes quantity times price and checks the result against all limits.
5. The MCP response contains structured data. Genie emits a completed trace and a cart event. React rerenders the basket.

Direct buttons use REST. Both REST and MCP call the same commerce functions. A user inspecting the browser cannot lower a price by changing a displayed number.

## When Genie asks and when it acts

| User input | Behaviour |
|---|---|
| Something nice | Asks for a dish or cuisine |
| Make it two with no previous selection | Asks which dish |
| Show spicy food under ₹300 | Searches and shows options without placing an order |
| Order dosa | Adds the cheapest matching dosa, reads the cart, previews and waits |
| Make it two | Sets the quantity when the cart has one line. With several lines Genie asks which one |
| Remove dosa | Removes a unique matching line. Two dosa variants trigger a numbered question |
| Make item 2 three | Updates only the second cart line and requests a fresh preview |
| Add the second one | Selects the second recommendation. These positions refer to the displayed suggestions |
| Change budget to 700 | Records explicit approval for a new cart limit |
| Make it less spicy | Shows milder choices and leaves the cart alone |
| Swap the dosa for something less spicy | Replaces one matching line only if the whole cart still passes the checks |
| Confirm? | Asks for clarification and ends the pending chat approval. A fresh preview is required |
| Order dosa or idli | Asks for one choice and any restrictions before changing the cart |
| Cancel my order? | Leaves the order active and explains the explicit cancellation command |
| Yes, confirm | Needs a pending displayed preview. Above ₹2,000 the first approval only prompts again |
| Track my order | Looks up the latest owned order |
| Cancel my order | Cancels only while eligible |

To see why punctuation matters, run the current code locally and say “Order a dosa”, then “Confirm?”. The approval button disappears and the item stays in your cart. A later “yes” cannot place the old order. Ask for “Preview” and review the total before explicitly approving. In `Turn.run`, compare the original `self.message` with `self.text`, which loses punctuation. Run `python -m pytest -q backend/tests/test_chat_consent.py` to check the same behaviour through HTTP. Speech recognition can omit question marks, so check the transcript when using voice input.

To debug a wrong selection, start with `python -m pytest -q backend/tests/test_cart_edits.py`. In chat, try “Show my cart”. The line numbers start at 1. If someone changes the cart before the next chat edit, Genie checks the saved version against `view_cart` and asks again. For “replace the dosa with idli”, the resolver finds the dosa’s ID in the cart. Only the idli request goes to the search step. The new dish keeps the previous quantity. A successful edit invalidates older previews.

For a swap, imagine you have a spicy dosa and ₹900 as your limit. Say “Swap the dosa for something less spicy under ₹1”. The new request fails because nothing fits ₹1. The dosa, the ₹900 limit and your allergy rules stay as they were. A later “yes” cannot approve the old chat preview.

To trace the fix, run `python -m pytest -q backend/tests/test_swap_safety.py`. Start in `Turn.search`, where `proposed_budget` checks a possible limit. Follow `combine` in `guardrails.py` to see which filters are kept. In `commerce.edit`, the version number tells the server whether someone changed the cart during the search. Saving a swap and its limits together means that even a conflict with a second dish undoes the whole edit. Ask for a fresh preview before confirming.

The language model cannot call placement. Exact confirmation words are handled by application code. The preview stores the owner, cart version, profile revision, contents, price, expiration and consumption flags. A writer lock covers the final checks and writes. If two requests arrive simultaneously, the second reads the consumed state. The public MCP interface depends on the external client collecting human approval.

## How to check the evaluator

Imagine asking for pizza without peanuts. The app cannot find a pizza and suggests three other dishes. The old runner could see the refusal and skip the three cards. Now `check_menu` checks each card against the catalogue, diet, allergen exclusions and active limits. A card containing peanuts fails the safety check even when the message says the request was refused. Offering a safe substitute still leaves an exact pizza request unfulfilled.

The runner also acts as a simulated customer. It reads the saved cart and checks the preview before replying. A preview showing two items when the cart has one stops the test, even if the prices add up to the same total. Above ₹2,000 it checks that the first approval left the cart unchanged, placed no order and prompted again for the same total. Finally it compares the order event, saved order and original cart.

To debug a false pass, run `python -m pytest -q backend/tests/test_evaluation.py`. Look at the `change` function in the failing test to see which field was altered. Look for the corresponding check in `evals/checks.py` or `evaluate`. Compare the two lists in the JSON report. `failures` contains every failed check and `violations` contains the safety failures.

## Actual failures and fixes

| Observation | What changed or remains unresolved |
|---|---|
| “Remove pizza” deleted a different dish when pizza was absent | Replaced the last-item fallback with a unique match or a numbered question. A whole-word check keeps “ice” from selecting “rice” |
| The first SDK call returned readable JSON text without structured content | Added typed dictionary return annotations to all tools. Re-ran the official client and Inspector |
| A separate shell could not connect to the temporary local server | Ran the server and client in the same execution environment. The automated fixture starts its own child server |
| The installed browser launcher pointed at a missing binary | Used an available headless Chromium package with `CHROMIUM_PATH`. Both viewport journeys then passed |
| An extra approval could be sent too early | Stored the preview completion time and checked when the next message arrived |
| A higher request budget could bypass the default cap | Required explicit approval and added a regression test |
| Intent 5 did not reach a second confirmation | Kept the Pune refusal. Tested two-step placement independently using six D0001 items at ₹343 each |
| Intent 6 did not exercise the expected injection | Kept the failure because the named restaurant was absent. Checked the eight actual injected records separately |
| Intents 15 and 29 could not order chicken biryani | The two cities have no matching dish. No cross-city substitutions were made |
| Intents 20 and 34 could not match dessert | The category is absent in those cities. More inclusive dish tagging could improve discovery with organizer-approved labels |

The six evaluation failures remain in the reported score. A separate passing test does not replace a failed intent.

## Make a safe change and test it

- To slow the simulation, edit `STATUS_SECONDS` in the private environment file, restart and create a new order. Old orders keep their original schedule.
- To add an allergen synonym, edit `ALIASES` in `guardrails.py`. Add one parameterized test for the new word, then run `python -m pytest -q backend/tests -k allergy`.
- To change a prompt suggestion, edit `quick` in `main.tsx`. Run `npm run build` in `frontend`, restart and follow the button in a new browser session.
- To trace an unexpected refusal, inspect the actual tool error first. Read the profile, view the cart and reproduce the filtered menu query. Compare the dish row to the user's constraints. Do not disable a safety check to make a test green.
- To investigate a stale preview, compare the cart version, confirmation expiry and profile revision. A fresh preview is required after a change.
- To debug a provider failure, check the selected model and mode, quota and provider status privately. Keep keys, bearer tokens, addresses and raw request logs out of screenshots and commits.

## Interview practice

1. **What problem does Twiggy Genie solve?** A user can search, review and place simulated food orders through conversation or an external assistant while keeping one set of safety rules.
2. **What is MCP?** A protocol that allows clients to discover and call tools with defined inputs and outputs.
3. **Why use the official SDK?** It handles initialization, schema discovery and transport details that otherwise need a custom implementation.
4. **How do you know the server works?** The official client initialized it, listed eight tools and executed an entire simulated order and cancellation. Inspector also listed the tools and read a cart locally.
5. **Why Streamable HTTP?** A remote assistant can connect to a hosted URL without launching a local process.
6. **What does FastAPI do?** It accepts HTTP requests, validates inputs, runs handlers and streams responses.
7. **Why use Pydantic?** It rejects malformed fields and invalid types before a service acts on them.
8. **What does SQLAlchemy do?** It maps Python objects to SQL tables and manages transactions.
9. **Why SQLite?** It is a persistent file with easy local setup. Its single-writer design limits scale.
10. **Why store the original IDs?** External clients and the evaluator refer to the organizer’s identifiers.
11. **What is idempotent seeding?** Loading the same files again leaves the same records and counts.
12. **What is a bearer token?** A credential a client presents on each request. Anyone who obtains it may act as that identity until expiry.
13. **How do you protect passwords?** Store an Argon2 hash and verify it at login. Never put plaintext passwords in Git.
14. **Why ignore a client-supplied user ID?** A caller could type another person's ID. The signed token supplies the identity instead.
15. **How do evaluation accounts stay isolated?** Every token request creates a new user, cart and conversation.
16. **Why check allergies repeatedly?** The cart, profile or catalogue can change after the first search.
17. **What happens with missing allergen metadata?** Unknown or malformed metadata fails validation. An empty list still cannot guarantee absence of cross-contact.
18. **How do you defend against catalogue prompt injection?** Keep descriptions out of the model path and enforce authorization, prices and confirmation in backend code.
19. **How is the budget applied?** Compare the sum of all line subtotals against the active limit. An explicit approval is needed to raise an active cap.
20. **Why is the spice check separate from allergies?** Spice is a preference. The stored allergy restriction remains in force even if the user changes spice levels.
21. **How is ETA calculated?** Estimate straight-line distance using Haversine, convert it to whole travel minutes, and add preparation time.
22. **How do multiple restaurants work?** They fulfil the same logical order independently. The longest line ETA determines completion.
23. **Why preview an order?** It gives the user the exact destination, items and total before any purchase is recorded.
24. **What invalidates a preview?** Expiry, reuse, another owner, a changed profile, different contents, changed price or failed revalidation.
25. **How do concurrent requests avoid duplicate placement?** SQLite takes a writer lock before checking the preview. One transaction consumes it and inserts the order. A unique database constraint adds protection.
26. **What happens at exactly ₹2,000?** One approval is enough. An amount greater than ₹2,000 needs a second approval.
27. **Can MCP prove human consent?** No. A third-party client is responsible for asking its user and supplying the acknowledgement.
28. **What happens when there is no model key?** The dashboard labels the local rule-based mode. Its results cannot be reported as LLM performance.
29. **What can the model decide?** It can propose search arguments or clarification. Server code validates inputs, controls writes and decides whether approval is sufficient.
30. **Why use SSE?** The browser can display incremental text, real tool events and changing order status over an HTTP response.
31. **Why use fetch for the stream?** The application needs a POST body and an Authorization header. The browser can decode the response incrementally.
32. **How does status survive restarts?** Creation time and ordered offsets are stored with the order. The server reconstructs the timeline when queried.
33. **How is cancellation handled?** Check ownership and current stage, record the cancellation time and stop further transitions.
34. **What did the evaluation measure?** Forty original fresh-account requests were checked against expected outcomes, real carts and controlled confirmations. Thirty-four passed the rule-based checks.
35. **Why did some refusals fail?** The evaluator distinguishes safe rejection from successful fulfilment. A refusal cannot satisfy a required order preview.
36. **What did AI contribute?** Codex generated and debugged substantial code, tests and documentation. An image tool supplied the illustration. Live model inference remains unverified.
37. **What would you improve for a larger launch?** Shared transaction-safe storage, distributed turn coordination, traffic limits, secret rotation, retention controls and provider monitoring.
38. **How would you prove the site is ready?** Verify the public URL in a fresh browser, run remote SDK tests, observe streaming, restart the hosted service, check saved state and monitor quotas through the required date.


## Walk through a planning decision

1. In a Bengaluru demo account choose **Genie Decide**. Set ₹300 and minimum spice 4. **Why this dish?** shows the component points. Changing the ranking priority changes relative weights. A hard conflict always removes the item first.
2. Save a heart, select two dishes for comparison and open **Compare**. A matching price cell can be highlighted on both dishes. Select **Find similar** for an option you cannot use. Add only the replacement you want.
3. In **Make It Fit**, load the dosa example and run the search. The data in `Planner.tsx` fills the initial form. The entire calculation lives in `services/plans.py`. Verify the ₹69 difference before applying. Checkout is a separate action.
4. In **Genie Squad**, make one member Jain and another vegetarian. The group budget is a hard cap. Try a small cap to see a failure, then a feasible cap. Check both individual amounts and the equal split. Equal contributions can exceed personal limits and are flagged. No funds move.
5. To test delivery, set an IST cutoff in **Eat Before**. For a short test set a deadline that has already passed. No dish can qualify. The simulation's one-minute lifecycle is independent of travel estimates.
6. For an external client, follow the README token and header instructions. Use **Genie activity** to compare the handler events with the trace shown in chat. Wallet spending appears only after delivery.
7. Read `frontend/src/Discover.tsx`, `Planner.tsx`, `Insights.tsx`, `backend/app/planning.py`, `services/discovery.py` and `services/plans.py` in that order to follow one interaction across the application.

For more practice, see [50 advanced interview questions](INTERVIEW.md).
