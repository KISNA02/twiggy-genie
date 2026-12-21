# Three-minute demonstration

Start a fresh **Try a demo** session in Bengaluru. Keep the evaluation report open in a second tab. Use a local server with evaluation enabled and AI_PROVIDER=demo. Every order is simulated. If an action needs more time, shorten the spoken explanation and let the application finish.

| Time | Action | Suggested words |
|---|---|---|
| 0:00–0:20 | Point to the choices on Home | “Two friends want dinner under ₹550. One wants spicy food, the other wants mild food. We need prices, eligibility and a way to review a change before accepting it.” |
| 0:20–0:42 | Type “Show vegetarian dosas under ₹550”. Expand the tool trace, then open Genie activity → Technical view | “This run uses rule-based language parsing. The chat calls an actual MCP server. The trace records search and cart checks. The same eight tools are available to compatible assistants.” |
| 0:42–1:05 | Open Genie Decide, set minimum spice 4, exclude peanut and submit. Open Why this dish? | “The profile and exclusions filter the menu first. Then ranking uses applicable factors like rating, budget and delivery time. This score explains relative fit. It cannot guarantee taste or allergy safety.” |
| 1:05–1:36 | Make It Fit → Try the dosa example → Find combinations | “The proposed dishes cost ₹613. Changing the spicy Special to Regular keeps spice at four. The mild dosa stays. The new price is ₹544. We save ₹69 and have ₹6 left. The estimate stays at 17 minutes because both dishes can be prepared in parallel.” |
| 1:36–2:02 | Leave the proposal unapplied. In Genie Squad, enter ₹550, set one member Jain and the other vegetarian, then Plan for 2. Toggle Equal | “Each person gets individual checks within the organizer’s limits. We can compare cost, match, restaurant count and arrival time. This split is just arithmetic.” |
| 2:02–2:36 | Return to Make It Fit, reload the dosa example and apply. Preview order, confirm, then open My orders | “Applying a proposal replaces the cart. Only confirmation places the order. A changed price, profile, deadline or cart invalidates checkout. An order above ₹2,000 needs a second approval. Tracking here is accelerated.” |
| 2:36–3:00 | Show evals/report.md and INNOVATION_REPORT.md | “The supplied runner passed 34 of 40 cases. Six exact requests cannot be fulfilled with the supplied records and limits. We found zero violations in the checks. The additional benchmark checked 54 deadline-filtered recommendations. These are local observations.” |

For a live exclusion example, set a budget of ₹1 in Decide and open the exclusion list. For a second-approval demonstration in a separate fresh profile, request six units of D0001 at ₹343 each. The total is ₹2,058. Never reuse a prior confirmation.
