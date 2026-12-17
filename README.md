<div align="center">

# ◈ QueryLens

### See the plan. Understand the cost. Find the next improvement.

A focused PostgreSQL query analysis workspace for developers who want to understand what their database is doing.

[![Tests](https://github.com/mohammadrezanamjoo/QueryLens/actions/workflows/test.yml/badge.svg)](https://github.com/mohammadrezanamjoo/QueryLens/actions/workflows/test.yml)
![Version](https://img.shields.io/badge/version-0.1.0-247c65)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16%20tested-4169E1)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)
![React](https://img.shields.io/badge/React-19-149ECA)
![Stage](https://img.shields.io/badge/stage-local%20MVP-64748b)

[Quick start](#quick-start) · [Screenshots](#screenshots) · [How it works](#how-it-works) · [Documentation](#documentation) · [Roadmap](#roadmap)

</div>

![QueryLens analyzer showing a sample PostgreSQL execution plan and a recommendation](docs/images/query-analyzer.png)

> **Current release:** a working, single-user local MVP. QueryLens connects to PostgreSQL, retrieves execution plans and explains selected performance signals. Authentication, continuous monitoring and shared hosting are planned, not included.

## Why QueryLens?

A slow query is easier to improve when you can see where the work happens. QueryLens brings SQL, execution plans, measurements and actionable observations into one small workspace.

- **Inspect before executing.** Start with planner estimates; opt into actual execution when you need measurements.
- **Follow the plan.** Expand execution nodes and inspect costs, row counts and the original JSON.
- **Understand each finding.** Recommendations include evidence, a suggested investigation, confidence and limitations.
- **Keep your workflow local.** Connection details and analysis history stay in the application data directory. Analysis queries go to the PostgreSQL server you configure.

## What's included

| Capability | Available in v0.1 |
| --- | --- |
| Connection manager | Save and remove named PostgreSQL connections; encrypt stored credentials |
| SQL workspace | Submit one SELECT query, including read-only CTEs and unions |
| Estimated plans | Retrieve `EXPLAIN (FORMAT JSON)` without opting into query execution |
| Actual measurements | Explicitly confirmed `EXPLAIN ANALYZE` with buffer statistics |
| Plan explorer | Expandable tree, estimated costs, estimated/actual rows and raw JSON |
| Recommendations | Large sequential scans, disk sorts, row estimate mismatches and OFFSET pagination |
| Query history | Reopen the latest 50 successful database analyses |
| Sample mode | Explore an illustrative plan without configuring a database |
| Local deployment | Docker Compose, persistent data volume and same-origin API proxy |

QueryLens does not create indexes or rewrite your database automatically. A sequential scan can be the right plan; findings are investigation leads, not guarantees of faster queries.

## Screenshots

Screenshots below are captured from the running application. Analyzer screens use the built-in **sample plan**, not benchmark results or a connected production database.

<details>
<summary><strong>Connection manager</strong> — configure a PostgreSQL connection</summary>

![QueryLens connection form with host, database, username, password and SSL settings](docs/images/connections.png)

Saving a connection stores its configuration. Connectivity is checked when an analysis runs.

</details>

<details>
<summary><strong>Mobile layout</strong> — inspect a plan on a narrow screen</summary>

<img src="docs/images/mobile-analyzer.png" alt="QueryLens sample analysis on a mobile viewport" width="390" />

</details>

## Quick start

### Docker Compose

Requires Docker Engine and the Compose plugin.

```sh
git clone https://github.com/mohammadrezanamjoo/QueryLens.git
cd QueryLens
docker compose up --build
```

Open **[localhost:8080](http://localhost:8080)**, then click **Explore sample plan** to try the interface immediately.

To analyze your own database:

1. Open **Connections** and add a PostgreSQL server reachable from the backend.
2. Use a dedicated account with read access only to the intended schemas and tables.
3. Return to **Analyzer**, select the connection and enter a SELECT query.
4. Click **Analyze query** to retrieve estimates.
5. Optionally enable **EXPLAIN ANALYZE** and confirm execution to collect actual measurements.

> Inside Docker, `localhost` means the backend container. Use a reachable database hostname or a service name on a shared Docker network. For a database on the Docker host, configure the appropriate host gateway for your operating system.

Stop the workspace with `docker compose down`. The named data volume is preserved. `docker compose down -v` deletes it, including saved connections, history and the encryption key.

### Local development

Requires **Python 3.11+**, **Node.js 20.19+** and npm. PostgreSQL 16 is the initial tested database target; other versions are not yet verified.

Start the API from the repository root:

```sh
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

| Service | Local address |
| --- | --- |
| Development UI | [localhost:5173](http://localhost:5173) |
| API reference / Swagger UI | [localhost:8000/docs](http://localhost:8000/docs) |
| Health endpoint | [localhost:8000/api/health](http://localhost:8000/api/health) |

Vite forwards `/api` requests to the backend. The Docker UI is served separately on port 8080.

## How it works

```mermaid
flowchart LR
    User[SQL workspace] --> Validate[Parse and validate SQL]
    Validate --> Mode{Analysis mode}
    Mode -->|Estimates| Explain[EXPLAIN JSON]
    Mode -->|Explicit confirmation| Actual[EXPLAIN ANALYZE + BUFFERS]
    Explain --> PG[(PostgreSQL)]
    Actual --> PG
    PG --> Plan[Execution plan tree]
    Plan --> Rules[Evidence-based rules]
    Rules --> Result[Results and local history]
```

### Estimates versus execution

| | Default analysis | Optional actual analysis |
| --- | --- | --- |
| PostgreSQL command | `EXPLAIN (FORMAT JSON)` | `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` |
| Executes the query | No normal query execution; planning may evaluate functions | Yes, after explicit confirmation |
| Planner cost and estimated rows | Included | Included |
| Actual rows and timings | Unavailable | Included when returned by PostgreSQL |
| Buffer statistics | Unavailable | Preserved in raw JSON |

Planner cost is a relative estimate, **not milliseconds**. Actual row counts in nodes are per loop. EXPLAIN instrumentation adds overhead, so execution timings should not be treated as application response times.

### Recommendation examples

| Signal | Trigger | Suggested investigation |
| --- | --- | --- |
| Large sequential scan | At least 10,000 estimated output rows | Filter selectivity and existing indexes |
| Disk sort | PostgreSQL reports disk sort space | Sorted input size, ordering indexes and session memory |
| Row estimate mismatch | At least 10× discrepancy, with a larger count of at least 100 | Statistics and correlated columns |
| OFFSET pagination | Parsed query contains OFFSET | Keyset pagination for deep pages with stable unique ordering |

These thresholds are heuristics. The scan rule uses estimated output rows, not table size. No findings does not imply an optimal query. See [recommendation rules](RECOMMENDATION_RULES.md) for limitations.

## Architecture

```mermaid
flowchart TB
    UI[React + JavaScript] --> Proxy[Vite dev proxy / nginx in Docker]
    Proxy --> API[Python + FastAPI]
    API --> Parser[SQLGlot · validation]
    API --> Driver[SQLAlchemy + psycopg]
    Driver --> Target[(Your PostgreSQL server)]
    API --> Engine[Plan traversal + deterministic rules]
    API --> Storage[(Local SQLite metadata)]
    Storage --- Key[Fernet-encrypted connection credentials]
```

PostgreSQL is the analysis target; SQLite stores application metadata. This release needs no background collector, Redis or metrics service. See [ARCHITECTURE.md](ARCHITECTURE.md) for the component overview.

## Configuration and data

| Setting | Default | Purpose |
| --- | --- | --- |
| `QUERYLENS_DATA` | `./data` relative to the backend working directory | SQLite database and encryption key location |
| `QUERYLENS_API_URL` | `http://127.0.0.1:8000` | Backend target for the Vite development proxy |
| `QUERYLENS_URL` | `http://127.0.0.1:5173` | Running UI address used by the browser smoke test |
| Connection timeout | 5 seconds | PostgreSQL connection attempt limit |
| Statement timeout | 10 seconds | Per-analysis PostgreSQL statement limit |
| Lock timeout | 2 seconds | Limit for waiting on database locks |

Timeouts are currently fixed in the backend. Docker stores application data at `/app/data` in the `querylens-data` volume. Preserve both the SQLite database and `secret.key` when backing up; the key is needed to decrypt saved credentials.

History returns the latest 50 analyses; this is a display limit, not an automatic deletion policy. SQL text and execution plans may contain sensitive information and are stored unencrypted.

## API at a glance

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health |
| `GET` / `POST` | `/api/connections` | List or save connections |
| `DELETE` | `/api/connections/{id}` | Remove a saved connection |
| `POST` | `/api/analyze` | Validate SQL and retrieve a plan |
| `GET` | `/api/history` | Retrieve recent analysis results |
| `GET` | `/api/demo` | Retrieve the built-in sample analysis |

Example request after creating a connection:

```sh
curl http://localhost:8000/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{
    "connection_id": "YOUR_CONNECTION_ID",
    "sql": "SELECT * FROM orders WHERE total > 100 ORDER BY created_at DESC",
    "execute": false
  }'
```

For actual execution, both `execute` and `execution_confirmed` must be `true`. Interactive schemas and response formats are available at `/docs` on the same origin as the API during local backend development.

## Security and deployment boundaries

- **Local and single-user:** there is no authentication or tenant isolation. Keep access restricted to trusted users; the Compose UI port binds to loopback.
- **Read-only database access:** use a dedicated least-privilege PostgreSQL account. Analyses run in read-only transactions; modifying statements and locking clauses are rejected.
- **Trusted SQL only:** parsing and read-only transactions are not a complete sandbox. SELECT functions can have external effects, and planning can evaluate functions.
- **Encrypted credentials:** passwords are encrypted at rest and omitted from API responses. Protect the data directory and key together.
- **Remote TLS:** select `verify-full` and configure trusted certificates for remote databases. The default `prefer` setting does not enforce TLS verification.

Read [SECURITY.md](SECURITY.md) before connecting sensitive databases and [DEPLOYMENT.md](DEPLOYMENT.md) before changing network exposure.

## Testing

Backend parser, recommendation and API tests:

```sh
.venv/bin/pytest -q
```

The PostgreSQL integration test is skipped unless `TEST_POSTGRES_HOST` is set. To run it against a **disposable** PostgreSQL database named `postgres`, with user `postgres` and password `test`:

```sh
TEST_POSTGRES_HOST=127.0.0.1 TEST_POSTGRES_PORT=5432 .venv/bin/pytest -q
```

Production frontend build:

```sh
cd frontend
npm ci
npm run build
```

Browser smoke test, with the backend and frontend already running:

```sh
cd frontend
npx playwright install chromium
npm run test:browser
```

The browser test checks sample analysis, navigation and mobile overflow. GitHub Actions runs backend tests against PostgreSQL 16, builds the frontend and runs the browser smoke test.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Analyze button is disabled | Add and select a saved connection |
| Database analysis fails | Server reachability, account permissions, SQL validity, SSL mode and timeouts |
| API requests fail in development | Backend is running; `QUERYLENS_API_URL` matches its address |
| Docker cannot reach the database | Use a hostname reachable from inside the backend container |
| Execution time says “Not executed” | Enable and confirm EXPLAIN ANALYZE for actual measurements |
| Saved credentials cannot be decrypted after restoring | Restore the matching `secret.key` alongside the database |

## Documentation

| Guide | Covers |
| --- | --- |
| [Architecture](ARCHITECTURE.md) | Components and data flow |
| [SQL analysis](SQL_ANALYSIS.md) | Accepted SQL, plan fields and measurement semantics |
| [Recommendation rules](RECOMMENDATION_RULES.md) | Triggers, assumptions and limitations |
| [Security](SECURITY.md) | Credentials, trust boundaries and database privileges |
| [Deployment](DEPLOYMENT.md) | Local hosting, persistence and operational constraints |
| [Benchmarks](BENCHMARKS.md) | Manual measurement guidance and current scope |

## Roadmap

- [x] PostgreSQL connections and encrypted local credential storage
- [x] SELECT validation and JSON execution plans
- [x] Expandable plan explorer and optional actual execution
- [x] Rule-based findings and recent query history
- [x] Docker deployment and automated checks
- [ ] Side-by-side query and execution plan comparison
- [ ] Catalog-aware index inspection
- [ ] Reproducible benchmark workloads and reports
- [ ] Query statistics collection and historical monitoring
- [ ] Authentication and shared-workspace deployment

Roadmap items describe intended directions, not features available in this release.

## Contributing

Bug reports and focused improvements are welcome. For a report, include reproduction steps, the PostgreSQL version and a sanitized query or plan. Remove credentials, private hostnames and sensitive literals before sharing.

For changes, keep the scope small, document behavior changes and run the relevant checks above. Discuss larger features in an [issue](https://github.com/mohammadrezanamjoo/QueryLens/issues) first.

---

Maintained by [Mohammadreza Namjoo](https://github.com/mohammadrezanamjoo).
