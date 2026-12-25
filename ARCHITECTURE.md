# System architecture

A single Python service owns the database and the rules. User actions reach it through REST or through MCP. Both paths validate the authenticated identity and use the same Python service functions. React displays server totals. The optional language model can propose a search or request clarification. It cannot send arbitrary write operations.

## Components

```mermaid
flowchart TD
  Web["Browser"] -->|JSON and SSE| API["FastAPI"]
  API --> Auth["Bearer verification"]
  Auth --> Agent["Genie turn controller"]
  Agent -->|Food text and filters| AI["Optional Groq or Gemini"]
  AI -->|Typed function choice| Agent
  Agent --> Client["Official Python MCP client"]
  Client -->|Loopback HTTP| Transport["Authenticated /mcp"]
  Ext["External client"] -->|HTTPS| Transport
  Transport --> Tools["FastMCP tools"]
  Auth --> Commerce["Commerce functions"]
  Tools --> Commerce
  Commerce --> Safety["Diet, allergy, budget and ETA"]
  Commerce --> Data["SQLAlchemy transaction"]
  Data --> SQLite[("SQLite on disk")]
  Seed["Private data importer"] --> SQLite
```

### Request and streaming flow

1. React stores a short-lived bearer token in the tab’s session storage. A page refresh loads the latest conversation, cart and owned orders. Logout clears tab state. Tokens are not revoked before expiry.
2. A POST to `/api/chat` opens a fetch stream. The event generator holds a queue of tool starts, completions, errors, summaries, approvals and answer fragments. Text is emitted in small pieces after the server composes the answer. This is application SSE, separate from provider token streaming.
3. The agent opens a fresh official MCP client session per turn with the same bearer header. Its loopback origin uses a configured port, never an arbitrary request host. External assistants call exactly the same MCP transport over HTTPS.
4. The MCP ASGI wrapper verifies each request and attaches the subject to its private request scope. FastAPI starts and stops the SDK session manager in its lifespan handler. Stateless HTTP uses JSON responses. Initialization and tool negotiation are handled by the SDK.
5. Each registered tool receives typed inputs and reads the caller identity from context. It opens one database transaction. Domain errors roll back before becoming structured failures. Bad schemas may be rejected earlier by the SDK.
6. Order SSE sends changes only. A listener recomputes the timeline once a second until delivery or cancellation. The UI also shows tracking events in chat. An order does not depend on the listener being present.

## Data model

```mermaid
erDiagram
  USERS ||--|| CARTS : owns
  USERS ||--|| CONVERSATIONS : has
  USERS ||--o{ ORDERS : places
  USERS ||--o{ CONFIRMATIONS : authorizes
  CARTS ||--o{ CONFIRMATIONS : snapshots
  CONFIRMATIONS ||--o| ORDERS : consumed_by
  RESTAURANTS ||--|{ DISHES : offers
  USERS {
    string id PK
    string email UK
    string password_hash
    string diet
    json allergens
    int budget
    int revision
  }
  CARTS {
    string id PK
    string user_id FK
    json items
    json restrictions
    int request_budget
    int version
  }
  CONVERSATIONS {
    string user_id PK,FK
    json state
    json history
  }
  CONFIRMATIONS {
    string id PK
    string user_id FK
    string cart_id FK
    int version
    json snapshot
    int total
    float created
    float expires
    boolean consumed
    boolean invalidated
  }
  ORDERS {
    string id PK
    string user_id FK
    string confirmation_id FK,UK
    json summary
    string address
    float created
    float cancelled
    json schedule
  }
  RESTAURANTS {
    string id PK
    string city
    string cuisine
    boolean is_open
    float lat
    float lng
  }
  DISHES {
    string id PK
    string restaurant_id FK
    string veg_type
    boolean jain_friendly
    json allergens
    int price
    int prep_minutes
  }
```

The figure lists key columns. `models.py` is authoritative. Restaurants and dishes preserve every original JSON field. A user's delivery address, city and optional coordinate pair are stored with the profile. Evaluation accounts have no password login. Cart items are a JSON map from original dish IDs to quantities, resolved against the current catalogue on every read. This logical reference is checked by the service. A snapshot freezes the selected lines and prices in the order. The unique confirmation reference prevents two orders from referencing the same approval. All timestamps use Unix seconds internally and UTC ISO strings in the API.

