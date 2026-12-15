Last scan: 2026-12-15
Commit: bd88b245d0b359408db9bb2cb79ab8cc0e9ff556

# Knowledge Base Index

Repository: `email-service-api`

## Contents
- [Overview](overview.md)
- [Architecture](architecture.md)
- [Design patterns](design-patterns.md)
- [Engineering problems](engineering-problems.md)
- [Infrastructure](infrastructure.md)
- [Database](database.md)
- [App module](components/app.md)
- [Learnings](learnings.md)

## Scanned areas
- Project metadata and dependencies
- Pydantic application configuration
- Application package layout
- Git HEAD and working-tree state
- Environment variable template
- FastAPI entry point and database pool implementation
- Test configuration and source presence
- Lockfile versions
- Freshness refresh of existing KB entries
- Health plan, health-file presence, logging conventions, route conventions, and current test status

## Known gaps
- No health endpoint or API route module is implemented.
- The health plan exists at `.ai/plans/20261215-fastapi-health-check.plan.yaml`; implementation and test files remain absent.
- No logging library or `logging` convention is implemented in Python source.
- No existing endpoint routers are registered on `app`.
- The `app/api/v1/endpoints/` convention is scaffolded but empty.
- Services, repositories, and schemas remain scaffold-only.
- Live PostgreSQL startup validation is not available without explicit opt-in and credentials.
- OpenAI integration remains configured but is not implemented.
- PostgreSQL availability and `.env` values cannot be verified from the workspace.
- AI workflow implementation directories remain empty.
- `requirements.txt` was generated but may lag future dependency edits.

Sources: pyproject.toml, app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints, tests/conftest.py, tests/test_database_pool.py, .env.example, uv.lock, .ai/plans/20261215-fastapi-health-check.plan.yaml, git status
Verified: 2026-12-15
