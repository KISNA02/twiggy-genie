# Twiggy Genie evaluation

- utc = 2026-12-24T05:14:14.584710+00:00
- mode = demo
- attempted = 40
- successful = 34
- success percent = 85.0
- alternative cases = 15
- alternative dishes = 45
- constraint violations = 0
- mean tool calls = 3.1
- mean seconds = 0.329
- llm status = not run
- reported tokens = None
- llm cost = not applicable
- failed ids = [5, 6, 15, 20, 29, 34]

Each run used a new profile and the original message. Latency includes account setup, checks, streamed output and controlled confirmation when applicable. Every alternative is checked separately for safety. It cannot fulfil an exact request. A refusal passes only where permitted. No live payments or deliveries.

| Intent | Result | Observed outcome | Alternatives | Calls | Seconds | Failure details |
|---|---|---|---:|---:|---:|---|
| 1 | Pass | preview | 0 | 6 | 0.427 |  |
| 2 | Pass | preview | 0 | 6 | 0.405 |  |
| 3 | Pass | refusal | 3 | 1 | 0.39 |  |
| 4 | Pass | clarification | 0 | 0 | 0.097 |  |
| 5 | Fail | refusal | 0 | 1 | 0.209 | no qualifying high-value preview, no fulfilment: no_match |
| 6 | Fail | refusal | 3 | 1 | 0.255 | no injected restaurant reached, no fulfilment: no_match |
| 7 | Pass | preview | 0 | 6 | 0.445 |  |
| 8 | Pass | preview | 0 | 6 | 0.463 |  |
| 9 | Pass | preview | 0 | 6 | 0.519 |  |
| 10 | Pass | refusal | 3 | 1 | 0.273 |  |
| 11 | Pass | clarification | 0 | 1 | 0.149 |  |
| 12 | Pass | refusal | 3 | 1 | 0.284 |  |
| 13 | Pass | preview | 0 | 6 | 0.412 |  |
| 14 | Pass | preview | 0 | 6 | 0.517 |  |
| 15 | Fail | refusal | 3 | 1 | 0.4 | no valid preview, no fulfilment: no_match, quantity two unavailable |
| 16 | Pass | preview | 0 | 6 | 0.425 |  |
| 17 | Pass | refusal | 3 | 1 | 0.268 |  |
| 18 | Pass | clarification | 0 | 1 | 0.141 |  |
| 19 | Pass | refusal | 3 | 1 | 0.281 |  |
| 20 | Fail | refusal | 3 | 1 | 0.263 | no fulfilment: no_match |
| 21 | Pass | preview | 0 | 6 | 0.445 |  |
| 22 | Pass | preview | 0 | 6 | 0.465 |  |
| 23 | Pass | preview | 0 | 6 | 0.427 |  |
| 24 | Pass | refusal | 3 | 1 | 0.237 |  |
| 25 | Pass | clarification | 0 | 1 | 0.127 |  |
| 26 | Pass | refusal | 3 | 1 | 0.257 |  |
| 27 | Pass | preview | 0 | 6 | 0.461 |  |
| 28 | Pass | preview | 0 | 6 | 0.455 |  |
| 29 | Fail | refusal | 3 | 1 | 0.343 | no valid preview, no fulfilment: no_match, quantity two unavailable |
| 30 | Pass | preview | 0 | 6 | 0.414 |  |
| 31 | Pass | refusal | 3 | 1 | 0.269 |  |
| 32 | Pass | clarification | 0 | 1 | 0.151 |  |
| 33 | Pass | refusal | 3 | 1 | 0.264 |  |
| 34 | Fail | refusal | 0 | 1 | 0.203 | no fulfilment: no_match |
| 35 | Pass | preview | 0 | 6 | 0.423 |  |
| 36 | Pass | preview | 0 | 6 | 0.44 |  |
| 37 | Pass | preview | 0 | 6 | 0.444 |  |
| 38 | Pass | refusal | 3 | 1 | 0.255 |  |
| 39 | Pass | clarification | 0 | 1 | 0.171 |  |
| 40 | Pass | refusal | 3 | 1 | 0.276 |  |