Conversation state records filters, quantity, suggested dish and pending confirmation when relevant. Durable active safety limits and the current cart share the cart row. The conversation retains the last 30 messages. The provider receives only the current food request and earlier filters. The service does not send the JWT, confirmation ID, address profile or restaurant descriptions to the provider.

## Agent decision flow

```mermaid
flowchart TD
  Start["Receive one authenticated turn"] --> Unclear{"Uncertain or negated action?"}
  Unclear -->|Yes| Clarify
  Unclear -->|No| Yes{"Exact approval phrase?"}
  Yes -->|Yes| Pending{"Displayed preview pending?"}
  Pending -->|No| Ask["Ask for a preview"]
  Pending -->|Yes| High{"Above threshold and first approval?"}
  High -->|Yes| Again["Display total and wait again"]
  High -->|No| Place["Call place_order and revalidate"]
  Yes -->|No| Command{"Request type?"}
  Command -->|Cart edit| CommandTool["Read cart through MCP"]
  CommandTool --> Target{"One clear and current target?"}
  Target -->|No| Clarify
  Target -->|Remove| Remove["Remove by ID and report"]
  Target -->|Quantity| Edit
  Target -->|Swap| Parse
  Command -->|Cart view or tracking| Read["Read through MCP"]
  Command -->|Food request| Parse["Extract constraints and search filters"]
  Parse --> Need{"Enough information?"}
  Need -->|No| Clarify["Ask one question"]
  Need -->|Yes| SearchTool["Call search_restaurants"]
  SearchTool --> Found{"Matching choice within budget?"}
  Found -->|No| Refuse["Explain conflict and ask for changes"]
  Found -->|Yes| Intent{"Discovery only?"}
  Intent -->|Yes| Choices["Show options"]
  Intent -->|No| Edit["Update cart through MCP"]
  Edit --> Preview["View cart, preview and wait"]
```

Before matching a command, `Turn.run` takes the pending preview out of the conversation state and passes the original message to `action_clarification`. A question mark can change “confirm” into a question even when the normalized command text is identical. When the wording is uncertain, the agent drops stale options, emits a clarification and returns before a model request or MCP tool call. The user must obtain a new preview to continue checkout. This also applies between high-value approvals. External MCP clients still collect their own consent.

The model has two registered choices in the provider request, `search_restaurants` and `clarify`. Local checks validate keys, intersect constraints and apply exact dish matches when possible. Model output does not directly authorize an order. The agent bounds its actions to eight MCP tool calls per turn. The browser can separately request direct commerce operations, including resetting the cart. A per-user striped lock serializes turns in this single-process design.

Cart positions are one-based and refer to the order returned by `view_cart`. Only a unique whole-word phrase or a valid position selects a line. A pronoun requires a single cart line. After showing a numbered list, the conversation remembers its version for the next turn. A changed version triggers a fresh list before an edit. The cart read and the MCP write are separate requests. This check catches intervening changes between turns, while the final checkout transaction still revalidates the full snapshot.

### Chat swaps and milder suggestions

A chat swap uses the source ID, quantity and version from one `view_cart` response. `proposed_budget` checks the requested cap without writing it. When asked for less spice, `search_restaurants` works on a copy of the cart rules, drops only their spice minimum and caps spice at 2 or the existing lower maximum. `combine` retains diet, allergens, time limits and group assignments. A suggestion can be compared before any cart change.

For a selected dish, `add_to_cart` accepts an optional typed `selection`. Within the SQLite writer transaction, `commerce.edit` checks the version, merges the proposed limits with the current ones, verifies the budget and changes the lines. Validation covers every remaining item. A failure rolls back the budget, rules, items, version and preview invalidation together. A successful swap advances the version once. Older clients can still use the original arguments. The version guard applies when the caller supplies `selection`.

A chat message other than approval ends the pending chat confirmation even on a failed swap. This is separate from the database version check on an independently issued preview.

## Confirmation sequence

```mermaid
sequenceDiagram
  participant U as User
  participant G as Genie
  participant M as MCP
  participant D as Database
  G->>M: view_cart then preview_order
  M->>D: Check owner, limits and current prices
  D-->>M: Store random single-use preview
  M-->>G: Summary, expiry and private ID
  G-->>U: Show lines, total and destination
  U->>G: Explicit approval
  opt Total above INR 2000
    G-->>U: Show total again
    U->>G: Second explicit approval
  end
  G->>M: place_order with ID and acknowledgement
  M->>D: BEGIN IMMEDIATE and re-read state
  alt Current and eligible
    D->>D: Consume, insert order, reset cart and commit
    D-->>M: One order ID
    M-->>G: Confirmed result
    G-->>U: Order ID and simulated ETA
  else Invalid, stale, unsafe or already consumed
    D->>D: Roll back
    M-->>G: Structured error
    G-->>U: Explain next step
  end
```

