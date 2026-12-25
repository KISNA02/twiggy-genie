# AI usage log

## Scope and attribution

On 21 December 2026, OpenAI Codex assisted with the design, implementation, testing, debugging and documentation of this project. An OpenAI image generation tool produced the decorative bowl artwork. No user is represented as having independently authored or reviewed every generated line. The recipient still needs to inspect the implementation and check the competition’s authorship declaration before submission.

## Significant prompts and instructions

| Source | Prompt or concise summary | How it affected the work |
|---|---|---|
| Organizer brief supplied by the user | Build Twiggy Genie with real FastAPI commerce, an official Streamable HTTP MCP server, a React dashboard and all original dataset IDs | Established the stack and the eight-tool contract |
| Safety requirements | Revalidate allergies, diet, budget, location, price and restaurant availability through placement. Require a second confirmation above ₹2,000 | Led to shared checks, persisted snapshots and transaction tests |
| User submission instructions | Use meaningful real commits, protect secrets, test deployment, report genuine evaluation results and explain the project to a beginner | Led to the Git exclusions, private demo credential generator, evaluation report and walkthrough |
| Visual design direction | Create an original illustrated bowl of paneer pulao on a warm background with no text | Produced the decorative landing asset. It does not depict a verified catalogue dish |
| Runtime instructions | Ask an optional food-language model to call search or clarify while treating catalogue text as data | Implemented in `backend/app/agent/providers.py`. No live model was used to produce the recorded results |

## Generated code and review

Codex generated the ORM, import checks, JWT and password handling, guardrails, commerce transactions, MCP registration and transport, client, conversational state, provider adapters, REST routes, UI, testing utilities and deployment files. It reviewed the data shape, source sections, test failures, live tool results and browser screenshots. It read official hosting and provider documentation to prepare the deployment notes. Inspect the Git history for the actual changes. A human security audit has not taken place.

### Changes made while debugging

- Corrected MCP output annotations after the SDK returned text without structured data.
- Ran the local HTTP server and clients together when separate command environments could not share the loopback port.
- Replaced a non-working system Chromium launcher with a separately supplied headless executable for browser verification.
- Made approval timing explicit, tightened default-budget enforcement, targeted named swap items and retested the chat flow.
- Checked that all eight injected catalogue descriptions are absent from returned menus. Excluded the original dataset from version control.

These changes were made through the assistant's workspace tools. Human edits, independent human review and real customer feedback have not been confirmed.

## Evidence and boundaries

- Repeatable seeding verified 120 restaurant IDs, 3,000 dish IDs and 25 dishes per restaurant.
- A clean dependency install passed 38 tests, including provider contract tests with intercepted HTTP calls.
- The official MCP client executed all eight tools. Inspector CLI 2.20.0 listed eight and called `view_cart`.
- A production frontend build and two local disposable Chromium journeys passed. A separate test checked persistent orders after restarting the Python process and observed two successive SSE states.
- All 40 original scenarios ran locally with the rule-based agent. The report records 34 passes, six failures and zero observed constraint violations. See [evaluation evidence](evals/report.md).
- Live Groq or Gemini inference, model charges, model quality, microphone input, Windows execution, container runtime, external assistants, public deployment and sustained uptime have not been verified. Provider contract tests cannot establish live model performance.
- The first development day cannot establish a five-day history. Do not backdate work or create empty commits for appearance.

## 2.0 planning update

Codex inspected repository revision f483549 and the separately supplied catalogue. The product brief informed the feature selection and documentation. The implementation extends the same FastAPI, MCP, SQLite and React code. Codex added planning services, activity summaries, multilingual grammar, UI components, verification scripts and guides. The original 40-case scorer and original system tests remain in place.

An image generation tool produced two 6-by-4 grids of representative Indian food illustrations in a photographic style. CSS selects the relevant tile for each dish family. Catalogue data alone determines prices, availability, ingredients and ratings. No visual is a verified restaurant photograph.

The verification work included a baseline replay, backend and browser checks, the original official SDK path, review of generated screenshots and an additional local benchmark. No paid model requests or real orders were made. The app's optional Groq/Gemini code and the AI assistance used to develop the project are separate. The included metrics come from executions in the labelled deterministic mode. No human study or independent audit was performed.

## Public source review

Codex revised the public setup instructions, documented the passwordless reviewer login, checked feature claims against the recorded tests, and scanned Git history for common secret patterns. The public source excludes the organizer archive and local account data. The Docker verification used a temporary build-time CA mount as documented in [Deployment](DEPLOYMENT.md). The competition authorship declaration requires the entrant’s own assessment.

## 22 December 2026 · Cart editing

The user asked Codex to continue from the latest GitHub version, make one tested improvement, protect private data and report remaining gaps. Codex checked the newer planning changes on `6f138aa`, then traced a wrong removal through chat, MCP and the saved cart.

Codex wrote and reviewed the selection logic in `agent/cart_edits.py`, the dispatch and swap changes in `agent/genie.py`, the shared quantity parser in `agent/language.py`, the regression tests and the Chromium assertions. The first run failed 19 of 20 new cases. Additional checks found that a numbered reply could apply to a changed list and that old suggestion IDs could re-add a removed dish. Codex revised those paths and updated the guides. No independent human review or manual user edits were observed during this work.

