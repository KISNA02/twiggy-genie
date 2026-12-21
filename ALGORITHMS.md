# How Genie makes decisions

A filter has a yes/no answer. A score decides which eligible dish to show first. A planner combines several eligible choices. The commerce service checks the final decision again.

## 1. Catalogue screening and estimated arrival

See [guardrails.py](backend/app/services/guardrails.py), [discovery.py](backend/app/services/discovery.py) and [commerce.py](backend/app/services/commerce.py).

**Inputs.** A current dish, restaurant, profile, cart and requested limits. **Output.** An eligible row or one or more exclusion reasons.

1. The account and cart supply mandatory limits. Intersect diet classes, union allergen exclusions, take the stricter price/time ceilings and intersect spice intervals. Jain requires vegetarian and an explicit Jain flag. Eggetarian admits vegetarian and egg. Nonveg admits all menu classifications.
2. Normalize recognized aliases. For example, groundnut maps to peanut. Check both declared tags and name/egg flags. Missing or unknown tag metadata blocks approval. The system cannot know kitchen cross-contact.
3. Use the profile coordinates or the selected city centre. A straight-line spherical calculation is reproducible with the available coordinates. A route-time API would require additional data.
4. With latitudes φ in radians and longitude difference Δλ, compute

```text
h = sin²(Δφ/2) + cos(φ1) cos(φ2) sin²(Δλ/2)
distance_km = 12742 asin(sqrt(min(1,h)))
eta_minutes = prep_minutes + ceil(60 × distance_km / configured_kmh)
cutoff = arrival_seconds − 60 × buffer_minutes
eligible = now_seconds + 60 × eta_minutes ≤ cutoff
```

Check unrounded distance for travel time. Combined ETA is the largest individual estimate because the model assumes parallel preparation. Neither traffic nor courier batching is available. Applying an Eat Before pick saves its absolute cutoff, so the remaining window shrinks. A 35-minute window with a 5-minute buffer admits a 17-minute estimate near the start. The default 60-second order simulation does not change the estimate.

**Cost.** For N dishes and bounded allergy lists, scanning costs O(N) time and up to O(N) space for stored matches. The geographic calculation is O(1) per row.

## 2. Name search and alternatives

See `norm`, `matches`, `similarity` and `alternatives` in [discovery.py](backend/app/services/discovery.py).

**Inputs.** A short query or a catalogue dish and eligible candidates. **Output.** Matching rows, or labelled suggestions that can be inspected before a change.

```text
normalize case, punctuation and common spellings
accept substrings, or require a match for each query token
for words of at least four characters, allow SequenceMatcher ratio ≥ 0.8
if nothing matched, rank eligible suggestions by normalized name similarity
```

For a known dish, remove the portion suffix, form a set of words and compute binary cosine similarity. If the source has tokens A and the candidate B, the cosine is |A ∩ B| / √(|A| |B|). “Mysore Masala Dosa” and “Masala Dosa” share two words, giving 2 / √6 ≈ 0.816. The two Mysore variants have cosine 1 despite having different prices.

```text
similarity score = 0.48 × cosine + 0.20 × same_cuisine
                 + 0.12 × (1 − absolute_spice_gap / 5)
                 + 0.10 × max(0, 1 − absolute_price_gap / source_price)
                 + 0.10 × preference_match / 100
```

Sort eligible rows by that score. Pick distinct suggestions for name overlap, strictly cheaper, strictly quicker and same cuisine when possible. An ETA advantage is required for the quicker label. Overlap does not guarantee equivalent ingredients.

**Why binary terms?** TF-IDF would weight a word by frequency in a document times a rarity term such as log((1 + document_count)/(1 + documents_with_word)) + 1. These menu names are short, words rarely repeat within a name and many documents differ only by size. The implementation uses binary cosine to avoid giving artificial weight to rare variant names. It does not train a TF-IDF model.

**Cost.** For bounded token lengths and counts, the catalogue scan is O(N), and sorting is O(N log N) time and O(N) space. Individual fuzzy word comparisons can take quadratic time in word length. The application bounds query length and caches repeated comparisons.

## 3. Preference scores and diversity

See `score`, `rank_key`, `distinct` and `browse` in [discovery.py](backend/app/services/discovery.py).

**Inputs.** Eligible candidates, settings, requested features, delivered order counts and feedback. **Output.** A 0–100 match with visible component points. Each feature value is between 0 and 1.

| Feature | Base weight | Value |
|---|---:|---|
| Taste | 25 | Mean of available name and cuisine matches, each 0 or 1 |
| Price | 20 | max(0, 1 − price / per-unit cap). For affordability without a cap use ₹600 as the ranking scale |
| Delivery | 20 | max(0, 1 − ETA / requested minutes). Default scale is 60 minutes |
| Rating | 15 | Dish rating / 5 |
| Spice | 10 | 1 − absolute difference from target / 5 |
| History | 10 | Previously ordered or favourite 1, favourite restaurant 0.75, familiar cuisine 0.55, otherwise 0.25 |

