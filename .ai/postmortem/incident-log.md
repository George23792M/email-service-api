## INC-0001 | 2026-12-15 | PostgreSQL pool KB initially missing and stale
- Agent / phase: project-analyzer / initial KB refresh
- Category: kb
- Symptom: The initial absolute-repository KB was missing concrete project index and implementation state, so refresh had to establish repository identity, HEAD, git status, source layout, and dependency state before planning. The health run repeated stale-KB risk when implementation state had changed before the initial KB refresh.
- Root cause: KB refresh relied on an assumed baseline instead of comparing current absolute-repository identity, HEAD, working-tree changes, and implementation files; 5-why chain ended at missing mandatory reconciliation of changed source and stale KB.
- Resolution: Repository HEAD, status, source inventory, Pydantic settings, env template, dependencies, and lockfile were scanned; current KB entries were refreshed and health.py/main.py/test_health.py implementation state was distinguished from older assumptions.
- Prevention: L-001
- Recurrence: 2 (2026-12-15)
- Status: mitigated

## INC-0002 | 2026-12-15 | T5 test ownership blocked implementer
- Agent / phase: implementer / test task handoff
- Category: orchestration
- Symptom: Test work was blocked at the implementer boundary because test-file ownership did not pass to the tester. The health run repeated this in T3 even though the plan left test creation for the tester.
- Root cause: Plans and handoffs named test changes but did not explicitly convert blocked implementer tasks into tester-owned work; 5-why chain ended at missing role-handoff reconciliation in task orchestration.
- Resolution: The tester took ownership of tests/test_database_pool.py and tests/test_health.py; test tasks were reconciled after the suite ran.
- Prevention: L-002
- Recurrence: 2 (2026-12-15)
- Status: mitigated

## INC-0003 | 2026-12-15 | pytest import resolution initially failed
- Agent / phase: tester / test import setup
- Category: testing
- Symptom: Initial pytest collection could not reliably resolve repository imports without a test-owned repository-root import setup.
- Root cause: Test collection lacked an explicit repository-root path configuration, so the implementation was not isolated from interpreter/import-root differences; the process had no pre-run import-context check.
- Resolution: tests/conftest.py inserts the repository root into sys.path, and final pytest collection ran successfully.
- Prevention: L-003
- Recurrence: 1 (2026-12-15)
- Status: resolved

## INC-0004 | 2026-12-15 | Live lifecycle test exceeded 30 lines
- Agent / phase: refactorer / test refactor
- Category: refactoring
- Symptom: test_live_postgresql_lifespan_select_one was 47 lines, exceeding the project's over-30-line function concern.
- Root cause: The test combined opt-in validation, settings loading, placeholder checks, lifespan execution, and assertions; the implementation lacked a check that extracted helpers before finalizing the test.
- Resolution: The implementer split the test and supporting behavior into helper functions, leaving the main test within the 30-line limit.
- Prevention: L-004
- Recurrence: 1 (2026-12-15)
- Status: resolved

## INC-0006 | 2026-12-15 | uv-managed .venv Python module command was invoked incorrectly
- Agent / phase: tooling / environment setup
- Category: tooling
- Symptom: An initial command attempted to run a uv .venv Python module invocation in a form that failed; uv executable usage was required.
- Root cause: The run did not establish and use the project's executable/tool entry point explicitly before dependency or module commands; 5-why chain ended at missing uv executable verification.
- Resolution: Commands were run through the project `.venv/Scripts/python.exe` module entry and/or uv's executable rules for the environment.
- Prevention: L-006
- Recurrence: 1 (2026-12-15)
- Status: mitigated

## INC-0007 | 2026-12-15 | Route-registration test assumed eager router exposure
- Agent / phase: tester / route verification
- Category: testing
- Symptom: A route-registration test needed correction after FastAPI exposed routers lazily through OpenAPI rather than matching the test's initial eager route assumptions.
- Root cause: The test asserted a route-table/OpenAPI assumption without first materializing OpenAPI through the application's route-registration path; 5-why chain ended at an incomplete framework-specific verification sequence.
- Resolution: The test called app.openapi() to expose and verify the registered public GET /health operation and corrected its security expectation for an unauthenticated route.
- Prevention: L-007
- Recurrence: 1 (2026-12-15)
- Status: mitigated

## INC-0005 | 2026-12-15 | Live PostgreSQL startup validation blocked
- Agent / phase: tester / live integration verification
- Category: tooling
- Symptom: Live startup/SELECT 1 and live lifespan tests could not execute because PostgreSQL credentials and a reachable instance were unavailable; the 20261215 follow-up again found the live check opt-in but unprovisioned.
- Root cause: The run environment was unprovisioned and the plan could not supply credentials; the process relied on explicit opt-in instead of assuming live-service availability.
- Resolution: Live verification remains gated by LIVE_POSTGRES_TEST=1 and complete non-placeholder DB settings. The follow-up distinguished 9 focused passes and 16 full-suite passes plus 1 skip from a live PostgreSQL result; no live success was claimed.
- Prevention: L-005
- Recurrence: 3 (2026-12-15)
- Status: open

## INC-0008 | 2026-12-15 | Broad health-check exception handling masked unexpected errors
- Agent / phase: implementer / exception-handling correction
- Category: implementation
- Symptom: The health handler's broad Exception catch could convert unexpected programming failures, including RuntimeError, into the same generic 503 unhealthy response.
- Root cause: The implementation had no explicit exception allowlist and the focused regression check did not initially require unexpected exceptions to propagate; 5-why analysis reached missing allowlist-and-regression verification at the implementation boundary.
- Resolution: Replaced the broad catch with AttributeError, psycopg_pool.PoolTimeout, psycopg_pool.PoolClosed, and psycopg.Error. Added representative expected-exception coverage and a RuntimeError propagation test.
- Prevention: L-008
- Recurrence: 1 (2026-12-15)
- Status: mitigated

## INC-0009 | 2026-12-15 | Repository-wide Ruff format check blocked by existing differences
- Agent / phase: refactorer / formatting verification
- Category: tooling
- Symptom: Repository-wide Ruff format --check reported formatting differences in app/database/__init__.py and tests/test_database_pool.py. Both are outside this follow-up's source/test changes and were left untouched.
- Root cause: The post-refactor verification used a repository-wide baseline that already differed from Ruff formatting, while the run had no evidence those differences belonged to this health run or an approved formatting change.
- Resolution: The refactor recorded 10 functions, zero length violations, and no source/test changes; format-check results were reported separately, and the unrelated files were not modified.
- Prevention: L-009
- Recurrence: 1 (2026-12-15)
- Status: open
