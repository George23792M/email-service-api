# App Module

## Main
- `app/main.py:lifespan` implements FastAPI startup and shutdown lifecycle.
- `app/main.py:app` creates the FastAPI application and attaches the lifespan.
- Startup creates the async pool, opens it, executes `SELECT 1`, and stores it in `app.state.db_pool`.
- No routers or API endpoints are currently registered.
- No existing Python logger, logger setup, or logging call is implemented.
- The health plan proposes an async `GET /health` handler that resolves `app.state.db_pool` and calls `check_db_connection()`.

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

Sources: app/main.py, app/core/config.py, app/database/pool.py, app/api/
Verified: 2026-12-15
