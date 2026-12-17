# SQL analysis

Only a single SELECT query, including read-only CTEs and unions, is accepted. SQLGlot parses PostgreSQL syntax. Unsupported dialect syntax may be rejected.

`EXPLAIN (FORMAT JSON)` returns estimates without normally executing the query. The optional `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` executes it and returns actual measurements. Planner cost is a unitless relative estimate, not time. Actual row counts are per loop; raw JSON preserves loops, buffers and timing details. Expand plan nodes or open raw JSON to inspect more information.

History contains the SQL, full JSON and recommendations for successful database analyses. The sample plan is illustrative and is not saved as a real run.
