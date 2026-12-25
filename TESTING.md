# Reproduce the checks

Use Python 3.12, Node.js 24, an activated virtual environment and the organizer JSON files. The README covers startup. All commands below run from the project root. Use a separate database for test runs. Evaluation, browser and benchmark scripts create disposable users and simulated orders. They require ENABLE_EVAL=true and a running server except for pytest, which starts its own temporary instance.

```sh
python -m pytest -q backend/tests
python -m scripts.smoke_test --order
python -m evals.run_evals
python -m evals.advanced
python -m pip install playwright==1.66.1
python -m playwright install chromium
python -m scripts.browser_test
python -m scripts.planning_browser
python -m scripts.wallet_browser
```

All scripts except pytest accept `--url http://127.0.0.1:3000` for a non-default port. Set CHROMIUM_PATH to an existing Chromium binary if needed. Set UI_CHECK_DIR to a private directory for screenshots. Do not publish captures from personal accounts. The recorded local run used the system Chromium and production React assets. Python and npm dependencies were installed in local project directories.

| Check | Observed |
|---|---|
| Original checkout | 38 existing tests passed |
| Planning update | 58 tests passed before the cart edit changes |
| Cart edit update | 86 tests passed, including 28 new cases |
| Hosted startup preparation | 93 tests passed including 7 deployment cases. One Pydantic settings warning about the lifespan annotation appeared. Production mode on port 10000 passed the eight-tool smoke test and both browser sizes using only the private runtime menu |
| Disposable preview | 94 tests passed including key rotation and rejection of a missing production key. A local preview-mode launch with an empty JWT setting passed all eight tools and both standard browser flows |
| SDK client | Anonymous and malformed tokens denied. Eight tools discovered and called successfully |
| Standard browser flow | Signup and login on desktop, demo identity on mobile, request to remove a missing dish, cart quantity change, confirmation, tracking, cancellation and menu search passed at 1340 and 390 pixels |
| Planning browser flow | Decide, explanations, favourites, comparison, alternatives, deadline, Squad, bill split, optimizer, cart application, preview, activity, wallet and preferences passed at 1400, 820 and 390 pixels |
| Delivered spending | Browser waited for simulated delivery, checked a ₹272 transaction, chart, ₹2,728 remaining and a read-only reorder review |
| Original messages | 34 of 40 passed with zero detected rule violations. Six failures are listed in PROJECT_AUDIT.md |
| Additional benchmark | 18 discovery requests, four optimized proposals, three group sessions and two reorder checks. See INNOVATION_REPORT.md |

## Cart edit checks on 22 December 2026

Run `python -m pytest -q backend/tests/test_cart_edits.py` to isolate the 28 new cases. The tests create disposable accounts and send real streaming chat requests. For unclear requests they compare the complete cart before and after, including its version, restrictions and total. They also inspect every tool start and check that no order or preview appeared. Valid edits check the selected dish ID, quantity, invalidation of an older preview and budget enforcement.

On revision `6f138aa`, 19 of the first 20 new cases failed. The previous code removed idli from a dosa and idli cart when asked to remove pizza. A second round exposed a stale numbered choice after another client edited the cart. All 28 cases now pass. A successful quantity change or swap still needs approval before placement.

The unchanged project evaluation script replayed all 40 messages against a local demo server with a separate SQLite database. It recorded 34 passes, zero detected constraint violations, 3.10 mean calls and 0.266 mean seconds. Cases 5, 6, 15, 20, 29 and 34 still failed. Every per-case value except elapsed time matched the archived results. The new regression cases are separate from the organizer score. Neither live model inference nor public reachability was tested.

## Swap safety checks on 23 December 2026

Run `python -m pytest -q backend/tests/test_swap_safety.py`. On `5f6f261`, seven of the first eight checks failed. Browsing milder options changed a spicy cart, “make that less spicy” could keep conflicting spice limits, and an unavailable or unaffordable replacement could change the budget or filters. The existing budget increase check passed.

