# Design Patterns

## Centralized Pydantic configuration
`Settings` extends `pydantic_settings.BaseSettings`, enables `.env` loading, is case-insensitive, ignores extra variables, and exposes one module-level `settings` instance.

- `app/core/config.py:Settings`
- `app/core/config.py:settings`

## Intended layered structure
The package layout provides API, service, repository, database, schema, and AI separation. The database pool and health endpoint are implemented; template service, repository, schemas, and AI workflow remain absent.

- `app/api/v1/endpoints/`
- `app/services/`
- `app/repositories/`
- `app/database/`
- `app/schemas/`

Sources: app/core/config.py, app/main.py, app/database/pool.py, app/api/v1/endpoints/health.py, app/
Verified: 2026-12-17
