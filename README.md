# Twiggy Genie

Natural-language food ordering over Model Context Protocol (MCP), with a React
chat interface, a deterministic commerce service and Gemini tool calling.
Built for India AI Open Round 2, AI Engineer (Build). All orders are simulated;
there are no real payments, couriers or restaurants contacted.

## Live demo

- Website: https://twiggy-genie-04al.onrender.com
- MCP: https://twiggy-genie-04al.onrender.com/mcp
- Health: https://twiggy-genie-04al.onrender.com/health

## Dataset

The supplied catalogue has 120 restaurants and 3,000 dishes in Bengaluru,
Mumbai, Delhi, Hyderabad, Chennai and Pune. Original IDs are preserved.
The seed files are in `data/dataset/twiggy_genie_v1/`.
Restaurant descriptions are stored but deliberately excluded from search and
menu tool payloads; the server treats catalogue content as data, not instructions.

## Quick start (Windows PowerShell)

Prerequisites: Git, Python 3.12, Node 24, Docker Desktop, and a Gemini API key.
Use an unbilled API project if your budget is zero.

From repository root:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
notepad .env
```

Set a **local-only** database password in both POSTGRES_PASSWORD and
DATABASE_URL, and your Gemini key/model in .env. Never commit .env. The example
uses port 5433 to avoid conflict with local PostgreSQL. If you already have a
working .env, keep it. Then:

```powershell
docker compose up -d db
python -m backend.seed
```

Seed is idempotent: it creates missing tables and inserts catalogue rows without
deleting existing users, carts or orders. Running it after the account-table
addition creates that table in existing development databases.

Run these processes in separate terminals:

```powershell
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8002
```

```powershell
python -m uvicorn mcp_server.server:app --host 127.0.0.1 --port 8001
```

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173 . API health: http://127.0.0.1:8002/health .
Use local NO_PROXY=localhost,127.0.0.1,::1 if your system proxy interferes.

### Test account / demo

Click **Try demo**, choose Bengaluru, vegetarian, peanut allergy, budget INR 500;
a fresh isolated user/token is created. No login/password required for demo.
For persistent account testing, click **Sign up**, use an unused test email
(e.g. demo-unique@example.test), an eight-or-more-character test password and a
non-real sample delivery address, then sign out and log back in with the same
credentials. No shared hard-coded credentials are shipped or needed.
Registered users retain cart/profile across sign-ins. Optional coordinates
improve ETA; absent coordinates use the city's centre.

### Running the whole app with Docker

Keep .env with the existing local credentials (this override constructs the
internal connection URL, so local credentials must be URL-safe).
From the repository root:

```powershell
docker compose -f docker-compose.yml -f deployment/docker-compose.app.yml up -d --build
docker compose -f docker-compose.yml -f deployment/docker-compose.app.yml logs -f app
```

Open http://127.0.0.1:8080 . The container seeds the same database and exposes
/health, /api, /mcp and the compiled React frontend on one port. Do not use
`down -v` unless you intentionally want to erase your local database.

## Public deployment (Render + Neon)

1. Create an unbilled Neon free PostgreSQL project. Copy its connection string.
   Convert `postgresql://` to `postgresql+psycopg://` for SQLAlchemy,
   keeping credentials, host, database and SSL query parameters. If Neon
   supplies a pooled URL, use the direct connection URL for this small app
   where possible. Do not publish either connection string.
2. Create a public GitHub repo and push the tested code, without secrets.
3. Render: New Web Service, connect the GitHub repository, choose Docker,
   root directory blank, Dockerfile ./Dockerfile, Free instance. Set health
   check path /health. Use the provided render.yaml if using a Blueprint, and
   review the plan before creating anything.
4. Set DATABASE_URL, GEMINI_API_KEY and GEMINI_MODEL in Render's environment.
   PORT defaults to 10000. Internal API_BASE_URL/MCP_BASE_URL are set by
   deployment/start.sh. No credential is bundled into the frontend.
5. Deploy. The container runs the seed, starts Commerce and MCP as separate
   local processes, and starts Nginx on PORT. Browser requests are same-origin.
6. Verify the actual public URL in a private window; try a demo order, signup,
   login, tracking and rejection. Run the MCP smoke test against the public URL.

Free hosting can cold-start, suspend on limits or restart. Neon also scales to
zero. There is no always-on SLA; the demo requires network and free-tier model
quota. Keep the public service and database active through the competition's
January 31 availability deadline; do not add a paid plan or payment method if
you require zero cost. The public deployment has passed health, authentication and MCP smoke tests.

## Required evaluator authentication

Create a fresh user with a profile:
```powershell
$base = "http://127.0.0.1:8002"
$profile = @{diet="veg"; allergens=@("peanut"); city="Bengaluru"; budget=500} | ConvertTo-Json
$session = Invoke-RestMethod -Uri "$base/api/eval/token" -Method Post -ContentType "application/json" -Body $profile
```
The response is `{"token":"..."}`. Use it as `Authorization: Bearer <token>`
in an MCP client. Do not log or commit the token. For production, replace $base
with your real deployed HTTPS URL.

### MCP Inspector

In a separate terminal, run `npx @modelcontextprotocol/inspector` (uses npm
download, not Gemini). Select Streamable HTTP, enter local
http://127.0.0.1:8001/mcp or public https://twiggy-genie-04al.onrender.com/mcp,
and configure the Bearer token in the client's authentication/custom headers.
Connect, list tools, and call search_restaurants or get_menu. Never paste a
live token into public screenshots. Alternatively run `python -m
mcp_server.smoke_test`: it uses the official MCP Python client and checks the
eight tool names, typed schemas, bearer rejection, cart, budget and checkout.

