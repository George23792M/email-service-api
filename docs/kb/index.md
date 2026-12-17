Last scan: 2026-12-17
Commit: 42444f916fa95ec3ba09d06ff9cce3610563f11b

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
- Template-generation endpoint, strict schemas, exception handlers, logging, and tests
- LangGraph Generator-Critic-Refiner-Validator workflow and provider retry tests
- Template service transaction and commit-retry behavior
- Parameterized Psycopg repository and activation SQL
- Opt-in live PostgreSQL/OpenAI contract tests
- Test configuration and source presence
- Lockfile versions
- Freshness refresh of existing KB entries
- Design Intelligence refresh

## Known gaps
- The live `email_templates` table contract has not been verified against PostgreSQL metadata.
- Migrations and DDL ownership are intentionally excluded.
- Live PostgreSQL, table-contract, and OpenAI tests are skipped unless their opt-in flags and credentials are supplied.
- BackgroundTasks are process-local and nondurable; job_id is correlation-only and no job-status store exists.
- A GET endpoint for job status does not exist; in-memory/process-local status is not implemented.
- There is no explicit idempotency mechanism for template generation or status lookup.
- PostgreSQL availability and real `.env` values cannot be verified from placeholder configuration.
- Design Intelligence returned 0 candidate findings for the refreshed implementation context.

Sources: pyproject.toml, app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/ai/, app/services/, app/repositories/, app/schemas/, tests/conftest.py, tests/test_database_pool.py, tests/test_health.py, .env.example, uv.lock, git HEAD
Verified: 2026-12-17
