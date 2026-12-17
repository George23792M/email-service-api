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

## EP-004 — Verified: asynchronous template generation and persistence
- Rule ID: no MCP finding; direct source verification
- Matched keywords: `asynchronous`, `background`, `generation`, `database`, `retry`, `rollback`
- Verification status: **verified**
- Description: Template acceptance is asynchronous via process-local FastAPI BackgroundTasks, followed by LangGraph provider work and a service-owned PostgreSQL transaction.
- Why it matters: Request completion is separated from AI and database completion; confirmed commit failures are retried only after rollback, while unknown outcomes and permanent conflicts stop safely.
- Supporting source files and symbols:
  - `app/api/v1/endpoints/templates.py:generate_template`
  - `app/services/template_generation.py:TemplateGenerationService`
  - `app/repositories/template_repository.py:TemplateRepository`
  - `app/ai/workflow.py:run_template_workflow`
- Engineering observations:
  - `job_id` is correlation-only; no polling or durable job state exists.
  - Repository SQL is parameterized and has no transaction control.
  - Unknown commit outcomes are neither retried nor rolled back automatically.
- Known gaps: Live table metadata and live provider/database behavior remain opt-in.

## EP-005 — Candidate: job-status lookup and idempotency
- Rule ID: no MCP finding; direct request-context verification
- Matched keywords: `job_id`, `status`, `background`, `asynchronous`, `idempotency`
- Verification status: **candidate**
- Description: The POST endpoint creates a UUID and schedules a process-local background task, but source provides no status store or GET route keyed by `job_id`.
- Why it matters: A client cannot reliably observe processing/completion, restart behavior can lose status, and duplicate POSTs are not explicitly prevented or deduplicated.
- Supporting source files and symbols:
  - `app/api/v1/endpoints/templates.py:generate_template`
  - `app/services/template_generation.py:execute_template_job`
  - `app/schemas/template_generation.py:TemplateGenerateResponse`
- Engineering observations:
  - The POST 202 contract contains `job_id`, `template_name`, and `status="accepted"` only.
  - No `GET /api/v1/templates/...` route or status response model exists.
  - No in-memory dictionary, database job table, queue, cache, or idempotency key handling exists in source.
- Known gaps:
  - Processing and completion status semantics are not defined in an implementation store.
  - Successful response fields `subject` and `body` are not exposed through a job lookup.
  - Migration and durable queue scope remain excluded.

  ## EP-006 — Candidate: external provider and database failure propagation
  - Rule ID: `dependency_reliability`
  - Matched keywords: `provider failure`
  - Verification status: **candidate**
  - Description: Template execution depends on an OpenAI provider and PostgreSQL, and provider or database failures can leave an accepted background job in an unknown terminal state unless the status lifecycle handles every mapped and unexpected outcome.
  - Why it matters: A status-polling feature must distinguish successful persistence from provider, commit, rollback, conflict, and unexpected database failures while avoiding raw exception details in logs or responses.
  - Supporting source files and symbols:
    - `app/services/template_generation.py:execute_template_job`
    - `app/services/template_generation.py:TemplateGenerationService.execute_template_job`
    - `app/services/template_generation.py:TemplateGenerationService._persist_with_confirmed_commit_retries`
    - `app/core/exceptions.py:EmailTemplateError`
    - `app/api/v1/endpoints/templates.py:generate_template`
  - Engineering observations:
    - The existing service has provider workflow and commit/rollback paths but no status transition or exception classification at the accepted-job boundary.
    - Existing custom exceptions already provide stable client mappings, but background failures must be converted to the separate process-local `failed` status.
  - Known gaps:
    - Supporting project evidence for the exact status failure mapping is present in source and the approved plan.
    - External live provider/database behavior remains opt-in and unavailable without credentials.
    - The MCP finding is not evidence of a durable reliability mechanism; process-local state remains restart-limited.

## Analysis status
  The Design Intelligence service was available and returned one candidate finding, `dependency_reliability`; EP-006 records that finding without promoting it to a verified architectural concern. Existing health/database findings were revalidated against implemented source and tests. EP-004 and EP-005 are direct request-context observations, not promoted MCP findings.

Sources: pyproject.toml, app/main.py, app/core/config.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/api/v1/endpoints/templates.py, app/services/template_generation.py, app/schemas/template_generation.py, tests/test_database_pool.py, tests/test_health.py, tests/test_template_generation_api.py, .env.example
Verified: 2026-12-17
