# Design Patterns

## Centralized Pydantic configuration
`Settings` extends `pydantic_settings.BaseSettings`, enables `.env` loading, is case-insensitive, ignores extra variables, and exposes one module-level `settings` instance.

- `app/core/config.py:Settings`
- `app/core/config.py:settings`

## Implemented layered structure
The package layout provides API, service, repository, database, schema, and AI separation. Health, template POST, PostgreSQL, service, repository, strict schemas, and LangGraph AI workflow are implemented.

- `app/api/v1/endpoints/`
- `app/services/`
- `app/repositories/`
- `app/database/`
- `app/schemas/`

Sources: app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/
Verified: 2026-12-17
