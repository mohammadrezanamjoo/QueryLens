# Benchmarks

A benchmark runner and query comparison are outside this first version. Optional ANALYZE exposes execution and planning time in the result; full buffer and loop information remains in raw JSON.

For manual experiments, use a disposable database, record PostgreSQL version, dataset size, schema, indexes and configuration, and run identical SELECT statements several times. Separate cold and warm cache runs and compare medians. EXPLAIN instrumentation adds overhead; these timings are not application latency or CPU measurements. Do not infer universal gains from a single run.