The local React build, all 86 tests, eight MCP tools and the desktop, mobile, planning and wallet browser checks passed. The original 40 scenarios ran in demo mode with 34 passes and zero detected constraint violations. The [test notes](TESTING.md#cart-edit-checks-on-22-december-2026) explain what was measured. The parser supports a limited set of single edits. Live model calls, provider quotas, public endpoints and continued hosting remain unverified.

## 22 December 2026 · Render preview preparation

The user requested deployment to Render and chose a free preview. Codex added a private, compressed catalogue input, checked that imports exclude evaluation cases, limited concurrent password requests and bounded demo creation. It reviewed the deployment code, clarified the account reset warning and tested startup with no menu files in the application directory.

The React build and 93 local tests passed with one Pydantic warning. The production process ran on port 10000 with a disposable signing key, the private environment input and an isolated database. The official MCP smoke test and desktop and mobile Chromium checks passed locally. This run used the rule-based provider.

### Disposable signing keys

Codex added and tested a single-worker preview mode that generates a fresh signing key on the server. Automatic review blocked the initial configuration that would have supplied both private menu data and a signing key. The new mode requires no signing key transfer. All 94 tests passed with the same settings warning. Separate local checks exercised demo login, all eight tools and two Chromium sizes without a supplied JWT key. Sessions expire on server restart.

## 22 December 2026 · Live preview

After the user explicitly authorized the private transfer of the two menu tables, Codex configured a free Render Docker service in Singapore. The preview generates its signing key in memory. No paid resources were requested. Codex verified deployment status, HTTPS responses, authenticated SDK calls and two fresh Chromium journeys. The local browser needed the workspace proxy certificate in a temporary trust store. An additional remote replay of organizer cases was blocked by approval review. The existing 40-case evaluation stays labelled as local. See [remote evidence](TESTING.md#render-preview).

## 23 December 2026 · Milder suggestions and failed swaps

The user asked Codex to continue from the current GitHub revision, improve one real issue, test the change and protect all private inputs. The interview question about “make it less spicy” prompted a check of budget, diet and allergen handling during swaps.

OpenAI Codex reproduced seven failures in the first eight tests on `5f6f261`. It wrote and reviewed changes to the agent, typed input schemas, two existing MCP tools, shared guardrails and the commerce transaction. It added `test_swap_safety.py` and updated the guides. During debugging it separated proposed limits from saved limits, added a cart version check and corrected an idli test that expected a budget refusal when no item met the spice filter. No independent human review is claimed.

All 14 new tests and the full 108-test suite passed. The demo evaluation remained at 34/40 with zero detected violations. Codex used the available headless Chromium binary when the system launcher failed and configured a temporary test trust store for the workspace proxy. Both local and remote desktop and mobile flows passed, as did all eight MCP tools. The [verification notes](TESTING.md#swap-safety-checks-on-23-december-2026) distinguish the tested local code from Render revision `208486e`. No new deployment, live model inference or paid resource was used.

## 24 December 2026 · Evaluation coverage

The user asked Codex to continue from the latest GitHub revision, improve one outstanding issue, verify the work and protect private data. OpenAI Codex chose evaluation coverage after finding that the runner read recommendations and skipped the separate list of alternatives.

Codex wrote and reviewed `evals/checks.py`, the replay changes in `evals/run_evals.py` and `backend/tests/test_evaluation.py`. It reproduced missed safety checks by altering isolated test responses and in-memory catalogue copies. It separated exact matches from fallback cards, checked preview details and approval turns, and added comparisons of reported and stored order totals. No changes to the organizer inputs, application behaviour or scoring thresholds were needed. No human review is claimed.

The previous runner failed 18 of the first 19 new checks. All 22 final checks passed in the 130-test suite. The before and after replays each scored 34/40. The revised runner checked 45 alternative cards with zero detected violations. Codex verified the JSON and CSV against each other and compared prior per-case fields. The [test notes](TESTING.md#evaluation-coverage-on-24-december-2026) describe the six unresolved cases and the separate live checks. Both browser sizes and all eight MCP tools passed locally and on the existing Render preview. No model calls, paid provisioning or deployment took place.

## 25 December 2026 · Chat questions and approval

The user asked Codex to continue from the current GitHub source, improve a safety or ambiguity issue and verify it without publishing private inputs. OpenAI Codex checked out `01d96b8` and restored the organizer inputs separately for local testing. It traced the handling of “Confirm?” and “Cancel my order?” through punctuation removal and command dispatch.

Codex wrote and reviewed `action_clarification` in `agent/language.py`, the early return in `agent/genie.py`, the HTTP regression cases and the browser check. It refined the wording rules to keep explicit browsing and tracking available and to require a new preview after an uncertain approval. No independent human review is claimed.

The previous version failed 25 of the initial 26 checks. All 33 final cases passed in the 163-test suite. The local evaluation remained at 34/40. The [verification notes](TESTING.md#chat-approval-on-25-december-2026) distinguish the new local browser check from the standard journeys on the older Render deployment. No live language model, paid resource or new deployment was used.
