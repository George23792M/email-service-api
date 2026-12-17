# Overview

`email-service-api` is a Python FastAPI service that accepts email-template generation requests and executes them asynchronously with LangGraph/OpenAI. It implements centralized configuration, PostgreSQL async pool startup, a public database health endpoint, and the template-generation endpoint/workflow.

- Python 3.13 FastAPI API service.
- PostgreSQL async pool lifecycle implemented.
- Public `GET /health` database connectivity endpoint implemented.
- Template-generation uses FastAPI process-local `BackgroundTasks`; it does not poll or durably track jobs.
- No job-status GET endpoint or status store is implemented.
- LangChain/LangGraph and OpenAI structured provider integration are implemented.
- Pydantic Settings is the existing configuration convention.

Sources: pyproject.toml, app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/ai/
Verified: 2026-12-17
