File                Responsiblity
pyproject.toml      Project metadata and dependency declarations. 
uv.lock             Lock dependency versions. 
requirements.txt    Export dependencies for deployment. 

## PostgreSQL configuration

The FastAPI application opens an asynchronous PostgreSQL connection pool during
startup and requires `SELECT 1` to succeed before the application becomes ready.
The pool is closed during application shutdown.

Provide these variable names through an ignored `.env` file or process
environment:

- `DB_USER`
- `DB_PASSWORD`
- `DB_HOST`
- `DB_PORT`
- `DB_NAME`
- `DB_POOL_SIZE`
- `DB_MAX_OVERFLOW`
- `DB_POOL_TIMEOUT`
- `DB_POOL_RECYCLE`
- `DB_RETRY_ATTEMPTS`
- `DB_RETRY_MIN_SECONDS`
- `DB_RETRY_MAX_SECONDS`
- `DB_RETRY_MULTIPLIER`

Live PostgreSQL connectivity requires operator-provided credentials and cannot
be verified with placeholder or missing database settings.

To run the opt-in live startup test, set `LIVE_POSTGRES_TEST=1` and provide
`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, and `DB_PASSWORD` through the
ignored `.env` file or process environment. The test opens the application
lifespan, executes `SELECT 1`, and verifies pool shutdown.

## Template generation

`POST /api/v1/templates/generate` accepts only `template_name` and
`placeholders`. `SUBSCRIPTION_EMAIL` accepts a subset of
`customer_name`, `subscription_date`, and `product_name`.
`UNSUBSCRIPTION_EMAIL` accepts a subset of `customer_name`,
`unsubscribe_date`, and `support_email`. Repeated, unsupported, or dictionary
placeholder values are rejected. The 202 response contains only `job_id`,
`template_name`, and `status`.

Execution uses FastAPI `BackgroundTasks` and is process-local and nondurable.
Restarts lose pending tasks and any in-memory status. There is no distributed
or durable job tracking. `job_id` is correlation-only and does not provide
duplicate prevention across separate requests. The existing table contract has
no idempotency column.

POST `202 Accepted` means only that a valid request was accepted and scheduled;
it does not mean provider connectivity or generation succeeded. An HTTP 200
response from the OpenAI provider is connectivity success only. Use job status
polling for the actual workflow result. Workflow, validation, refinement
exhaustion, and persistence failures mark the process-local job as `failed`
and are contained by the background-task boundary; they do not re-enter or
replace the already-issued HTTP 202 response.

Use `GET /api/v1/templates/generate/{job_id}` to poll a job created on this
process. Processing returns exactly `template_name` and `status="processing"`.
Completed returns exactly `template_name`, `status="completed"`, `subject`, and
`body`. Failed returns exactly `template_name` and `status="failed"` and never
returns generated content or exception details. Unknown or malformed job IDs
return the stable 404 contract `TEMPLATE_JOB_NOT_FOUND`.

This status registry is process-local and bounded; it is lost on process restart
and is not shared across multiple workers or replicas. Status polling does not
query PostgreSQL. Live status is therefore unavailable after restart or on a
different worker. FastAPI `BackgroundTasks`, PostgreSQL, provider calls, DDL,
idempotency, queues, caching, and durable status storage remain separate
concerns; this feature adds no migrations or durable queue mechanism.

The approved `email_templates` contract includes `id UUID`,
`template_name varchar(100)`, `version int`, `subject text`, `body_html text`,
`placeholders text[]`, `status varchar(20)`, and `cre_ts timestamptz`, plus
`uq(template_name, version)` and a partial active-name uniqueness index.
Migration and DDL ownership are excluded. Actual live table metadata must be
verified before live integration. Version assignment is DDL/application-owned;
the application never calculates or selects a next version.

`AI_RETRY_ATTEMPTS`, `DB_COMMIT_RETRY_ATTEMPTS`, `DB_RETRY_ATTEMPTS`, and
`MAX_REFINEMENT_COUNT` are typed settings. Attempt fields and refinement count
are bounded from 1 to 3 with a safe default of 3. Only confirmed commit failures
are retried after a successful service-owned rollback, using the same already
generated payload and never rerunning AI generation. Unknown commit outcomes,
insert conflicts, activation failures, and rollback failures are not retried or
resubmitted.

`OPENAI_API_KEY` is required as a Pydantic `SecretStr`; `OPENAI_MODEL` is required
from the environment with no source default. Neither is logged or returned.
`LOG_LEVEL` controls server-side project logging. Template and transaction logs
use fixed messages and allowlisted structured fields. Background template
failures print a complete Python traceback on the server once, including exception
type and message; provider/database exception chains may naturally contain
provider or database text. Subject, body, placeholders, SQL text, credentials,
secrets, and raw provider or database payload fields are never written manually
to logs or status snapshots. Clients receive generic stable error codes and strict
`202 Accepted`/polling response shapes rather than server traceback or failure
details.