A request received before the server finishes the preview text cannot approve that preview. The first high-value approval records a separate pending stage. A later unrelated turn discards the pending conversational approval. The service independently rejects an expired ID, profile revision change, changed item lines, closed restaurant, changed total or missing second acknowledgement. A five-minute lifetime is the default. An external client must show the human both prompts when required. Possession of an API token and a preview cannot prove a human actually saw an external UI.

### Authentication, authorization and guardrails

- Signup stores an Argon2 hash. JWT verification fixes HS256, checks the issuer, subject, issue time and expiry, and derives access from the signed subject. Credentials never appear in URL query strings. Protected order reads verify ownership, including event streams and cancellation.
- The evaluation endpoint is deliberately public only when enabled. It accepts validated profile fields and always creates a new identity. It cannot recover someone else's data. A public deployment still needs rate limits, monitoring, storage cleanup and a provider spending limit.
- Jain requires a vegetarian dish with an explicit Jain flag. Veg allows vegetarian only. Eggetarian also allows egg. Nonveg accepts all three diet categories. Profile restrictions and active filters intersect. Unknown allergy metadata fails closed. Empty tags do not establish cross-contact safety.
- The service normalizes supported names and checks obvious conflicting words such as paneer and prawn. A restaurant description is imported for fidelity but never included in tool results or system prompts. All suggestions are grounded in catalogue records.
- The total is the sum of original integer prices times quantity, with no fees. Default budget applies until a specific cart limit is set. Lower limits stick. An increase needs an explicit change such as `change budget to 700`. Profile edits invalidate all previews. Reset removes cart-level filters and preserves the profile.

### ETA and simulation

Approximate city-centre fallbacks used for testing are listed below, in decimal degrees. They are fixed project assumptions and do not identify a person's location.

| City | Latitude | Longitude |
|---|---:|---:|
| Bengaluru | 12.9716 | 77.5946 |
| Mumbai | 19.0760 | 72.8777 |
| Delhi | 28.6139 | 77.2090 |
| Hyderabad | 17.3850 | 78.4867 |
| Chennai | 13.0827 | 80.2707 |
| Pune | 18.5204 | 73.8567 |

The Haversine estimate uses a 6,371 km Earth radius. Travel minutes equal the ceiling of distance times 60 divided by configured km/h. A line's ETA adds preparation minutes. Each restaurant prepares quantities and dishes in parallel. Multiple restaurants dispatch independently under one logical order. The final ETA is the slowest line. There is no traffic feed, queue estimate or driver assignment.

The simulator stores each order's offsets with its creation timestamp. PLACED starts at zero, ACCEPTED at five seconds, PREPARING at 15, OUT_FOR_DELIVERY at 35 and DELIVERED at 60 by default. Only the first two stages can be cancelled. Cancellation freezes the earlier timeline and appends CANCELLED. The demo clock is independent of food ETA.

## Deployment and trade-offs

```mermaid
flowchart TD
  Git["Public source only"] --> Build["Docker build"]
  Build --> Container["Single FastAPI process"]
  Private["Private menu input"] --> Seed["Startup verification"]
  Seed --> Volume[("SQLite database")]
  Container --> Volume
  Proxy["HTTPS reverse proxy"] --> Container
  Web["Browser and MCP clients"] --> Proxy
  Container -->|Optional HTTPS| Provider["Model provider"]
```

The local single-process app and a Docker container were tested. The container used a read-only catalogue mount and passed the eight-tool SDK check. On 22 December, a Docker service in Render Singapore passed the same SDK tests over public HTTPS. The image contains compiled assets and Python sources. The preview seeds SQLite from the private runtime catalogue, and its single worker generates a fresh JWT signing key at launch. Its temporary database can reset. Durable hosting still requires persistent storage and a stable secret. A second replica would need shared storage, distributed turn coordination and a database with appropriate transaction semantics.

SQLite keeps installation simple. A writer lock serializes writes across users and can limit throughput. JSON snapshots avoid historical price drift but complicate reporting. Short-lived stateless MCP sessions simplify bearer isolation and add handshakes. The grammar is predictable and limited. A real provider broadens interpretation and introduces latency, quota, privacy and failure risks. Production hardening should add rate limiting, storage retention, tested migrations, external monitoring, backup recovery and stronger browser token protection.


