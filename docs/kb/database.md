# Database

## Implemented technology
- PostgreSQL
- psycopg 3 binary package
- `psycopg-pool` / `AsyncConnectionPool`

## Existing configuration
`app/core/config.py:Settings` declares:
- `db_user`
- `db_password` as `SecretStr`
- `db_host`
- `db_port`
- `db_name`
- `db_pool_size`
- `db_max_overflow`
- `db_pool_timeout`
- `db_pool_recycle`
- `db_retry_attempts`
- `db_retry_min_seconds`
- `db_retry_max_seconds`
- `db_retry_multiplier`

The names correspond to `.env.example` variables. Values are not recorded in the KB.

## Implementation
- Build connection info with `psycopg.conninfo.make_conninfo()` rather than manual string construction.
- Put pool settings and credentials in Pydantic Settings backed by `.env`.
- `create_db_pool()` derives `max_size` from pool size plus overflow and creates an unopened pool.
- `open_db_pool()` opens asynchronously and waits for minimum connections.
- `check_db_connection()` acquires a pooled connection and executes `SELECT 1`.
- `close_db_pool()` closes the pool asynchronously.
- `app/main.py:lifespan` opens, checks, stores, and closes the pool.

## Gaps
- No migration or table-DDL implementation exists; project runtime assumes an existing approved contract.
- Live metadata for `email_templates` has not been verified.
- `TemplateRepository` executes parameterized SQL and never commits or rolls back.
- `TemplateGenerationService` owns pool connection contexts, commit, explicit rollback, and confirmed-commit retry.
- The POST job uses a bounded process-local registry for accepted/processing/completed/failed snapshots.
- Completed snapshots retain subject/body only after successful persistence; failed snapshots retain template name/status only.
- `psycopg-pool` is declared; previous KB claim that it was missing was stale.

Sources: app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, .env.example, pyproject.toml, uv.lock
Verified: 2026-12-18
