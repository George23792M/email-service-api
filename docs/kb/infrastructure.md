# Infrastructure

## Runtime
- Python `>=3.13,<3.14`
- FastAPI and Uvicorn
- PostgreSQL, intended through psycopg 3
- Environment file convention: `.env`, with `.env.example` tracked

## Dependencies
- API: FastAPI, Uvicorn
- Database: `psycopg[binary]>=3.2.0`, `psycopg-pool>=3.2.0,<4.0.0`
- Configuration: Pydantic, pydantic-settings, python-dotenv, PyYAML
- AI: LangGraph, LangChain, LangChain OpenAI
- Retry: Tenacity
- Development: pytest, pytest-asyncio, HTTPX, Ruff, mypy

The lockfile contains both psycopg and `psycopg-pool` dependency entries.

## Git
- Repository HEAD observed at refresh: `f73080c06bdced4433660f7e40c2883985acb3de`
- Working tree also contains prior implementation and test changes for prompt context and background wrapper absorption; the approved traceback/category plan is draft and source unchanged by this refresh.
- `.env` and other `.env.*` files are ignored except `.env.example`.

Sources: pyproject.toml, uv.lock, requirements.txt, .gitignore, git HEAD
Verified: 2026-12-18
