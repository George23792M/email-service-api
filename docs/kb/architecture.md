# Architecture

## Current state
The project uses a package layout under `app/`. FastAPI owns the lifespan-managed PostgreSQL pool, health endpoint, and template router; the template feature is separated into Pydantic schemas, service orchestration, repository SQL, and LangGraph AI nodes.

```mermaid
flowchart TD
  Config["app/core/config.py<br/>Pydantic Settings"] --> Startup["app/main.py lifespan"]
  Startup --> API["app/api/v1/endpoints<br/>health and templates"]
  Startup --> Pool["app/database/pool.py<br/>AsyncConnectionPool"]
  Pool --> PostgreSQL["PostgreSQL"]
  API --> Services["app/services/template_generation.py"]
  Services --> Workflow["app/ai/workflow.py"]
  Services --> Repositories["app/repositories/template_repository.py"]
  Repositories --> Pool
  Workflow --> AI["LangGraph nodes and OpenAI provider"]
```

## Entry points
- `app/main.py:lifespan` creates and opens `AsyncConnectionPool`, performs `SELECT 1`, stores the pool on `app.state.db_pool`, and closes it in `finally`.
- `app/main.py:app` creates the FastAPI application with `title=settings.app_name` and the lifespan handler.
- `app/main.py` includes `health_router` and `templates_router`.
- `app/api/v1/endpoints/health.py:health_check` implements `GET /health`.
- `app/api/v1/endpoints/templates.py:generate_template` implements `POST /api/v1/templates/generate` with HTTP 202 and process-local `BackgroundTasks`.
- `app/api/v1/endpoints/templates.py:get_template_generation_status` implements process-local `GET /api/v1/templates/generate/{job_id}` status lookup.

## Package roles
- `app/api/v1/endpoints`: HTTP endpoints; health and template POST endpoints are implemented.
- `app/core`: configuration.
- `app/database`: implemented async PostgreSQL pool lifecycle.
- `app/repositories`: template repository implements parameterized PostgreSQL insert, activation, and deactivation SQL.
- `app/services`: template generation service owns workflow execution and database transactions.
- `app/schemas`: strict Pydantic request and POST 202 response models are implemented.
- `app/ai`: LangGraph workflow, agents, validator, prompts, and state are implemented.
- `app/core/logging`: centralized logging configuration and allowlisted fields are implemented; `failure_category` is not present yet.

Sources: app/main.py, app/database/pool.py, app/core/config.py, app/core/logging.py, app/api/v1/endpoints/health.py, app/api/v1/endpoints/templates.py, app/ai/, app/services/, app/repositories/, app/schemas/
Verified: 2026-12-18
