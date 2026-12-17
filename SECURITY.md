# Security

This MVP is a trusted, single-user local tool. It has no authentication or tenant isolation. Keep it on loopback; do not expose it on a public interface. Anyone with API access can use saved connections and view SQL history. Connection hosts are user supplied; only trusted users should have access to the API.

Credentials are encrypted using Fernet. The generated key and SQLite database live in `data/` (or `QUERYLENS_DATA`). The key is created with mode 0600. Protect and back up the entire directory: access to both files permits decryption. SQL text and execution plans are stored unencrypted and may contain sensitive literals. Removing a connection does not remove its analysis history.

Use a dedicated account with CONNECT, schema USAGE and SELECT only on intended tables. Do not use a superuser. SQL validation accepts one query and rejects modifying statements, SELECT INTO and locking clauses. Each EXPLAIN runs in a read-only transaction with a 10-second statement timeout, a 2-second lock timeout and a 5-second connection timeout. Parser validation is not a security sandbox: SELECT can call functions, and PostgreSQL read-only mode cannot prevent every external side effect. Only analyze trusted SQL on trusted servers, including when execution is disabled because planning can evaluate functions.

Default analysis uses EXPLAIN without ANALYZE. Execution requires the execution checkbox, browser confirmation and an explicit API confirmation flag. Prefer a replica or staging database for execution. Use `verify-full` SSL with an appropriately trusted certificate for remote databases; the default `prefer` mode does not enforce TLS verification. Database errors are deliberately returned without raw exception text to avoid disclosing credentials.
