# Deployment

Use `docker compose up --build` for local operation. Only the frontend port is published, bound to 127.0.0.1:8080. Backend data persists in the `querylens-data` volume. Preserve both the secret key and database when backing up. `docker compose down` retains data; `down -v` deletes it.

For development, follow the README. Set QUERYLENS_DATA to move local storage. Credentials are tested when an analysis runs; saving a connection does not test connectivity.

Remote or shared deployment requires authentication, network controls, credential/key management and an explicit retention policy before use. PostgreSQL 16 is the initial CI target. Other versions have not been verified.
