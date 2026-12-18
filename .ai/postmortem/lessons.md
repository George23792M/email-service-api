- [L-001] agent: project-analyzer | category: kb | status: RECURRING | seen: 3
  Rule: Before and after KB refresh, run git rev-parse HEAD and git status, reconcile the KB Commit and changed-file set, and re-read the refreshed entries; never report planning context or claim a refresh while any repository identity mismatch remains unresolved.
  Why: A missing KB index hid current implementation and dependency state at the start of the run.
  Check: Re-read the refreshed KB and verify its Commit and implementation claims against current git rev-parse HEAD, git status, source, working-tree changes, and relevant tests.

- [L-002] agent: all | category: orchestration | status: RECURRING | seen: 2
  Rule: If a task crosses the implementer/test role boundary, explicitly hand test-only work to the tester and report the task's final tested status.
  Why: Test-only ownership remained at the implementer boundary and became a temporary blocker in separate runs.
  Check: Every test-only task names a tester handoff and its status is reconciled after the complete suite runs.

- [L-003] agent: tester | category: testing | status: active | seen: 1
  Rule: Confirm the selected virtual environment and repository-root import context before diagnosing collection or import failures; configure tests/conftest.py or pytest pythonpath explicitly when imports depend on it.
  Why: Repository imports were not guaranteed from pytest's invocation context.
  Check: Collection resolves app imports without an external working-directory or global-interpreter dependency.

- [L-004] agent: implementer | category: refactoring | status: RECURRING | seen: 4
  Rule: Before completion, count every changed source function and test function; keep each at 30 lines or fewer and extract setup, execution, assertion, opt-in, environment, lifespan, and external-service steps into named helpers before refactor review. Re-count after every split and report the longest changed function and line count.
  Why: Changed test and implementation bodies repeatedly combined distinct responsibilities and exceeded the 30-line limit.
  Check: Measure changed source and test bodies before the task is done; report zero over-30-line results or split them and re-count before refactor review.

- [L-006] agent: tester | category: tooling | status: active | seen: 1
  Rule: Resolve and use the uv executable or the project virtual-environment Python executable before running uv/module commands; do not invoke uv as an ordinary module from a bare Python.
  Why: The initial module command used the wrong executable model for uv-managed environment setup.
  Check: The exact command resolves `.venv` Python or `uv.exe`, and successful output proves the selected executable and environment.

- [L-007] agent: tester | category: testing | status: active | seen: 1
  Rule: Before asserting FastAPI route registration, materialize and inspect the app OpenAPI schema or app.routes when lazy router exposure may apply; assert observable HTTP/OpenAPI behavior rather than eager assumptions.
  Why: The route test assumed router exposure timing that did not match FastAPI/OpenAPI behavior.
  Check: The test explicitly builds OpenAPI or app routes before checking GET /health and public security metadata.

- [L-005] agent: tester | category: tooling | status: RECURRING | seen: 6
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

- [L-010] agent: all | category: refactoring | status: RECURRING | seen: 2
  Rule: Run warning-visible tests and remove deprecations in changed code; use the framework-version-compatible API instead of deprecated aliases.
  Why: Starlette 422 deprecation warnings remained until final refactor review and the project already encountered deprecated compatibility APIs.
  Check: Test output has no warnings from changed files, and changed status/API calls use the locked framework's current symbol.

- [L-011] agent: tester | category: testing | status: active | seen: 1
  Rule: When testing FastAPI endpoints that schedule work, mock or replace every external/background callable before issuing the request and assert only the isolated scheduling boundary.
  Why: A test accidentally crossed the endpoint boundary and invoked a real background task.
  Check: Run the endpoint test and verify no real provider, database, queue, or background side effect occurs.

- [L-012] agent: all | category: orchestration | status: active | seen: 1
  Rule: Before completing a pipeline, reconcile the plan overall status and every task status from final evidence; use done only when all implementation tasks are done/tested as applicable and no unresolved task contradicts the summary.
  Why: The terminal summary marked the plan done without updating T1-T8 from pending to their final states.
  Check: Re-read the plan and verify overall status agrees with task statuses and the final test/live evidence.
