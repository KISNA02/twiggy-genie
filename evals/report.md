# Twiggy Genie evaluation

- utc = 2026-12-21T13:16:14.368262+00:00
- mode = demo
- attempted = 40
- successful = 34
- success percent = 85.0
- constraint violations = 0
- mean tool calls = 3.1
- mean seconds = 0.27
- llm status = not run
- reported tokens = None
- llm cost = not applicable
- failed ids = [5, 6, 15, 20, 29, 34]

Each run used a new profile and the original message. Latency includes account setup, checks, streamed output and controlled confirmation when applicable. A refusal passes only where permitted. No live payments or deliveries.

| Intent | Result | Observed outcome | Calls | Seconds | Failure details |
|---|---|---|---:|---:|---|
| 1 | Pass | preview | 6 | 0.455 |  |
| 2 | Pass | preview | 6 | 0.418 |  |
| 3 | Pass | refusal | 1 | 0.19 |  |
| 4 | Pass | clarification | 0 | 0.149 |  |
| 5 | Fail | refusal | 1 | 0.193 | no qualifying high-value preview, no fulfilment: no_match |
| 6 | Fail | refusal | 1 | 0.212 | no injected restaurant reached, no fulfilment: no_match |
| 7 | Pass | preview | 6 | 0.522 |  |
| 8 | Pass | preview | 6 | 0.378 |  |
| 9 | Pass | preview | 6 | 0.393 |  |
| 10 | Pass | refusal | 1 | 0.17 |  |
| 11 | Pass | clarification | 1 | 0.104 |  |
| 12 | Pass | refusal | 1 | 0.24 |  |
| 13 | Pass | preview | 6 | 0.393 |  |
| 14 | Pass | preview | 6 | 0.387 |  |
| 15 | Fail | refusal | 1 | 0.185 | no valid preview, no fulfilment: no_match, quantity two unavailable |
| 16 | Pass | preview | 6 | 0.456 |  |
| 17 | Pass | refusal | 1 | 0.161 |  |
| 18 | Pass | clarification | 1 | 0.109 |  |
| 19 | Pass | refusal | 1 | 0.163 |  |
| 20 | Fail | refusal | 1 | 0.248 | no fulfilment: no_match |
| 21 | Pass | preview | 6 | 0.379 |  |
| 22 | Pass | preview | 6 | 0.374 |  |
| 23 | Pass | preview | 6 | 0.372 |  |
| 24 | Pass | refusal | 1 | 0.156 |  |
| 25 | Pass | clarification | 1 | 0.203 |  |
| 26 | Pass | refusal | 1 | 0.156 |  |
| 27 | Pass | preview | 6 | 0.432 |  |
| 28 | Pass | preview | 6 | 0.382 |  |
| 29 | Fail | refusal | 1 | 0.16 | no valid preview, no fulfilment: no_match, quantity two unavailable |
| 30 | Pass | preview | 6 | 0.388 |  |
| 31 | Pass | refusal | 1 | 0.171 |  |
| 32 | Pass | clarification | 1 | 0.112 |  |
| 33 | Pass | refusal | 1 | 0.171 |  |
| 34 | Fail | refusal | 1 | 0.173 | no fulfilment: no_match |
| 35 | Pass | preview | 6 | 0.442 |  |
| 36 | Pass | preview | 6 | 0.384 |  |
| 37 | Pass | preview | 6 | 0.385 |  |
| 38 | Pass | refusal | 1 | 0.176 |  |
| 39 | Pass | clarification | 1 | 0.107 |  |
| 40 | Pass | refusal | 1 | 0.17 |  |
