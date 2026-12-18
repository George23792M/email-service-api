Last scan: 2026-12-18
Commit: f73080c06bdced4433660f7e40c2883985acb3de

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
- Running refinement-exhaustion and post-202 ASGI background-task diagnosis
- Logging, background exception handling, status polling, and testing refresh for the approved traceback/category plan
- Current refresh reconciliation of repository identity, relevant source, tests, and plan
- Design Intelligence verification (0 candidate findings)

## Known gaps
- The live `email_templates` table contract has not been verified against PostgreSQL metadata.
- Migrations and DDL ownership are intentionally excluded.
- Live PostgreSQL, table-contract, and OpenAI tests are skipped unless their opt-in flags and credentials are supplied.
- BackgroundTasks and the in-memory status registry are process-local and nondurable.
- A GET endpoint for process-local job status exists, but status is not shared across workers or preserved across restart.
- There is no explicit idempotency mechanism for template generation or status lookup.
- PostgreSQL availability and real `.env` values cannot be verified from placeholder configuration.
- Design Intelligence returned 0 candidate findings for the refreshed implementation context.
- Live provider behavior was not reproduced. Working-tree prompt-context changes are implemented and unit-tested; live OpenAI testing remains opt-in. Current pytest evidence is 81 passed and 3 live opt-in tests skipped.
- The approved safe traceback/category plan remains pending; only prior implementation and test changes are present, and this refresh did not modify source/tests/plans.
- The current background wrapper absorbs exceptions, but no fixed failure-category mapper or `logger.exception` traceback record is implemented yet.
- The inner and outer background logs are currently categoryless relative to the approved `failure_category` field; existing outer `logger.error` calls emit no traceback.
- The test suite currently passes 81 tests with 3 live opt-in tests skipped. No dedicated traceback/category test module exists yet.
- The runtime `git HEAD` observed during refresh was f73080c06bdced4433660f7e40c2883985acb3de, not the user-stated pre-analysis 5f5693f6634f50f6f81d4be8450ddb1f7885f621. This revision mismatch is a refresh incident and must be reconciled by the caller.

Sources: pyproject.toml, app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/api/v1/endpoints/templates.py, app/ai/, app/services/, app/repositories/, app/schemas/, tests/conftest.py, tests/test_database_pool.py, tests/test_health.py, tests/test_template_workflow.py, tests/test_template_generation_api.py, tests/test_template_service.py, .env.example, uv.lock, git HEAD
Verified: 2026-12-18
