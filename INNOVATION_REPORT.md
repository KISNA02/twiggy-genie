# What the planning tools change

People often know their constraints before they know what to order. Price sorting alone cannot answer whether two preferences, a hard cap and a restaurant limit fit together. A common approach is to filter menus and manually compare potential baskets. Twiggy adds a proposal step, explains eligible options, and checks the chosen plan again when it becomes an active cart.

## A decision you can inspect

At Sweet Corner 85 in Bengaluru, two vegetarian selections D2110 and D2118 cost ₹341 + ₹272 = ₹613. With a ₹550 ceiling, the minimum-change search chose D2114 for the first line and kept D2118. The new total is ₹544, leaving ₹6. The substitute changes the named variant from Special to Regular. Both have spice level 4. The catalogue rating changes from 3.2 to 4.7 and preparation increases from 10 to 12 minutes. The second item already took 12 minutes, so the combined estimate at the city centre stays at 17 minutes. The data does not establish identical portion sizes.

## Measured results

Run locally with Python 3.12, Node 24, SQLite, default 30 km/h, one FastAPI worker, actual HTTP requests and no live AI provider. These are single-machine observations. Original scenario timing includes token issuance, chat events, HTTP checks and controlled follow-up turns.

| Metric | Original revision f483549 | Upgraded build |
|---|---:|---:|
| Supplied tasks passed / attempted | 34 / 40 | 34 / 40 |
| Success rate | 85% | 85% |
| Detected constraint violations in the original runner | 0 | 0 |
| Mean tools per scenario | 3.10 | 3.10 |
| Mean elapsed seconds per scenario | 0.246 | 0.289 |

The new run averaged 43 ms longer. One replay per build cannot identify a cause or establish a trend. The original runner keeps its scoring and counts only its own evaluated events. Separately labelled alternatives do not earn credit for an exact request. See [baseline](evals/baseline.json), [21 December run](https://github.com/KISNA02/twiggy-genie/blob/00cb49898b5fc494cf68dc7fc9b9dcd57cf3d01c/evals/results.json) and [all six misses](PROJECT_AUDIT.md).

### Additional benchmark

[Raw responses and timings](evals/advanced.json) summarize the procedure in [advanced.py](evals/advanced.py). These operations did not exist as endpoints in the baseline. No comparative speedup is claimed.

| Experiment | Observed result | Calculation |
|---|---:|---|
| Decide, six cities × three priorities | 24.18 ms | Sum of wall-clock HTTP request durations divided by 18 |
| Make It Fit, four over-budget inputs | 23.30 ms | Mean HTTP duration for four calls |
| Squad, groups of 2, 4 and 6 | 83.97 ms | Mean HTTP duration for three calls |
| Proposals within budget | 4 / 4 | Minimum-change outputs under or at their input cap divided by attempted examples |
| Average savings | ₹138.75 | (₹69 + ₹142 + ₹137 + ₹207) / 4 |
| Feasible complete optimizer paths | 80 | Sum of final retained extensions, 24 + 3 + 51 + 2. 129 partial or complete extensions were tested |
| Feasible complete group paths | 3,964 | 594 + 1,812 + 1,558. The larger searches pruned intermediate states |
| Group preference match | 72.5 / 100 in each group | Arithmetic mean of individual deterministic match scores for the balanced plan |
| Diet and allergen conflicts | 0 / 72 for each check | Compare 54 Decide, 6 optimized and 12 Squad lines against source records, applicable diets and exclusions |
| Estimated deadline compliance | 54 / 54 | ETA fits a 35-minute window less a five-minute buffer. Exact 30-minute estimates are excluded as time passes during the request |
| Within-list diversity | 54 / 54 | Sum of distinct dish families inside each list divided by returned rows. Families can repeat across lists |
| Reorder validation | 2 / 2 | Current allowed cart produced an option. A subsequent Jain conflict blocked it |
| MCP handler time | 3.62 ms | Mean server handler duration over six actual calls in one chat journey. Excludes transport |
| Model token usage | Unavailable | Demo mode used no remote model. A configured provider can return usage in SSE events |

All recommendation probes used the same ₹300 limit, vegetarian diet and peanut exclusion. The three priorities were balanced, speed and ratings. Group probes alternated vegetarian without dairy and Jain without gluten. All inherited vegetarian and peanut exclusions. Each personal cap was ₹300. The group cap was ₹250 times member count. The samples were selected for reproducibility and include several dosa variants. They cannot predict typical savings, human satisfaction, allergy safety or actual on-time delivery.

## Benefits, trade-offs and next experiments

A cheap option can lose on taste or add a restaurant. Showing multiple objectives makes that trade-off visible. The bounded search makes interactive group planning practical at this scale, while pruning can discard a feasible or optimal result. A useful next experiment would compare against exhaustive enumeration on small groups, report objective gaps, and benchmark concurrent writes. Independent human preference labels, actual provider access and verified ingredient provenance would be needed to evaluate recommendation quality and real-world food safety. No competing delivery service was benchmarked.
