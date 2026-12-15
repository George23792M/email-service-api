File                Responsiblity
pyproject.toml      Project metadata and dependency declarations. 
uv.lock             Lock dependency versions. 
requirements.txt    Export dependencies for deployment. 

## PostgreSQL configuration

The FastAPI application opens an asynchronous PostgreSQL connection pool during
startup and requires `SELECT 1` to succeed before the application becomes ready.
The pool is closed during application shutdown.

Provide these variable names through an ignored `.env` file or process
environment:

- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_POOL_SIZE`
- `DB_MAX_OVERFLOW`
- `DB_POOL_TIMEOUT`
- `DB_POOL_RECYCLE`
- `DB_RETRY_ATTEMPTS`
- `DB_RETRY_MIN_SECONDS`
- `DB_RETRY_MAX_SECONDS`
- `DB_RETRY_MULTIPLIER`

Live PostgreSQL connectivity requires operator-provided credentials and cannot
be verified with placeholder or missing database settings.

To run the opt-in live startup test, set `LIVE_POSTGRES_TEST=1` and provide
`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` through the
ignored `.env` file or process environment. The test opens the application
lifespan, executes `SELECT 1`, and verifies pool shutdown.