All 14 final cases passed. The tests compare the full cart across failed requests and check the version, new limits, existing exclusions and previous confirmation after a successful swap. They also cover comparisons, changed carts, direct MCP inputs and the case where a second spicy dish prevents a mild swap. The idli test expects `no_match` because the existing spice minimum filters out the candidates before price is checked. A separate ₹1 case reaches the budget check.

The full Python 3.12 suite passed 108 tests with one existing Pydantic warning about the lifespan annotation. Ruff passed on the six changed Python files. A separate preview-mode instance with a fresh SQLite file passed the eight-tool SDK flow and the desktop and mobile checks using headless Chromium 158.

The unchanged local evaluation runner replayed all 40 cases in demo mode. It recorded 34 passes, zero detected constraint violations, a mean of 3.10 calls and 0.276 seconds per case. Cases 5, 6, 15, 20, 29 and 34 still failed. All per-case fields except elapsed time matched the archived JSON. The 14 new cases are separate from that score. No live model or remote organizer evaluation ran.

## Evaluation coverage on 24 December 2026

Run `python -m pytest -q backend/tests/test_evaluation.py` to test the runner itself. The tests use disposable accounts and a temporary database. They change selected responses or in-memory copies of catalogue facts to simulate defects. The original files stay untouched.

The previous runner at `00cb498` failed 18 of the first 19 new tests. It skipped the last card of a deliberately unsafe alternative list and could send “Yes, confirm” after a preview with a different quantity. The normal two-approval path passed. Further tests covered inconsistent labels, a simultaneous refusal and preview, and an incorrect order total. All 22 final checks passed.

| Check | Evidence |
|---|---|
| Local setup | Python 3.12, demo provider, one worker, fresh SQLite database and original private inputs |
| Full suite | 130 passed. One existing Pydantic settings warning concerns the lifespan annotation. Ruff checks passed on all three changed Python files |
| Before and after | Both replays scored 34/40. The 40 case records match on all previous fields except elapsed time. The updated run averaged 3.10 tool calls and 0.329 seconds per case |
| Fallback choices | 45 cards across 15 requests. Eleven cases allowed a refusal or a safe alternative. Four still failed their original requests. Two further failures had no alternative |
| Checkout | 17 simulated orders matched their approved carts. The high-value scenario in the original set still failed to produce a qualifying preview. A separate test exercised a successful two-approval order |
| Runtime | The eight-tool SDK test and both Chromium flows passed locally. The model-required command stopped in demo mode as expected |

The JSON and CSV store the count in `alternatives` for each case. The total counts appearances, so a dish displayed twice counts twice. The runner compares records with the supplied catalogue and uses the application's allergen vocabulary. It cannot verify ingredients beyond that evidence. The measured zero violations apply only to the checks run.

## Chat approval on 25 December 2026

Run `python -m pytest -q backend/tests/test_chat_consent.py`. On `01d96b8`, 25 of the initial 26 checks failed. A question could approve a pending simulated order, cancel an active one, or change a budget. Some other failures indicated a missing clarification. Rejections and either-or requests could also reach dish selection.

The 33 final cases verify the cart, budget, order state and approval flow. They cover both stages above ₹2,000, several question marks, ellipses, negations, conflicting choices, stale suggestions, explicit commands and browsing. An uncertain approval ends the chat preview. A clear new preview and approval still work. The rule uses words and punctuation, so unsupported wording and a transcript that omits uncertainty remain limitations.

- The full Python 3.12 suite passed 163 tests with one existing Pydantic lifespan warning. Ruff formatting and the E4, E7, E9, F and I checks passed on the four changed Python files. The broader lint run also reported two existing broad exception handlers in `genie.py`.
- The production React build and local eight-tool SDK round trip passed. The extended browser test passed in fresh 390 and 1340 pixel Chromium contexts. It checks that “Confirm?” hides the approval button, that a new preview restores it and that the original checkout and cancellation flow still works.
- A separate local demo replay scored 34/40 with no detected violations across the implemented checks. It verified 17 simulated orders and 45 fallback cards. Cases 5, 6, 15, 20, 29 and 34 remain unresolved. All per-case fields except elapsed time matched the [24 December report](evals/report.md). The mean was 3.10 calls and 0.474 seconds per case while the full suite was also running. The model-required command stopped in demo mode.

