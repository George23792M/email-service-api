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

## EP-005 — Verified: process-local job-status lookup
- Rule ID: no MCP finding; direct source verification
- Matched keywords: `job_id`, `status`, `background`, `asynchronous`, `idempotency`
- Verification status: **verified**
- Description: The POST endpoint creates a UUID and schedules a process-local background task; an in-memory bounded status registry and GET lookup route expose processing, completed, and failed snapshots.
- Why it matters: Status is observable within one process, but it is restart-limited, not durable, and the POST has no idempotency mechanism.
- Supporting source files and symbols:
  - `app/api/v1/endpoints/templates.py:generate_template`
  - `app/api/v1/endpoints/templates.py:get_template_generation_status`
  - `app/services/job_status_registry.py:JobStatusRegistry`
  - `app/services/template_generation.py:TemplateGenerationService.execute_template_job`
- Engineering observations:
  - The registry is thread-safe and process-local, and successful completion stores only subject/body.
  - Failure snapshots contain template name and status only.
  - No idempotency key or durable status store exists.
- Known gaps:
  - Status is lost across process restart and is not shared across workers.
  - Duplicate POST requests can create duplicate jobs.

## EP-006 — Verified: external provider and database failure propagation
- Rule ID: no MCP finding; direct source verification
- Matched keywords: `provider failure`, `background`, `retry`, `rollback`
- Verification status: **verified**
- Description: Template execution depends on an OpenAI provider and PostgreSQL. The service marks jobs failed on workflow or persistence exceptions and re-raises, while persistence paths classify commit, rollback, conflict, and unknown outcomes.
- Why it matters: Status and exception behavior are split across a process-local registry and a background task boundary; re-raising after the 202 response can produce ASGI task logging instead of an HTTP 422.
- Supporting source files and symbols:
  - `app/services/template_generation.py:TemplateGenerationService.execute_template_job`
  - `app/services/template_generation.py:TemplateGenerationService._persist_with_confirmed_commit_retries`
  - `app/services/job_status_registry.py:JobStatusRegistry.mark_failed`
  - `app/core/exceptions.py:register_exception_handlers`
- Engineering observations:
  - `TemplateGenerationService.execute_template_job` marks failed and re-raises.
  - The outer `execute_template_job` wrapper absorbs the exception after best-effort status reconciliation.
  - Inner and outer failure logs are fixed-field `logger.error` records and emit no exception traceback or category.
  - FastAPI exception handlers are request-scope handlers and do not convert a background task into the POST response.
  - Live provider/database behavior remains opt-in and unavailable without credentials.
- Known gaps:
  - Fixed failure-category mapping and an outer `logger.exception` traceback are not implemented.
  - MCP found no new candidate finding for this refreshed context.

## EP-008 — Verified: prompt context and background-task regression gaps
- Rule ID: no MCP finding; direct source verification
- Matched keywords: `prompt`, `structured output`, `background`, `exception`, `status`
- Verification status: **verified**
- Description: Prompt-context changes are present in the working tree: agents format complete prompts and `_invoke_attempt` sends prompt text to `ainvoke`. The separate traceback/category plan is not implemented. The background wrapper now absorbs exceptions after failed-status reconciliation.
- Why it matters: The prompt omission prevents complete state and approved resources from reaching provider calls. Re-raising after 202 starts an ASGI post-response exception path rather than a normal HTTP error response.
- Supporting source files and symbols:
  - `app/ai/agents.py:generate_template`
  - `app/ai/agents.py:critique_template`
  - `app/ai/agents.py:refine_template`
  - `app/ai/agents.py:_invoke_attempt`
  - `app/ai/prompts/template_generation.py`
  - `app/ai/resources/loader.py:load_ai_resource`
  - `app/services/template_generation.py:execute_template_job`
  - `app/services/template_generation.py:TemplateGenerationService.execute_template_job`
- Engineering observations:
  - Prompt constants and resource loading are imported and used by the working-tree agents.
  - Tests assert complete prompt text and generator/critic/refiner context reach `ainvoke`.
  - Service tests cover outer wrapper absorption and failed snapshots but do not assert traceback or category behavior.
