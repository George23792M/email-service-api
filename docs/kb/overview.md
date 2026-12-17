# Overview

`email-service-api` is an AI-oriented Python service intended to generate email templates. It now implements centralized configuration, PostgreSQL async pool startup, and a public database health endpoint. Template generation API and AI workflow feature modules remain unimplemented.

- Python 3.13 FastAPI API service.
- PostgreSQL async pool lifecycle implemented.
- Public `GET /health` database connectivity endpoint implemented.
- Template-generation endpoint and workflow not implemented.
- Intended LangChain/LangGraph AI orchestration and OpenAI provider integration.
- Pydantic Settings is the existing configuration convention.

Sources: pyproject.toml, app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/ai/
Verified: 2026-12-17
