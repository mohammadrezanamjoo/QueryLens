# Architecture

```mermaid
flowchart LR
    Browser[React workspace] --> API[FastAPI]
    API --> Parser[SQLGlot validation]
    API --> DB[(PostgreSQL EXPLAIN)]
    API --> Rules[Deterministic plan rules]
    API --> Local[(SQLite history and encrypted credentials)]
```

Vite serves development assets and proxies API requests. Docker uses nginx for static assets and the same-origin API proxy. SQLAlchemy creates short-lived PostgreSQL connections with psycopg. SQLite stores local metadata; PostgreSQL is the analysis target. No background collectors or additional infrastructure are needed for this version.
