# Fifty technical interview questions

## Product and data

1. **Why use Twiggy Genie?** It can explain a meal choice, compare a proposed swap and apply a reviewed combination to the same cart used by a compatible assistant.
2. **What is the main engineering contribution?** A shared ordering layer keeps diet, budget and approval rules consistent across conversation and planning features.
3. **What did the dataset actually provide?** Restaurant coordinates, categories, opening flags, dish attributes and sample intent checks. There are no individual reviews, real orders, route times or kitchen audits.
4. **How did you preserve IDs?** The importer verifies exact ID sets and per-restaurant dish counts before upserting records by original key.
5. **What surprised you about the data?** There are 430 zero-spice records. Treating 1 as the lowest legal search value hid them.
6. **Which availability field is authoritative?** The supplied is_open flag and delivery city govern this simulation. The displayed hours do not drive a real-time kitchen feed.
7. **Where do food images come from?** Two locally bundled, generated image grids represent dish families. The names and prices come from database rows.
8. **How does a cold start work?** A user can specify cuisine, spice and other preferences before any orders. Unavailable score features are omitted.
9. **What can a vegetarian organizer plan?** Every assigned item must be vegetarian, including for members who personally accept meat.
10. **How does the group interface handle shared portions?** It assigns one item per person and avoids estimating how many people a dish feeds.

## Recommendations

11. **What is content-based ranking?** It compares features of the actual dish against the current request and profile.
12. **How is match calculated?** Each applicable value between zero and one contributes its normalized weight times its value, scaled to 100 points.
13. **How does someone prioritize speed?** The delivery weight is tripled, and the weights are normalized again.
14. **What does 82% mean?** It is the score under this formula. It is neither a probability nor evidence of measured satisfaction.
15. **What is the role of order history?** Delivered items and cuisines contribute familiarity. Cancelled and undelivered purchases are ignored.
16. **How does explicit feedback affect ranking?** Like, dislike and show less set the item history component to 1, 0 and 0.1 respectively.
17. **How do you limit repeated recommendations?** Home de-duplicates name families, and Decide prefers a new family at each step.
18. **How does cosine similarity work?** Divide the dot product by the product of vector lengths. For binary word sets this reduces to common words divided by the geometric mean of their sizes.
19. **Why skip TF-IDF here?** Short repeated menu names offer little term-frequency variation. Binary overlap is inexpensive and easy to inspect.
20. **How are typos handled?** Normalize common spellings first, then check substring overlap or token similarity for longer words.
21. **What happens if nothing matches?** Show actual rejection categories and offer a separate search or approved alternative when eligible candidates exist.
22. **Can a cheap dish override an allergy?** No. Price ranking runs after the exclusion checks.
23. **How does Surprise me work?** It samples an unfamiliar choice from a small variety-ranked shortlist in the browser.
24. **Does Craving mode infer emotions?** No. It translates an explicit selection into a documented keyword pattern or ranking priority.
25. **Why might speed and value produce the same suggestion?** Objectives can coincide. Decide uses a different eligible ID for each category if available.

## Optimization

26. **What problem does Make It Fit solve?** Select one replacement or original for each fixed-quantity line under a shared cap.
27. **Why consider dynamic programming?** For additive utility and one capacity, optimal partial solutions can be indexed by line number and rupee budget.
28. **What algorithm actually runs?** A shortlisting stage followed by bounded search, lower-bound pruning and objective-specific retention of partial combinations.
29. **Why bound the search?** A product of candidate lists grows exponentially, and tracking restaurant sets further enlarges the state.
30. **What does the lower bound do?** It sums the cheapest remaining line costs. A partial path whose cost plus this sum already exceeds the cap cannot fit.
31. **Can it guarantee a global optimum?** No. Shortlisting and beam pruning can lose a promising partial solution.
32. **What does minimum changes prioritize?** The number of replaced lines, then similarity loss, then price.
33. **How did the ₹69 result arise?** One ₹341 variant became a ₹272 variant. The other ₹272 item remained in place.
34. **How do group preferences conflict?** Separate candidate sets allow different spice targets while preserving the organizer’s restrictions and each member’s exclusions.
35. **What happens when no plan is found?** The app identifies an empty member domain when possible or suggests changing time, restaurant count or budget.
36. **What is the group savings baseline?** The sum of individual best matches before imposing joint limits. It need not be a feasible group order.
37. **How is an equal bill split rounded?** Allocate the integer quotient first and distribute remaining rupees to the first members.
38. **How is combined ETA calculated?** Take the maximum ETA across the selected lines, assuming parallel preparation.
39. **What is the Haversine formula for?** It estimates great-circle distance from two latitude and longitude pairs. It cannot model road closures.
40. **What prevents a stale suggestion from missing the deadline at checkout?** An absolute buffered cutoff persists on the cart and is rechecked during preview and placement.

## Integration, security and evaluation

41. **How does MCP communicate with commerce?** An official Python SDK handler validates a bearer identity and calls the same service functions as the web API.
42. **Can any assistant connect?** It needs a reachable Streamable HTTP endpoint and support for the Authorization header. An OAuth-only client needs additional integration.
43. **What if a configured provider fails?** Chat reports the failure. It does not silently place an order. Missing configuration selects the labelled demo mode.
44. **How are hallucinated prices prevented?** Models have no pricing or checkout authority. Database records determine all totals.
45. **How do you handle prompt injection?** Restaurant descriptions stay outside model context and tool outputs. Stored content cannot override account restrictions.
46. **What prevents duplicate orders?** A serialized transaction validates the preview and marks it consumed. A unique confirmation reference adds a database constraint.
47. **How is cross-user access blocked?** Authentication supplies the owner ID. Plans, orders, carts, preferences and traces are read for that owner only.
48. **Why exclude cancelled orders from Wallet?** The dashboard tracks completed simulation expenditure. Cancellation should never count as delivered spending.
49. **How do you evaluate optimization?** Compare a fixed input cost with an eligible result, check budgets and source records, count tested paths, and measure request time.
50. **What would improve confidence in the benchmark?** More varied carts, an exhaustive reference on small cases, repeated load tests, live provider checks and genuine human preference labels.