## Evaluation files

The runner writes its latest output over report.md, results.csv and results.json inside evals. The saved baseline.json was produced on the original revision in the same environment. Archive reports before re-running. The advanced runner writes advanced.json and expects demo mode. A model run requires explicit provider configuration. `--require-ai` on the original runner stops if no model is configured.

Relevant negative tests cover closed restaurants, missing metadata, unavailable items, allergen aliases, stale profile and price, deadlines, duplicate approval, concurrent application, cross-user plan access, group conflicts, cancelled spending, a disallowed reorder and a missing exact dish. Browser tests check horizontal overflow of the main panel. Voice recognition, assistive technology and real provider latency have not been measured.

The [deployment notes](DEPLOYMENT.md) describe the separate production-mode Docker test and the temporary certificate mount used for this environment. Running the image with a private read-only catalogue passed the complete SDK smoke test.

## Render preview

On 22 December 2026, Render marked [revision 208486e](https://github.com/KISNA02/twiggy-genie/commit/208486e33e80a701848e11e8088fe4f47cab94b1) live. These checks ran over public HTTPS against [Twiggy Genie](https://twiggy-genie-bfqp.onrender.com/) in demo mode.

| Remote check | Observed result |
|---|---|
| Website and health | HTTP 200. The service reported ready with 120 restaurants, 3,000 dishes and evaluation enabled |
| Access controls | Anonymous profile and MCP requests returned 401. Invalid bearer credentials on MCP returned 401. A direct request for the raw dish file returned 404 |
| Evaluation token and MCP | A POST with a disposable test profile issued a token. The official Python SDK discovered and exercised all eight tools including preview, simulated placement, tracking and cancellation |
| Browser | Fresh non-persistent Chromium contexts passed at 390 and 1340 pixels. The checks included mobile demo entry, desktop signup and login, a missing-item clarification, quantity change, preview, explicit confirmation, tracking, cancellation and menu search |

For the remote checks, the test clients used the workspace HTTPS proxy with certificate verification. Chromium used a temporary trust store for the workspace proxy. Browser timeouts were increased to accommodate network latency. No proxy settings were added to the deployed service.

On 23 December 2026 the same deployed revision passed a repeat of the public home and readiness requests, anonymous profile denial, both MCP authorization checks, disposable token issuance and the eight-tool order and cancellation flow. Fresh, non-persistent mobile and desktop Chromium contexts also passed. The test machine used a temporary browser trust store for its HTTPS proxy. The Render log query returned no error entries during the checks. The metrics query returned no request or latency samples, so these checks establish individual successes only.

On 24 December 2026, Render still reported `208486e` live on the free plan. The home page and readiness check returned 200. Anonymous profile requests and unauthenticated or invalid MCP requests returned 401. A disposable token unlocked all eight tools and a simulated order through cancellation. The 390 and 1340 pixel Chromium journeys passed in separate fresh contexts. One readiness request took about 26 seconds. The Render query found no error entries during the checks and returned no HTTP traffic or latency samples. Remaining workspace allowances were unavailable.

On 25 December 2026 the public readiness URL first returned 502. A retry took about 26 seconds and returned 200 in demo mode. The home page, readiness, anonymous profile denial, missing and invalid MCP token checks, disposable evaluation token, and all eight SDK calls passed. The original desktop and mobile browser journeys passed on the live service. These checks used the same proxy and browser trust setup as the previous day. Render returned no error log entries or HTTP latency samples for the check window, so the cause of the initial 502 is unconfirmed.

Automatic deployment is off. Render still served `208486e`. The 23 December swap changes and the 25 December consent checks have only been verified locally. The new browser check requires the updated app. Remaining build minutes, bandwidth and account spending limits were unavailable. A manual redeployment resets the free service's temporary SQLite data and sessions.

The 34/40 result is a local evaluation. No remote organizer score is reported. These checks do not establish durability or future uptime.
