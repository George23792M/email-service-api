# Architecture

## Current state
The project uses a package layout under `app/`. The FastAPI entry point, PostgreSQL async pool lifecycle, and public health endpoint are implemented. Template-generation API, service, repository, schema, and AI workflow implementations are absent.

```mermaid
flowchart TD
  Config["app/core/config.py<br/>Pydantic Settings"] --> Startup["app/main.py lifespan"]
  Startup --> API["app/api/v1/endpoints<br/>health implemented"]
  Startup --> Pool["app/database/pool.py<br/>AsyncConnectionPool"]
  Pool --> PostgreSQL["PostgreSQL"]
  API --> Services["app/services<br/>template service not implemented"]
  Services --> Repositories["app/repositories<br/>template repository not implemented"]
  Repositories --> Pool
  AI["app/ai<br/>scaffold only"] -. planned .-> Services
```

## Entry points
- `app/main.py:lifespan` creates and opens `AsyncConnectionPool`, performs `SELECT 1`, stores the pool on `app.state.db_pool`, and closes it in `finally`.
- `app/main.py:app` creates the FastAPI application with `title=settings.app_name` and the lifespan handler.
- `app.main.app` includes `health_router` for `GET /health`.
- The root `main.py` is absent in HEAD.

## Package roles
- `app/api/v1/endpoints`: HTTP endpoints; `health.py` is implemented, template endpoints are absent.
- `app/core`: configuration.
- `app/database`: implemented async PostgreSQL pool lifecycle.
- `app/repositories`: scaffold; template data access is absent.
- `app/services`: scaffold; template generation orchestration is absent.
- `app/schemas`: scaffold; template request/response models are absent.
- `app/ai`: scaffold directories for agents, nodes, prompts, resources, and workflow; no workflow code exists.

Sources: app/main.py, app/database/pool.py, app/core/config.py, app/api/v1/endpoints/health.py, app/api/, app/ai/, app/services/, app/repositories/, app/schemas/
Verified: 2026-12-17
