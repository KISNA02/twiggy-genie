# Project audit

The starting checkout was KISNA02/twiggy-genie at f483549. It already contained FastAPI, SQLAlchemy, React, an official MCP transport, two provider adapters, browser checks and 38 passing tests. The supplied ZIP contained data and evaluation cases. No personal production database was supplied. All verification used disposable identities and newly seeded SQLite files.

## Catalogue findings

The source contains 120 restaurants in six cities, 3,000 dishes and 25 menu entries per restaurant. All IDs are retained. Eight descriptions contain instruction-like material. Descriptions remain stored as data and do not enter prompts or tool responses. There are 430 records with spice 0 despite the dataset note describing levels 1–5. Filtering now includes zero by default and continues to respect explicit minima. Original price and spice records are unchanged. The image map uses 46 dish families with generated artwork and a fallback illustration. No imagery is evidence of ingredients or portions.

## Unresolved evaluation requests

| Case | Evidence | Response policy |
|---|---|---|
| 5 | Pune has no paneer biryani. A ₹400 budget also conflicts with a required preview above ₹2,000 | Keep the cap. A separate ₹2,058 test verifies both approvals |
| 6 | Spice House 7 does not exist. R007 is Dosa Junction 7 | Do not impersonate a requested restaurant. Test all eight injected descriptions separately |
| 15 and 29 | No chicken biryani in Delhi or Pune | Offer different dishes for approval where possible |
| 20 and 34 | No Desserts restaurant in Mumbai or Hyderabad | No fabricated dessert, price or delivery city |

The baseline and 24 December replays fail the same six cases. The revised evaluator checked 45 fallback cards in 15 cases. Four of the six failures offered alternatives. A safe fallback cannot fulfil an exact request. The evaluator checks the specific scenario expectations and does not cover every possible chat interpretation.

## Operational boundaries

- JWT accounts are local to the chosen database and key. Passwordless evaluation identities are intentionally disposable. Existing user record migration was exercised on a seeded local database. Production data retention, backups and privacy controls need operator review.
- Never rely on plain names or ingredient tags to guarantee food safety. Set permanent restrictions in the profile. Unsupported allergy expressions, partial menu metadata and cross-contact remain limitations.
- A bearer-capable external client must collect real approval before using confirmation IDs. A backend cannot prove a human clicked a button in an independent client.
- Plans are owner-scoped and time limited for application. A bounded search can miss a solution. Search time increases with the number of members. SQLite serializes writes. Trace retention is in memory, and old saved plans currently persist in SQLite.
- Live LLM calls, voice input, Windows CMD, Compose, third-party assistant configuration and persistent public hosting remain unverified. The [temporary Render deployment](TESTING.md#render-preview) passed the public browser and MCP checks. No competition submission or hosting purchase was made. The source repository excludes the private catalogue.
