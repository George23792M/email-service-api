# Overview

`email-service-api` is a Python FastAPI service that accepts email-template generation requests and executes them asynchronously with LangGraph/OpenAI. It implements centralized configuration, PostgreSQL async pool startup, a public database health endpoint, and the template-generation endpoint/workflow.

- Python 3.13 FastAPI API service.
- PostgreSQL async pool lifecycle implemented.
- Public `GET /health` database connectivity endpoint implemented.
- Template-generation uses FastAPI process-local `BackgroundTasks` and a bounded process-local status registry with a polling GET route.
- Status and pending tasks are nondurable and are not shared across workers.
- LangChain/LangGraph and OpenAI structured provider integration are implemented.
- Pydantic Settings is the existing configuration convention.

Sources: pyproject.toml, app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/api/v1/endpoints/templates.py, app/ai/, app/services/job_status_registry.py
Verified: 2026-12-18
