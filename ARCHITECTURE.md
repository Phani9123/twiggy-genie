# Twiggy Genie — Architecture

## Components and trust boundaries

```mermaid
flowchart TD
    U[Browser: React Genie] -->|HTTPS, bearer| P[Nginx public endpoint]
    X[External MCP client] -->|HTTPS, bearer, Streamable HTTP| P
    P -->|/api and /health| A[FastAPI Commerce + chat]
    P -->|/mcp| M[FastMCP server]
    A --> G[Agent orchestrator]
    G -->|function calls| L[Gemini]
    G -->|official MCP client, user bearer| M
    M -->|auth validates /api/profile and REST operations| A
    A --> S[Commerce service: deterministic guards]
    S --> DB[(PostgreSQL)]
    A --> DB
    P -->|/| F[React compiled assets]
```

A single container keeps Commerce and MCP on distinct loopback ports (8002 and
8001) and exposes one public PORT through Nginx. No separate models run locally.
Local development can run each service independently; deployment builds React in
a Node stage, then serves compiled assets in a Python/Nginx stage. PostgreSQL is
external in production, preserving data across free service restarts.

## Data model

```mermaid
erDiagram
    USER ||--o| ACCOUNT : registers
    USER ||--o{ AUTH_TOKEN : authenticates
    USER ||--o{ CART_ITEM : owns
    RESTAURANT ||--o{ DISH : serves
    DISH ||--o{ CART_ITEM : references
    USER ||--o{ ORDER_PREVIEW : confirms
    USER ||--o{ ORDER : places
```

| Table | Fields/constraints |
|---|---|
| restaurants | Original catalogue ID; city, cuisine, location, rating, open flag; description never supplied to LLM tools |
| dishes | Original dish ID; restaurant FK; veg type, Jain flag, allergens JSON, spice, price, prep minutes, rating |
| users | UUID, diet, allergens, city, budget, optional coordinates |
| accounts | Normalized email PK, unique user FK, salted PBKDF2-SHA256 password hash, delivery address |
| auth_tokens | SHA-256 opaque token hash PK, user FK, created timestamp, 7-day expiration enforced in auth |
| cart_items | User FK, dish FK, quantity, unique (user,dish) |
| order_previews | Hashed confirmation ID PK, user FK, cart fingerprint, total, expiry and used flag |
| orders | UUID, user FK, item/price snapshot JSON, total, lifecycle status, timestamp |

The eval token endpoint creates a fresh isolated user, not a shared account.
Signup creates User and Account atomically; login creates a new token; logout
revokes it and invalidates unused previews. No plain passwords or tokens are
persisted. Password verification uses constant-time comparison of derived keys.
Profile data is authorized by the token rather than user-supplied IDs. Email
ownership verification, rate limiting and password recovery would be needed for
a real consumer service.

## Commerce and guardrails

1. Search filters open restaurants in profile city and dishes satisfying the
   user diet and allergen list. Query/cuisine, price, rating, ETA and spice
   constraints further narrow results. Delivery estimate is prep time plus
   Haversine distance x 1.3 road factor at 25 km/h; uses supplied coordinates
   or the city centre. Search batches dishes across matched restaurants.
2. Cart modification obtains a per-user PostgreSQL row lock. Increasing a
   quantity requires eligible item, open restaurant, correct city and
   aggregate total at or below the profile budget. Any cart modification
   invalidates unused previews.
3. Preview revalidates all items and budget and asks for separate acknowledgement
   for totals above INR 2,000. A valid preview creates a 5-minute random ID
   hashed in the database, bound to user's cart contents and total.
4. Placement rejects unconfirmed, unknown, expired, wrong-user, used or
   changed-cart previews. The same row lock serializes mutations; place creates
   order, consumes preview and empties cart in one transaction. External clients
   explicitly provide confirmed=true after user consent. Genie handles the
   consent turn in application code and does not expose placement to the LLM.
5. Order tracking advances according to elapsed time: PLACED, ACCEPTED,
   PREPARING, OUT_FOR_DELIVERY, DELIVERED; cancellation allowed before PREPARING.
   Time-based simulation computes state on read rather than a permanent worker.

## Agent and streaming

Gemini receives a server-owned profile, bounded conversation history and a
limited set of function declarations. Every commerce tool invocation uses the
official MCP client; backend is the authority for eligibility. Data describing
restaurants/menu is untrusted; descriptions are excluded entirely and no tool
can alter the profile. The agent asks when essential intent is ambiguous,
recommends on discovery requests and previews before confirmation. Prompt
updates based on baseline failures require an actual rerun before claiming
improvement.

```mermaid
sequenceDiagram
    participant U as User
    participant G as Genie
    participant M as MCP
    participant C as Commerce API
    U->>G: Natural-language request
    G->>M: Search and menu
    M->>C: Authorized catalogue query
    C-->>M: Filtered eligible dishes
    G->>M: Add + preview
    M->>C: Guard + create preview
    C-->>G: Cart and expiring confirmation ID
    G-->>U: Show cart, price and ETA (ID hidden)
    U->>G: Yes
    G->>M: place_order(confirmation_id, confirmed=true)
    M->>C: Consume valid preview atomically
    C-->>U: Order result via Genie
```

NDJSON chat stream emits start, tool_start, tool_result, heartbeat and final/error
events. Browser applies successful cart results immediately and final result on
completion. Streaming proxy buffering is disabled. Order status UI polls,
so it does not claim server-pushed tracking.

## Trade-offs

- Single container = one public URL and fewer free instance hours, but one
  failure boundary and no horizontal scaling. Each service retains its own
  process and the supervisor tears down the container if a child exits.
- PostgreSQL row locks are simple and safe for small concurrency. An external
  database adds network latency; batching catalogue queries reduces this.
- Time-based order simulation avoids background workers, but statuses update
  on read, not continuously persisted.
- In-memory agent session fits a demo; cart/orders/account persist externally,
  conversation state is lost after reboot. Preview IDs expire and remain
  validated in the database rather than trusted from memory.
- Typed MCP schemas use nullable payload fields to represent structured errors;
  successful API results carry specific structured fields. No exact
  third-party food-delivery artwork or live payment integration.
- Free hosting and Gemini quotas cannot guarantee availability/latency.
  No paid resources or keep-alive workaround are required.
- Evaluations separate hard checks against catalogue and subjective review.
  The official 25-case baseline is 80%, with 5 failures including unavailable
  catalogue items. It is not an assertion of perfect safety or all hidden
  tests passing.
