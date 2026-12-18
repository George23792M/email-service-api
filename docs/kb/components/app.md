# App Module

## Main
- `app/main.py:lifespan` implements FastAPI startup and shutdown lifecycle.
- `app/main.py:app` creates the FastAPI application and attaches the lifespan.
- Startup creates the async pool, opens it, executes `SELECT 1`, and stores it in `app.state.db_pool`.
- `app/main.py` registers `health_router` and `templates_router`.
- `app/api/v1/endpoints/health.py:health_check` implements async `GET /health`, calls `check_db_connection()` on `app.state.db_pool`, and returns HTTP 200 or 503.
- Fixed structured logging fields are used for component and health status; response bodies do not expose database exception details.
- `app/api/v1/endpoints/templates.py:generate_template` registers `POST /api/v1/templates/generate`, creates a UUID job_id, schedules `execute_template_job(job_id, payload, app.state.db_pool)` through FastAPI `BackgroundTasks`, logs a fixed accepted event, and returns exactly `job_id`, `template_name`, and `status="accepted"` with HTTP 202.
- `GET /api/v1/templates/generate/{job_id}` returns process-local status snapshots.
- `job_id` is correlation-only across a bounded process-local registry; it is not durable or worker-shared.

## Core
- `app/core/config.py:Settings` is the centralized Pydantic configuration model.
- `app/core/config.py:settings` instantiates settings at import time.
- It loads `.env` via `SettingsConfigDict`.

## Logging and background exception boundary
- `app/core/logging.py:ALLOWED_LOG_FIELDS` currently allowlists job, template, status, stage, refinement, attempt, conflict, and commit fields.
- It does not yet allow `failure_category`.
- `app/core/logging.py:configure_logging` uses `LOG_LEVEL` and a fixed message formatter.
- `app/services/template_generation.py:TemplateGenerationService._log_job_failed` calls `logger.error` with fixed fields and no traceback.
- `app/services/template_generation.py:execute_template_job` catches `Exception`, reconciles failed status best-effort, and calls `logger.error`; it does not call `logger.exception`.
- The approved plan would add fixed category mapping, add `failure_category` to the allowlist, keep inner failure logging category-only, and emit one outer `logger.exception` traceback.
- HTTP and status snapshots remain strict: POST 202 has job/template/status; failed GET has template/status only.

## Implemented template modules
- `app/api/v1/endpoints/templates.py`: POST 202 acceptance and process-local background scheduling.
- `app/database/pool.py`: async PostgreSQL pool lifecycle.
- `app/repositories/template_repository.py`: parameterized SQL, immutable versions, and activation/deactivation.
- `app/services/template_generation.py`: AI workflow plus transaction, commit, rollback, and retry orchestration.
- `app/schemas/template_generation.py`: strict request validation and exact POST 202 response model.
- `app/ai`: LangGraph generator/critic/refiner/validator workflow and provider structured output.
 - Working-tree changes import and format prompt modules in `app/ai/agents.py`, and `_invoke_attempt` sends complete prompt text to `ainvoke`; tests cover generator, critic, and refiner prompt context.
 - The `RefinementExhaustedError` HTTP 422 handler is registered in `app/core/exceptions.py`, but background-task exceptions occur after FastAPI has already sent the 202 response; the handler cannot replace that response.

Sources: app/main.py, app/core/config.py, app/core/logging.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/api/v1/endpoints/templates.py, app/ai/, app/services/, app/services/job_status_registry.py, tests/test_health.py, tests/test_template_generation_api.py, tests/test_template_workflow.py, tests/test_template_service.py
Verified: 2026-12-18
