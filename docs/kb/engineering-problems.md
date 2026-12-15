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
- Known gaps: No HTTP route currently exercises the pool; route implementation should remain async.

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
- Known gaps: No HTTP route uses `app.state.db_pool` yet.

## EP-003 — Candidate: asynchronous health request processing
- Rule ID: `asynchronous_processing`
- Matched keywords: `asynchronous`
- Verification status: **candidate**
- Description: The planned health endpoint awaits PostgreSQL pool operations that already use async psycopg APIs.
- Why it matters: The route should remain async and handle pool timeout or database exceptions without leaking exception details or blocking the event loop.
- Supporting source files and symbols:
  - `app/database/pool.py:check_db_connection`
  - `app/main.py:lifespan`
  - `.ai/plans/20261215-fastapi-health-check.plan.yaml:T1`
- Engineering observations:
  - `check_db_connection()` is a coroutine that acquires a pool connection and executes `SELECT 1`.
  - The MCP result is an initial candidate signal, not an architectural recommendation.
- Known gaps: There is no implementation or route test evidence yet; promotion to verified requires health-route code and tests.

## Analysis status
The Design Intelligence service was available and returned EP-003 as a candidate asynchronous-processing finding. EP-001 and EP-002 remain the existing verified context.

Sources: pyproject.toml, app/main.py, app/core/config.py, app/database/pool.py, tests/test_database_pool.py, .env.example
Verified: 2026-12-15
