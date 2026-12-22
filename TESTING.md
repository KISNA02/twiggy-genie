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

The 34/40 result is a local evaluation. No remote organizer score is reported. These checks do not establish durability or future uptime.
