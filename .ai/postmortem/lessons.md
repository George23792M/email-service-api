- [L-001] agent: project-analyzer | category: kb | status: RECURRING | seen: 2
  Rule: For every absolute-repository task, refresh/reconcile repository identity, HEAD, git status, changed files, and relevant source/dependency state before planning or implementation; never use the previous implementation as proof of current state.
  Why: A missing KB index hid current implementation and dependency state at the start of the run.
  Check: Re-read the refreshed KB and verify each implementation claim against current source, HEAD, working-tree changes, and relevant tests.

- [L-002] agent: all | category: orchestration | status: RECURRING | seen: 2
  Rule: If a task crosses the implementer/test role boundary, explicitly hand test-only work to the tester and report the task's final tested status.
  Why: Test-only ownership remained at the implementer boundary and became a temporary blocker in separate runs.
  Check: Every test-only task names a tester handoff and its status is reconciled after the complete suite runs.

- [L-003] agent: tester | category: testing | status: active | seen: 1
  Rule: Confirm the selected virtual environment and repository-root import context before diagnosing collection or import failures; configure tests/conftest.py or pytest pythonpath explicitly when imports depend on it.
  Why: Repository imports were not guaranteed from pytest's invocation context.
  Check: Collection resolves app imports without an external working-directory or global-interpreter dependency.

- [L-004] agent: implementer | category: refactoring | status: active | seen: 1
  Rule: Keep tests and functions to 30 lines or fewer; extract setup, opt-in checks, environment loading, and lifespan exercises into named helpers before completion.
  Why: A live lifecycle test combined too many responsibilities and reached 47 lines.
  Check: Re-read changed test and function bodies and verify no function exceeds 30 lines.

- [L-006] agent: tester | category: tooling | status: active | seen: 1
  Rule: Resolve and use the uv executable or the project virtual-environment Python executable before running uv/module commands; do not invoke uv as an ordinary module from a bare Python.
  Why: The initial module command used the wrong executable model for uv-managed environment setup.
  Check: The exact command resolves `.venv` Python or `uv.exe`, and successful output proves the selected executable and environment.

- [L-007] agent: tester | category: testing | status: active | seen: 1
  Rule: Before asserting FastAPI route registration, materialize and inspect the app OpenAPI schema or app.routes when lazy router exposure may apply; assert observable HTTP/OpenAPI behavior rather than eager assumptions.
  Why: The route test assumed router exposure timing that did not match FastAPI/OpenAPI behavior.
  Check: The test explicitly builds OpenAPI or app routes before checking GET /health and public security metadata.

- [L-005] agent: tester | category: tooling | status: RECURRING | seen: 3
  Rule: Live external-service tests must require explicit opt-in plus complete non-placeholder credentials; skip with the exact missing prerequisite and never claim live startup or endpoint coverage.
  Why: Operator-provided PostgreSQL credentials and instance availability could not be established in the workspace across follow-ups.
  Check: The live test identifies opt-in status and missing variables; final evidence distinguishes passes, skips, live blockers, and never claims a live result without execution.

- [L-008] agent: implementer | category: implementation | status: active | seen: 1
  Rule: Catch only explicitly expected exception classes at health-check boundaries; never catch broad Exception for external dependency or pool failures, and verify RuntimeError propagation in a focused regression test.
  Why: A broad catch could mask unexpected programming errors and return a misleading unhealthy response.
  Check: The handler catch tuple names only the approved missing-pool, pool, and psycopg classes, and an unexpected RuntimeError test raises instead of receiving 503.

- [L-009] agent: all | category: tooling | status: active | seen: 1
  Rule: Separate repository-baseline format failures from changes made by the current run; do not edit unrelated formatting differences unless explicitly approved.
  Why: A repository-wide format check exposed pre-existing differences outside the health-run source and test files.
  Check: Report exact unrelated files and preserve a clean source/test change boundary before declaring refactor or test completion.