Omit unavailable features. A chosen priority triples its feature weight. Variety inverts familiarity before explicit item feedback. Like, dislike and show less give history values 1, 0 and 0.1. A fresh user sees no history component. Orders affect history only after simulated delivery. Budget per unit for K requested units is floor(total cap / K).

```text
for each applicable component j
    contribution[j] = round(100 × weight[j] × value[j] / sum(weights), 2)
match = round(sum(contribution))
sort by descending match, descending rating, ascending ETA, price and ID
```

For instance, with only a rating of 4.8 and 17-minute ETA, the score is about 82. This measures fit to the selected formula. It cannot predict satisfaction. A hard cap can never be overridden by a good score.

Home takes the first eligible item in each new family. Decide selects an overall match, then minimizes price × (1 + ETA/120) / rating for value, then minimizes ETA. Each later choice prefers an unrepresented family before using another unique ID. A small pool may have only one choice. This improves variety, but the fastest *remaining* option can differ from the absolute fastest when an earlier slot already used it. Craving modes use the explicit keyword and priority table in `MOODS`.

**Cost.** With H historical lines, use O(H + N log N) time and O(H + N) space for history, scores and sorting. Fixed weights are easy to explain. They are subjective and have not been calibrated against human labels.

## 4. Multiple-choice budget optimization and group search

See `fit`, `squad`, `shortlist`, `solve` and `objective` in [plans.py](backend/app/services/plans.py).

**Inputs.** A list of cart lines or members, candidate dishes per line, a total cap B and an optional maximum number R of restaurants. **Output.** One proposed combination for each objective, plus examined and feasible counts. Different objectives can select the same combination.

For decision variables x(i,j) in {0,1}, require Σj x(i,j) = 1 per line i, Σij price(i,j) × quantity(i) × x(i,j) ≤ B and the count of distinct restaurants ≤ R. This is a constrained multiple-choice knapsack problem. Filtering each member’s domain before combination is a constraint satisfaction technique.

For a simple additive objective, exact dynamic programming could use D(i,b) = max over feasible j of D(i−1,b−cost(i,j)) + value(i,j). With L lines and at most K choices, the time is O(LBK) and rolling memory O(B). The real problem also tracks a restaurant set, maximum ETA and multiple objectives. Those extra state dimensions and caps up to ₹1,000,000 motivate bounded search in this implementation.

```text
filter choices against organizer rules, then each member’s own limits
shortlist cheap, fast and high-scoring candidates from each restaurant
start with an empty path
for each line
    extend each retained path by one candidate
    discard paths violating count or restaurant limits
    discard paths if partial cost + cheapest remaining lines exceeds B
    before the last line, retain leading paths per objective
    reserve cheap single-restaurant paths
select the best surviving complete path for each objective
```

Make It Fit keeps quantities and dish class, rejects a higher unit cost, requires a name cosine of at least 0.4 and optionally keeps restaurants fixed. It also includes up to six near-identical variants. A change costs a loss of 1 − cosine + 0.25 × restaurant_changed + 0.12 × absolute_spice_gap. Minimum changes minimizes changed lines, then total loss and cost. Maximum savings minimizes cost, then loss and changes. For total match P, maximum ETA E, restaurant count R and cost C, the balanced utility is P − 0.35E − 7R − 0.018C. Fit also subtracts 32 × total loss. The dosa example preserves one of two lines and saves ₹69.

Squad uses a personal diet intersection, union of allergens, personal price ceiling and excluded name tokens. The five objectives target utility, match sum, cost, restaurant count or combined ETA. Savings compare to each member’s independent best eligible choice, which may violate group constraints. Individual quantities represent assigned items, with no serving guarantees. The equal splitter allocates floor(total / members) rupees and distributes remaining rupees one per member in input order. Custom entries show any unallocated or excess amount.

**Cost.** Let W be the retained width including restaurant reserves, M the number of objectives and K the largest shortlist. Candidate construction takes O(LN) for bounded-size inputs. Extending and copying paths and checking repeated IDs can take O(L²WK) time, plus O(LMWK log W) for selection, with O(LWK) temporary space. The beam target is 180 plus any reserved single-restaurant paths. Pruning and shortlisting can miss the global optimum or even a feasible plan. The interface reports that no plan was found when search fails.

## 5. Spending and reorder checks

See [insights.py](backend/app/services/insights.py) and `reorder` in [plans.py](backend/app/services/plans.py). Calculate each completed order's status first. Include only delivered orders. Group totals by the order's placement date in IST, starting weeks on Monday. Exclude cancellations and still-active orders. For a month with 11 days remaining including today, ₹3,000 − ₹272 leaves ₹2,728, and floor(2728 / 11) gives ₹248 per day. Clamp suggested spending to zero after an overrun.

Reordering loads the caller's original IDs, resolves current prices and checks limits and availability again. Return a proposal only when every line and the combined budget pass. Check again on apply and checkout. This is O(H) time and O(H) space for the current in-memory history aggregation and O(L) work for a single reorder. A prior group cannot be automatically reconstructed as individual food. Start a new group instead.