Required tools:

| Tool | Key inputs | Output |
|---|---|---|
| search_restaurants | cuisine, query, max_price, min_rating, max_eta, min_spice, veg_only, limit | compatible restaurants and dishes |
| get_menu | restaurant_id | compatible dishes |
| add_to_cart | dish_id, quantity, operation (add/set/remove) | cart |
| view_cart | none | cart |
| preview_order | acknowledge_high_total (false by default) | preview incl. confirmation_id when eligible, cart/total/expiry |
| place_order | confirmation_id; confirmed=true after explicit user consent; acknowledge_high_total if applicable | order |
| track_order | order_id | simulated order |
| cancel_order | order_id | order or rejection |

MCP returns typed structured content with a success flag and optional error.
The confirmation ID is a random, user/cart-bound, expiring one-time capability.
Genie never exposes it in chat or tool traces. External clients must only use
the ID after showing the preview and obtaining explicit confirmation, and must
set confirmed=true. The REST place endpoint additionally accepts the old
confirmation_token spelling to ease migration; the public MCP contract uses
confirmation_id.

## Tests

```powershell
python -m pytest evals/test_validators.py mcp_server/contract_test.py -q
python -m backend.app.api.auth_test
python -m mcp_server.smoke_test
python -m backend.app.agent.smoke_test
python -m backend.app.agent.integration_test
python -m backend.app.agent.stream_test
```

The first three commands require no Gemini calls (the auth and MCP smoke
tests require the services/database running); agent smoke/integration/stream
tests consume free-tier quota. MCP/API URL environment variables can target a
public deployment, including `MCP_BASE_URL=https://twiggy-genie-04al.onrender.com/mcp`.
Frontend: `cd frontend; npm run build`.

## Evaluation results (baseline commit 4c8d90a, 25 official intents)

| Metric | Result |
|---|---:|
| Completed | 25/25 |
| Passed (3 automatic, 17 manual) | 20 |
| Failed | 5 |
| Strict task success | 80% |
| Observed cart/order constraint violations | 0/25 |
| API errors | 0 |
| Mean tool calls | 4.72 |
| Mean latency | 33.05 s |
| Reported tokens | 279,862 |
| Estimated cost | USD 0, operator-attested unbilled tier; not invoice-verified |

See [evaluation methodology](evals/README.md), [summary](evals/results/summary.md),
[case decisions](evals/results/report-reviewed.csv) and [baseline notes](evals/results/BASELINE.md).
The baseline was run locally using the real Gemini â†’ MCP â†’ Commerce pipeline.
Manual judgments were AI-assisted, checked against the provided dataset and tool
traces. Reproduce a new run with the official intents. Raw traces remain local
to avoid publishing private data; saved aggregate results are from the baseline,
not a claim that the deployment patch has been reevaluated. Preserve baseline
reports before running a new evaluation.

## Feature status

| Feature | Status |
|---|---|
| M1 | Bearer isolation and demo profiles verified locally in baseline; signup/login/logout/registered address added in deployment patch, live authentication tests passed. |
| M2 | Catalogue, search, cart, ETA, lifecycle, closed-restaurant restrictions implemented and baseline smoke-tested. |
| M3 | Eight MCP tools, remote Streamable HTTP and confirmation checks baseline smoke-tested; canonical confirmation_id and typed outputs added, offline schema test passed. Public MCP client verification passed. |
| M4 | Multi-turn Gemini agent and explicit approval; 25 baseline intents executed. Prompt improvements not yet reevaluated. |
| M5 | Server diet/allergen/budget checks, high-value acknowledgement, immutable preview and untrusted description omission. Baseline observed zero cart/order violations. |
| M6 | Reproducible runner and honest 25-case baseline, with case-level review. |
| G1 | Streaming tool events and final response over NDJSON, live cart. |
| G2/G3 | Persistent preference learning and true server-pushed order lifecycle not implemented; UI polls order status. |
| Bonus | Hinglish supported in prompting/confirmation phrases; not separately benchmarked. Voice/group ordering/weather not implemented. |
| Engineering | Docker packaging and README/ARCHITECTURE supplied; local full-container and public deployment verification passed. |

## AI usage log

- AI tools assisted planning, architecture, code scaffolding, feature
  implementations, troubleshooting and test/evaluation scripts.
- Operator ran the local database, services, smoke/integration tests, frontend
  builds and official evaluation runner; actual Git commits record progress.
- AI assisted review of the 19 subjective cases against the original dataset,
  identified five total failures and prepared the deployment/auth/MCP patch.
- Author should run the new tests, inspect the patch and understand the data
  flow, confirmation checks, limitations and trade-offs before submission.
- No fabricated test runs, scores, hosted URL or backdated commits.

## Limitations

Simulated menu data cannot guarantee absence of undeclared allergens or cross
contact; recommendations refer to listed allergens only. ETA is approximate
straight-line distance adjusted to road distance plus preparation, not live
traffic. Profiles use stored coordinates or city-centre fallback, not a real
address geocoder. Chat history and pending agent state are in memory and can
reset on restarts; accounts, carts and orders are persisted. Email verification,
password reset, advanced rate limiting and distributed chat state are outside
this prototype. A public free-tier demo can hit quota/cold-start limits.

See [ARCHITECTURE.md](ARCHITECTURE.md).