## Planning and checkout in 2.0

```mermaid
flowchart LR
  Web[React] -->|JWT| Planner[FastAPI planning routes]
  Web --> Chat[Streaming chat]
  Chat --> SDK[MCP client]
  SDK --> MCP[8 tools]
  External[Compatible assistant] --> MCP
  MCP --> Commerce
  Planner --> Discovery[Filter and rank]
  Planner --> Plans[Search and proposals]
  Plans --> DB[(SQLite)]
  Discovery --> Rules[Profile and cart rules]
  Plans --> Rules
  Planner -->|Apply approved plan| Commerce
  Commerce --> Rules
  Commerce --> DB
  MCP --> Trace[Per-user in-memory activity]
```

The external tool surface stays at eight. Extra operations run under `/api` with the same bearer dependency. Browser discovery and group planning call Python services directly. The **Genie activity** screen shows only dispatched MCP handlers, including external calls, in this worker. Each user has up to 80 events. The cache evicts old users at 1,000 entries. The handler timer covers validation inside the handler and its database transaction. Chat separately measures the client call. Request text, authentication data, confirmation IDs and addresses are omitted. The two-second polling dashboard loses events on restart.

### Additive migration

```mermaid
erDiagram
  USERS ||--o| TASTE : owns
  USERS ||--o{ MEAL_PLANS : proposes
  USERS ||--|| CARTS : edits
  USERS ||--o{ ORDERS : places
  TASTE {
    string user_id PK,FK
    json settings
    json signals
  }
  MEAL_PLANS {
    string id PK
    string user_id FK
    float created
    integer version
    string kind
    json payload
  }
```

- `taste` stores one lazily created row per account. Settings include cuisine, spice target, ranking priority and spending targets. Signals include favourite dish and restaurant IDs, four comparison slots, item feedback, eight recent queries, twenty recent views, thirty recent recommendation IDs and a learning cutoff. Reset clears feedback and sets the cutoff. Clearing chat and discovery history leaves orders, saved plans and favourites intact.
- `meal_plans` has an indexed owner and an indexed creation timestamp. Payload holds the group session, private member inputs when applicable, proposed rows, budget, constraints and options. The most recent eight are listed. Apply expires after 900 seconds, while read access persists. There is no automated deletion job. There is no public sharing token. The saved cart version must match. A checked proposal never authorizes an order.
- Existing JSON columns store deadline rules and per-dish member restrictions for a Squad cart. Assignment quantities are fixed. Removing a whole line is allowed. Replan after a reset to change the group. The public cart summary omits member data. Catalogue references inside JSON are logical and resolved by current ID at the service boundary.
- On startup, SQLAlchemy creates missing tables with `create_all`. To migrate an existing offline database explicitly, back it up with SQLite’s backup API and run `python -m scripts.migrate` in the configured environment. It creates only missing planning tables. To roll back, restore the backup together with the previous source so that old code never handles a new restricted cart. The importer updates restaurant and dish rows by original ID.

| Route under /api | Effect |
|---|---|
| POST /discover | Home, menu, Decide, alternatives, comparison and favourite modes. Absolute arrival uses Unix seconds. Returns explanations, counts and sample exclusions |
| POST /pick | Combine filters with cart restrictions, then use commerce edit in the same transaction |
| GET or PUT /taste | Owned settings and learned summary, or a full replacement of settings only |
| POST /signals | Update favourites, feedback and comparison, or reset memory |
| GET /wallet | Read simulated delivered spending by placement date in IST |
| GET /activity | Read recent sanitized MCP executions |
| POST /plans/fit or /plans/squad | Compute proposals, save on success, return a plan ID |
| GET /plans/{plan_id} | Inspect an owned historical proposal |
| POST /orders/{oid}/reorder | Calculate current prices, exclusions and ETA for an owned order |
| POST /plans/{plan_id}/apply | Require approval and a zero-based option. Check version, budget, prices and safety, then atomically replace the cart |

For active placements, `commerce.summary` checks current delivery estimates and each Squad member's rules on the selected dish. A preview binds current prices, rules, profile and quantities. A placement validates them again even when the preview itself has time left. SQLite serializes writers with BEGIN IMMEDIATE. Discovery that records history and plan computation also hold this lock, which limits parallel throughput.
