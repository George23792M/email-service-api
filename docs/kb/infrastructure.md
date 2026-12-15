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
- Repository HEAD: `bd88b245d0b359408db9bb2cb79ab8cc0e9ff556`
- Working tree contains scaffold and partial migration changes.
- `.env` and other `.env.*` files are ignored except `.env.example`.

Sources: pyproject.toml, uv.lock, requirements.txt, .gitignore
Verified: 2026-12-15
