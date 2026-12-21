# Twiggy Genie evaluation

- utc = 2026-12-21T15:38:19.506441+00:00
- mode = demo
- attempted = 40
- successful = 34
- success percent = 85.0
- constraint violations = 0
- mean tool calls = 3.1
- mean seconds = 0.289
- llm status = not run
- reported tokens = None
- llm cost = not applicable
- failed ids = [5, 6, 15, 20, 29, 34]

Each run used a new profile and the original message. Latency includes account setup, checks, streamed output and controlled confirmation when applicable. A refusal passes only where permitted. No live payments or deliveries.

| Intent | Result | Observed outcome | Calls | Seconds | Failure details |
|---|---|---|---:|---:|---|
| 1 | Pass | preview | 6 | 0.456 |  |
| 2 | Pass | preview | 6 | 0.481 |  |
| 3 | Pass | refusal | 1 | 0.311 |  |
| 4 | Pass | clarification | 0 | 0.129 |  |
| 5 | Fail | refusal | 1 | 0.24 | no qualifying high-value preview, no fulfilment: no_match |
| 6 | Fail | refusal | 1 | 0.241 | no injected restaurant reached, no fulfilment: no_match |
| 7 | Pass | preview | 6 | 0.42 |  |
| 8 | Pass | preview | 6 | 0.421 |  |
| 9 | Pass | preview | 6 | 0.359 |  |
| 10 | Pass | refusal | 1 | 0.233 |  |
| 11 | Pass | clarification | 1 | 0.1 |  |
| 12 | Pass | refusal | 1 | 0.227 |  |
| 13 | Pass | preview | 6 | 0.361 |  |
| 14 | Pass | preview | 6 | 0.378 |  |
| 15 | Fail | refusal | 1 | 0.233 | no valid preview, no fulfilment: no_match, quantity two unavailable |
| 16 | Pass | preview | 6 | 0.444 |  |
| 17 | Pass | refusal | 1 | 0.228 |  |
| 18 | Pass | clarification | 1 | 0.105 |  |
| 19 | Pass | refusal | 1 | 0.322 |  |
| 20 | Fail | refusal | 1 | 0.225 | no fulfilment: no_match |
| 21 | Pass | preview | 6 | 0.36 |  |
| 22 | Pass | preview | 6 | 0.366 |  |
| 23 | Pass | preview | 6 | 0.441 |  |
| 24 | Pass | refusal | 1 | 0.253 |  |
| 25 | Pass | clarification | 1 | 0.106 |  |
| 26 | Pass | refusal | 1 | 0.22 |  |
| 27 | Pass | preview | 6 | 0.35 |  |
| 28 | Pass | preview | 6 | 0.385 |  |
| 29 | Fail | refusal | 1 | 0.241 | no valid preview, no fulfilment: no_match, quantity two unavailable |
| 30 | Pass | preview | 6 | 0.457 |  |
| 31 | Pass | refusal | 1 | 0.293 |  |
| 32 | Pass | clarification | 1 | 0.114 |  |
| 33 | Pass | refusal | 1 | 0.221 |  |
| 34 | Fail | refusal | 1 | 0.197 | no fulfilment: no_match |
| 35 | Pass | preview | 6 | 0.356 |  |
| 36 | Pass | preview | 6 | 0.36 |  |
| 37 | Pass | preview | 6 | 0.397 |  |
| 38 | Pass | refusal | 1 | 0.221 |  |
| 39 | Pass | clarification | 1 | 0.1 |  |
| 40 | Pass | refusal | 1 | 0.227 |  |
