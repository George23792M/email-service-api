# Engineering Problems

## EP-001 — Verified: asynchronous processing
- Rule ID: `asynchronous_processing`
- Matched keywords: `asynchronous`
- Verification status: **verified**
- Description: The application uses asynchronous FastAPI lifespan handling and an asynchronous PostgreSQL pool.
- Why it matters: Startup, pool lifecycle, request handling, and PostgreSQL operations must use compatible async APIs and must not block the event loop.
- Supporting evidence:
  - `pyproject.toml`: FastAPI, Uvicorn, and pytest-asyncio dependencies.
  - `app/main.py:lifespan`: opens and closes the pool asynchronously.
  - `app/database/pool.py`: uses `AsyncConnectionPool` and async connection/cursor operations.
  - `.env.example`: database retry and pool settings.
- Engineering observations:
  - The pool is opened and closed through the application lifespan.
  - Startup performs a real PostgreSQL `SELECT 1` connection check.
  - `psycopg-pool` is declared and locked.
- Known gaps: The health route exercises the pool; template-generation background work would need separate async handling.

## EP-002 — Verified: database startup and health dependency
- Rule ID: `asynchronous_processing`
- Matched keywords: `database`, `health`, `startup`, `async`
- Verification status: **verified**
- Description: The FastAPI lifespan owns an async PostgreSQL pool and performs a real `SELECT 1` startup check.
- Why it matters: A health route should reuse or reflect the pool state consistently and must not create a second, divergent pool lifecycle.
- Supporting source files and symbols:
  - `app/main.py:lifespan`
  - `app/main.py:app`
  - `app/database/pool.py:create_db_pool`
  - `app/database/pool.py:check_db_connection`
  - `tests/test_database_pool.py:test_check_db_connection_executes_select_one`
- Engineering observations:
  - Startup already blocks until the pool opens and `SELECT 1` succeeds.
  - Pool cleanup is guaranteed through the lifespan `finally` block.
  - The pool is exposed as `app.state.db_pool`.
- Known gaps: `/health` now uses `app.state.db_pool`; template-generation database operations are not implemented.

## EP-003 — Verified: asynchronous health request processing
- Rule ID: `asynchronous_processing`
- Matched keywords: `asynchronous`
- Verification status: **verified**
- Description: The planned health endpoint awaits PostgreSQL pool operations that already use async psycopg APIs.
- Why it matters: The route should remain async and handle pool timeout or database exceptions without leaking exception details or blocking the event loop.
- Supporting source files and symbols:
  - `app/database/pool.py:check_db_connection`
  - `app/main.py:lifespan`
  - `.ai/plans/20261215-fastapi-health-check.plan.yaml:T1`
- Engineering observations:
  - `check_db_connection()` is a coroutine that acquires a pool connection and executes `SELECT 1`.
  - The implementation and test evidence confirm the concern is real for this route.
- Known gaps: Unexpected programming exceptions are intentionally not converted to unhealthy responses.

## EP-004 — Candidate context: asynchronous template generation
- Rule ID: no MCP finding; design context gap
- Matched keywords: `asynchronous`, `background`, `generation`, `database`, `retry`, `rollback`
- Verification status: **candidate**
- Description: The requested template-generation feature would combine a 202 response, background LangGraph execution, retry behavior, PostgreSQL writes, and transaction rollback.
- Why it matters: A background job must isolate request completion from eventual execution, ensure database writes are atomic, and avoid duplicate active rows.
- Supporting source files and symbols:
  - `app/main.py:lifespan`
  - `app/database/pool.py`
  - `app/ai/` scaffold
  - `pyproject.toml` Tenacity and LangGraph dependencies
- Engineering observations:
  - No template route, job abstraction, workflow, repository, table, or migration exists yet.
  - These concerns describe the requested implementation, not verified current behavior.
- Known gaps: Implementation evidence and tests are required before promoting this finding.

## Analysis status
The Design Intelligence service was available and returned 0 candidate findings. Existing health/database findings were revalidated against implemented source and tests. EP-004 is a request-context gap, not a promoted MCP finding.

Sources: pyproject.toml, app/main.py, app/core/config.py, app/database/pool.py, app/api/v1/endpoints/health.py, tests/test_database_pool.py, tests/test_health.py, .env.example
Verified: 2026-12-17
