# Rules

- [KB] Refresh absolute-repository tasks from repository HEAD and git status; do not infer prior files are current.
- [KB] Keep secrets and `.env` values out of KB entries; record variable names only.
- [KB] Empty source files and missing tests are distinct gaps, not evidence of implementation.

## 2026-12-17 - Template-generation refresh
- Trigger: Stale-KB refresh for repository HEAD a644e0353b432f0232cf7f5653f994054578a8e7 and requested template-generation context.
- What worked:
  - Absolute HEAD, status, changed-file list, source inventory, health implementation, tests, dependencies, and configuration established the current state.
  - The test suite passed 16 tests with 1 live PostgreSQL test skipped.
  - Design Intelligence analyzed the gathered context and returned 0 candidate findings.
- What went wrong / was missing:
  - Earlier KB entries had not been reconciled with the implemented health endpoint and now-stale gaps.
  - No template route, LangGraph workflow, table migration, repository, or retry implementation exists.
- Lesson (actionable rule for next time):
  - Refresh implementation claims for every changed-file category, not only database entries.
  - Record no-MCP-findings explicitly and keep requested-but-not-implemented features as gaps or candidate context, never verified behavior.
- KB files changed: Updated index, overview, architecture, app component, database, design-patterns, infrastructure, engineering-problems, and learnings.
- Confidence: high

## 2026-12-15 - Health-check planning freshness gate
- Trigger: Phase 0 planning-context refresh for the FastAPI health-check plan.
- What worked:
  - Repository HEAD and git status showed the plan and implementation files in the working tree.
  - Direct reads confirmed the health endpoint and test files are absent, while `app/main.py` owns `app.state.db_pool`.
  - Existing tests collected successfully: 6 passed and 1 live PostgreSQL test skipped.
- What went wrong / was missing:
  - No Python logging convention exists in source; meaningful logger statements will introduce a new convention.
  - The existing engineering-problems entry did not include the latest MCP asynchronous-processing candidate.
- Lesson (actionable rule for next time):
  - Verify health files and route registration directly because an existing plan does not imply implementation.
  - Record logger absence explicitly; do not infer a project convention from configuration fields.
  - Preserve existing verified findings and add MCP findings only when project evidence supports candidate or verified status.
- KB files changed: Updated index, architecture, app component, engineering-problems, and learnings.
- Confidence: high

## 2026-12-15 - Initial refresh
- Trigger: Refresh requested; `docs/kb/index.md` was missing.
- What worked: Repository status, HEAD, source inventory, Pydantic config, env template, dependency metadata, and lockfile scanning established the current scaffold.
- What went wrong / was missing: No substantive FastAPI startup or database code exists; test directory is empty; planned pool dependency is missing.
- Lesson (actionable rule for next time):
  - Verify the separate pool package and locked versions before planning `AsyncConnectionPool`.
  - Distinguish deleted/scaffolded files from implemented functionality.
  - Update all relevant KB entries after an implementation change, not only the database entry.
- KB files changed: Created index and project KB entries.
- Confidence: high

## 2026-12-15 - PostgreSQL async pool postmortem
- Trigger: Completed implementation and verification pipeline for the PostgreSQL async pool plan.
- What worked: `uv sync`, `pytest` with 6 passes and 1 live opt-in skip, Ruff, and mypy all passed. Lifespan cleanup, startup failure cleanup, and parameter-free `SELECT 1` coverage passed.
- What went wrong / was missing:
  - The initial KB had to be refreshed without a prior index.
  - T5 test ownership blocked the implementer until it was routed to the tester.
  - Repository-root pytest imports required explicit `tests/conftest.py` setup.
  - The live PostgreSQL lifespan test was refactored from a 47-line function.
  - Live PostgreSQL startup validation remained blocked by operator credentials and instance availability.
- Lessons:
  - Refresh absolute-repository identity, HEAD, status, and implementation state before planning.
  - Re-route test-only work across role boundaries instead of leaving implementer tasks blocked.
  - Verify the project virtual environment and repository-root import context before import diagnosis.
  - Keep test and function bodies to 30 lines or fewer and extract named helpers.
  - Keep external live tests explicitly opted in and report missing prerequisites as skips, not failures or inferred success.

## 2026-12-15 - KB freshness refresh for health-check planning
- Trigger: Planning-context request at the repository HEAD showed stale KB claims about the app, pool, and tests.
- What worked:
  - Absolute repository HEAD and git status identified the repository state.
  - Direct source reads confirmed the implemented lifespan, pool module, dependency, and test setup.
  - `.venv/Scripts/python.exe -m pytest` produced 6 passes and 1 live opt-in skip.
  - Design Intelligence returned 0 candidate findings.
- What went wrong / was missing:
  - Existing KB claimed `app/main.py` and `app/database/` were empty and that `psycopg-pool` was missing.
  - This was contradicted by the current working-tree implementation.
- Lesson (actionable rule for next time):
  - Treat a matching commit as necessary but not sufficient; inspect relevant source because working-tree files can be uncommitted.
  - Refresh stale implementation claims even when only planning context is requested.
- KB files changed: Updated index, overview, architecture, app component, database, design-patterns, infrastructure, engineering-problems, and added this learning.
- Confidence: high
