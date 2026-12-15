# Architecture

## Current state
The project uses a package layout under `app/`. The FastAPI entry point and PostgreSQL async pool lifecycle are implemented; API routers and feature endpoints are absent.

```mermaid
flowchart TD
  Config["app/core/config.py<br/>Pydantic Settings"] --> Startup["app/main.py lifespan"]
  Startup --> API["app/api/v1/endpoints<br/>not implemented"]
  Startup --> Pool["app/database/pool.py<br/>AsyncConnectionPool"]
  Pool --> PostgreSQL["PostgreSQL"]
  API --> Services["app/services<br/>not implemented"]
  Services --> Repositories["app/repositories<br/>not implemented"]
  Repositories --> Pool
  AI["app/ai<br/>scaffold only"] -. planned .-> Services
```

## Entry points
- `app/main.py:lifespan` creates and opens `AsyncConnectionPool`, performs `SELECT 1`, stores the pool on `app.state.db_pool`, and closes it in `finally`.
- `app/main.py:app` creates the FastAPI application with `title=settings.app_name` and the lifespan handler.
- No existing router is included in `app`.
- The root `main.py` was deleted. Its HEAD version only printed "Hello from email-service-api!" and was not a FastAPI entry point.
- Planning context: `.ai/plans/20261215-fastapi-health-check.plan.yaml` defines a proposed `GET /health` under `app/api/v1/endpoints/health.py`, with registration in `app/main.py`.

## Package roles
- `app/api/v1/endpoints`: planned HTTP endpoints; currently empty.
- `app/core`: configuration.
- `app/database`: implemented async PostgreSQL pool lifecycle.
- `app/repositories`: planned data access.
- `app/services`: planned business operations.
- `app/schemas`: planned request/response models.
- `app/ai`: scaffold directories for agents, nodes, prompts, resources, and workflow.

Sources: app/main.py, app/database/pool.py, app/core/config.py, app/api/, git HEAD:main.py
Verified: 2026-12-15
