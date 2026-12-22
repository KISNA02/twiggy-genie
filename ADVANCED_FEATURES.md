# Feature status

“Verified” means exercised on this computer using the included data and demo mode. The tests do not establish universal safety or provider availability. This project simulates orders. It has no money movement or delivery integration.

| Area | Status | Scope |
|---|---|---|
| Existing commerce and MCP | Implemented and verified | Eight tools, bearer auth, isolation, evaluation tokens, streaming, preview expiry, concurrent checkout, cancellation and high-value confirmation |
| Home and Explore | Implemented and verified | Profile-aware picks, cuisine shortcuts, restaurants, menu search, rating, time and price sort, grid/list display, quantity controls. Art is generated and representative |
| Genie Decide and Explain | Implemented and verified | Optional preferences, score components, unique IDs, best overall, value and fast choices. Exclusion samples are capped at eight |
| Personalization | Implemented and verified | Persistent cuisine and spice targets, favourites, priority weights, delivered orders and item feedback. Learning can be reset |
| Make It Fit | Implemented and verified | User-approved atomic proposals for up to fourteen distinct lines. Quantities stay fixed. Search considers name-related substitutions costing no more per unit |
| Genie Squad | Implemented and verified | Organizer enters two to twelve members. Each gets one dish. Individual diet, allergen and cost checks, shared cap, location from profile, five ranking strategies and three bill splitting modes |
| Eat Before | Implemented and verified | Same-day IST deadline or relative minutes, buffer, ETA and checkout revalidation. Uses existing profile location. No live traffic |
| Alternatives and smart search | Implemented and verified | Name spelling variants, approximate token search, alternatives from a source ID, price and ETA deltas, suggestions when no match exists. Similarity uses binary term cosine |
| Safety guard | Implemented and verified | Current profile and applied cart rules, declared tags, conservative name flags, missing tag rejection. Empty allergen lists cannot exclude cross-contact |
| Comparison | Implemented and verified | Up to four IDs. Best values, price and ETA differences, current profile filters, add and remove controls |
| Wallet and reorder | Implemented and verified | Delivered-only simulated spending, month/week/day targets, charts, history and current quote. A group meal requires planning again |
| Craving mode and Surprise me | Partially implemented | Eleven rule presets and a random unfamiliar result from the Decide shortlist. Unfamiliar dishes elsewhere in the catalogue may be missed |
| Genie activity | Implemented and verified | Actual dispatched MCP calls per account with duration, counts, selected filters and outcomes. A two-second polling view. Local REST actions do not generate fake MCP calls |
| Multilingual and follow-ups | Partially implemented | Selected English, Romanized Hindi and Marathi phrases, previous options, comparison, quantity, swaps, budget changes and tracking. Unrecognized requests can need clarification |
| Natural-language AI integration | Implemented but unverified | Live Groq or Gemini requires configured keys. Intercepted request-shape checks passed. No claims about live performance |
| Database extensions | Implemented and verified | Additive SQLAlchemy tables for taste and meal plans. Original catalogue IDs, carts, users and orders stay in place |
| Optional links for independent group participants | Not implemented | No external sharing or member accounts. The organizer manages the whole plan |
| Docker image | Implemented and verified | Linux container, read-only catalogue and all eight MCP calls. Cloud build needed a temporary CA mount |
| Windows and Compose launchers | Implemented but unverified | Scripts included. Neither target was run |
| Public deployment | Free preview verified | [Render application](https://twiggy-genie-bfqp.onrender.com/) passed desktop and mobile checks and all eight tools. The database is temporary |

## Using the screens

- **Home** accepts chat text. **Explore restaurants** searches for a dish, spelling variation, cuisine, name or ID. The search field filters results. The preferred cuisine selector ranks compatible options. Short queries can return broad matches.
- **Why this dish?** shows how applicable factors contributed to the result. Each feedback action replaces the last signal for that dish. **Compare** stores IDs and recalculates against the current profile and active cart. Discovery-only filters apply on **Add** from that result, while saved IDs alone do not store temporary filters.
- **Plan +** starts a proposal with the current cart and one selection. Further additions can be made inside Make It Fit. **Apply changes to cart** replaces the full cart and invalidates older previews. It does not place an order. The fixed example is a UI input shortcut for Bengaluru. No production ranking code uses fixture IDs.
- **Genie Squad** personal limits apply to assigned dishes. Equal or custom contributions are illustrative and can exceed a member’s item budget, which the screen flags. A negative saving means the constrained option costs more than the independent top picks.
- **Eat Before** uses the server clock for final validation. Reset clears cart-level limits. Change the saved profile separately. The speed setting and simulation clock serve different purposes.
- **Taste profile** lets users clear chat and search history or reset learned preferences separately. Wallet totals continue to use the underlying delivery history.
