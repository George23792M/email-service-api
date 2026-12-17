# App Module

## Main
- `app/main.py:lifespan` implements FastAPI startup and shutdown lifecycle.
- `app/main.py:app` creates the FastAPI application and attaches the lifespan.
- Startup creates the async pool, opens it, executes `SELECT 1`, and stores it in `app.state.db_pool`.
- `app/main.py` registers `health_router` and `templates_router`.
- `app/api/v1/endpoints/health.py:health_check` implements async `GET /health`, calls `check_db_connection()` on `app.state.db_pool`, and returns HTTP 200 or 503.
- Fixed structured logging fields are used for component and health status; response bodies do not expose database exception details.
- `app/api/v1/endpoints/templates.py:generate_template` registers `POST /api/v1/templates/generate`, creates a UUID job_id, schedules `execute_template_job(job_id, payload, app.state.db_pool)` through FastAPI `BackgroundTasks`, logs a fixed accepted event, and returns exactly `job_id`, `template_name`, and `status="accepted"` with HTTP 202.
- No `GET` template-job status route or response schema is implemented.
- `job_id` is correlation-only: no source store associates it with processing, completion, result subject, or body.

## Core
- `app/core/config.py:Settings` is the centralized Pydantic configuration model.
- `app/core/config.py:settings` instantiates settings at import time.
- It loads `.env` via `SettingsConfigDict`.

## Implemented template modules
- `app/api/v1/endpoints/templates.py`: POST 202 acceptance and process-local background scheduling.
- `app/database/pool.py`: async PostgreSQL pool lifecycle.
- `app/repositories/template_repository.py`: parameterized SQL, immutable versions, and activation/deactivation.
- `app/services/template_generation.py`: AI workflow plus transaction, commit, rollback, and retry orchestration.
- `app/schemas/template_generation.py`: strict request validation and exact POST 202 response model.
- `app/ai`: LangGraph generator/critic/refiner/validator workflow and provider structured output.

Sources: app/main.py, app/core/config.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/api/, tests/test_health.py
Verified: 2026-12-17
