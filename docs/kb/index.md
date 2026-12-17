Last scan: 2026-12-17
Commit: a644e0353b432f0232cf7f5653f994054578a8e7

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
- Public database health endpoint and tests
- Test configuration and source presence
- Lockfile versions
- Freshness refresh of existing KB entries
- Health route registration and logging conventions
- Refresh request relevant to template-generation implementation gaps

## Known gaps
- The implemented public `/health` route has test coverage; no template-generation route exists.
- No `POST /api/v1/templates/generate` route, request/response schema, or job model exists.
- No generation, critic, or refiner workflow is implemented under `app/ai/`.
- No service or repository implementation exists.
- No `email_templates` table, migration, model, or active-version partial unique index exists.
- Tenacity is declared, but database operation and background-job retry behavior is not implemented.
- Database rollback behavior is not implemented or verified.
- PostgreSQL live startup coverage is skipped unless `LIVE_POSTGRES_TEST=1` and valid credentials are supplied.
- Services, repositories, and schemas remain scaffold-only.
- OpenAI integration remains configured but is not implemented.
- PostgreSQL availability and `.env` values cannot be verified from placeholder configuration.
- Design Intelligence returned 0 candidate findings for the current template-generation context.

Sources: pyproject.toml, app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/ai/, app/services/, app/repositories/, app/schemas/, tests/conftest.py, tests/test_database_pool.py, tests/test_health.py, .env.example, uv.lock, git HEAD
Verified: 2026-12-17