- Known gaps:
  - The traceback/category plan needs dedicated implementation and regression tests.
  - Live provider behavior remains opt-in and was not reproduced.

## EP-007 — Verified: refinement exhaustion and prompt-context implementation
- Rule ID: direct running-log diagnosis
- Matched keywords: `RefinementExhaustedError`, `critic`, `refiner`, `prompt`, `background`
- Verification status: **verified**
- Description: With `MAX_REFINEMENT_COUNT=3`, the workflow can issue one generation, one initial critic, three refinement calls, and three repeated critic calls (eight provider calls), then route to `_exhausted` when the critic remains FAIL.
- Why it matters: A prior prompt omission could repeatedly give the critic incomplete context. Working-tree changes now format and send complete prompt context, with tests covering the boundary.
- Supporting source files and symbols:
  - `app/ai/workflow.py:_second_critic_route`
  - `app/ai/workflow.py:_exhausted`
  - `app/ai/agents.py:_invoke_attempt`
  - `app/ai/agents.py:generate_template`
  - `app/ai/agents.py:critique_template`
  - `app/ai/agents.py:refine_template`
  - `app/ai/prompts/template_generation.py`
- Engineering observations:
  - All eight 200 responses are provider-level success; each returned a structured model or Pydantic-valid result, not HTTP/provider failure.
  - The repeated FAIL result causes the route to increment refinements and exhaust.
  - `_invoke_attempt` now sends the supplied formatted prompt text, including template name/placeholders or generated/critic context as applicable.
- Known gaps:
  - Live provider output and logs were not available for reproducing which structured Critic value was returned.

## EP-009 — Verified: background traceback and fixed-category implementation gap
- Rule ID: no MCP finding; direct source verification
- Matched keywords: `traceback`, `exception`, `logging`, `failure_category`, `background`, `status`
- Verification status: **verified**
- Description: Template-generation background failures are absorbed and status reconciliation is best-effort, but server-side traceback detail and fixed failure categories are not implemented. Inner `_log_job_failed` and outer wrapper logs emit fixed logger messages without exception context.
- Why it matters: Server diagnosis needs one complete traceback in the active outer exception handler, while fixed category fields and HTTP/status schemas must remain allowlisted and client-safe.
- Supporting source files and symbols:
  - `app/services/template_generation.py:TemplateGenerationService._log_job_failed`
  - `app/services/template_generation.py:execute_template_job`
  - `app/core/exceptions.py` custom exception classes
  - `app/core/logging.py:ALLOWED_LOG_FIELDS`
  - `app/services/job_status_registry.py:JobStatusRegistry.mark_failed`
  - `tests/test_template_service.py:test_outer_background_wrapper_absorbs_refinement_exhaustion`
  - `tests/test_template_service.py:test_outer_background_wrapper_absorbs_persistence_failure`
- Engineering observations:
  - The outer wrapper catches `Exception`, reconciles status, and calls `logger.error`, so no traceback is emitted.
  - `failure_category` is absent from `ALLOWED_LOG_FIELDS`.
  - Failed status snapshots contain only `template_name` and `status`.
  - The 202 and failed-GET response schemas contain no category or exception fields.
- Known gaps:
  - The implementation plan has no mapper or dedicated traceback/category tests yet.
  - The full suite passes with 81 tests, but the 3 live opt-in PostgreSQL/OpenAI/table tests are skipped.
  - Design Intelligence returned 0 candidate findings.

## Analysis status
  The Design Intelligence service was available for this refresh and returned 0 candidate findings. EP-004 through EP-009 are direct source and test observations, not MCP findings. Existing health/database findings were revalidated against implemented source and tests.

Sources: pyproject.toml, app/main.py, app/core/config.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/api/v1/endpoints/templates.py, app/ai/agents.py, app/ai/prompts/template_generation.py, app/ai/resources/loader.py, app/services/template_generation.py, app/schemas/template_generation.py, tests/test_database_pool.py, tests/test_health.py, tests/test_template_generation_api.py, tests/test_template_workflow.py, tests/test_template_service.py, .env.example
Verified: 2026-12-18
