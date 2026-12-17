# QueryLens

A small PostgreSQL query analysis workspace built with Python, FastAPI, React and JavaScript.

Connect a database, submit a SELECT query, inspect its execution plan and review deterministic recommendations. Includes expandable plan nodes, optional execution timings, encrypted local connection storage and the last 50 analyses. A sample plan lets you explore the interface without a database.

## Run with Docker

```sh
docker compose up --build
```

Open http://localhost:8080. Add a PostgreSQL connection using a dedicated read-only account. Inside Docker, `localhost` refers to the container; use a database hostname reachable from the backend container.

## Local development

Python 3.11+ and Node.js 20.19+ are required.

```sh
python3 -m venv .venv
.venv/bin/pip install -r backend/requirements.txt
.venv/bin/uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1
```

In another terminal:

```sh
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` to the backend. API documentation: http://localhost:8000/docs.

## Tests

```sh
PYTHONPATH=backend .venv/bin/pytest backend/tests -q
cd frontend
npm ci
npm run build
```

Set `TEST_POSTGRES_HOST` (and optionally `TEST_POSTGRES_PORT`) to enable the real database test against a disposable PostgreSQL database named `postgres`, user `postgres`, password `test`. CI runs it against PostgreSQL 16.

## Initial scope

This version focuses on connections, query analysis, plan exploration, recommendations and history. Comparison, index catalog analysis, monitoring, workloads, authentication and multi-user hosting are future work. No database changes are made automatically. Recommendations are investigation leads, with evidence and limitations, rather than promises of faster queries.

See [architecture](ARCHITECTURE.md), [security](SECURITY.md), [analysis](SQL_ANALYSIS.md), [rules](RECOMMENDATION_RULES.md), [deployment](DEPLOYMENT.md), and [benchmarks](BENCHMARKS.md).

With the backend and frontend running, the browser smoke test checks sample analysis, navigation and a mobile viewport:

```sh
cd frontend
npx playwright install chromium
npm run test:browser
```

To use a different backend port during development, set `QUERYLENS_API_URL` before starting Vite.
