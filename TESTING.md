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
| Updated service | 58 tests passed, including the original suite |
| SDK client | Anonymous and malformed tokens denied. Eight tools discovered and called successfully |
| Standard browser flow | Signup and login on desktop, demo identity on mobile, cart quantity change, confirmation, tracking, cancellation and menu search passed at 1340 and 390 pixels |
| Planning browser flow | Decide, explanations, favourites, comparison, alternatives, deadline, Squad, bill split, optimizer, cart application, preview, activity, wallet and preferences passed at 1400, 820 and 390 pixels |
| Delivered spending | Browser waited for simulated delivery, checked a ₹272 transaction, chart, ₹2,728 remaining and a read-only reorder review |
| Original messages | 34 of 40 passed with zero detected rule violations. Six failures are listed in PROJECT_AUDIT.md |
| Additional benchmark | 18 discovery requests, four optimized proposals, three group sessions and two reorder checks. See INNOVATION_REPORT.md |

The runner writes its latest output over report.md, results.csv and results.json inside evals. The saved baseline.json was produced on the original revision in the same environment. Archive reports before re-running. The advanced runner writes advanced.json and expects demo mode. A model run requires explicit provider configuration. `--require-ai` on the original runner stops if no model is configured.

Relevant negative tests cover closed restaurants, missing metadata, unavailable items, allergen aliases, stale profile and price, deadlines, duplicate approval, concurrent application, cross-user plan access, group conflicts, cancelled spending, a disallowed reorder and a missing exact dish. Browser tests check horizontal overflow of the main panel. Voice recognition, assistive technology and real provider latency have not been measured.

The [deployment notes](DEPLOYMENT.md) describe the separate production-mode Docker test and the temporary certificate mount used for this environment. Running the image with a private read-only catalogue passed the complete SDK smoke test.
