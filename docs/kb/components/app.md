# App Module

## Main
- `app/main.py:lifespan` implements FastAPI startup and shutdown lifecycle.
- `app/main.py:app` creates the FastAPI application and attaches the lifespan.
- Startup creates the async pool, opens it, executes `SELECT 1`, and stores it in `app.state.db_pool`.
- `app/main.py` registers `health_router`.
- `app/api/v1/endpoints/health.py:health_check` implements async `GET /health`, calls `check_db_connection()` on `app.state.db_pool`, and returns HTTP 200 or 503.
- Fixed structured logging fields are used for component and health status; response bodies do not expose database exception details.
- No template-generation route is registered.

## Core
- `app/core/config.py:Settings` is the centralized Pydantic configuration model.
- `app/core/config.py:settings` instantiates settings at import time.
- It loads `.env` via `SettingsConfigDict`.

## Planned modules
- `app/api/v1/endpoints`: HTTP routers/endpoints; scaffold only.
- `app/database`: implemented pool lifecycle.
- `app/repositories`: repository implementations.
- `app/services`: application and AI business services.
- `app/schemas`: Pydantic DTOs and models.
- `app/ai`: agent and workflow scaffolding.

Sources: app/main.py, app/core/config.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/api/, tests/test_health.py
Verified: 2026-12-17
