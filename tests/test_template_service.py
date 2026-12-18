"""Template service retry, rollback, and activation transaction tests."""

import logging
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import psycopg
import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.exceptions import (
    AIProviderPermanentError,
    CommitConfirmedFailureError,
    PermanentConflictOrActivationError,
    RefinementExhaustedError,
    TransactionRollbackError,
    UnknownCommitOutcomeError,
)
from app.schemas.template_generation import TemplateGenerateRequest
from app.services.job_status_registry import job_status_registry
from app.services.template_generation import (
    TemplateGenerationService,
    execute_template_job,
)


def make_settings(**overrides: object) -> Settings:
    """Build isolated service settings."""
    values: dict[str, object] = {
        "db_user": "test",
        "db_password": SecretStr("test"),
        "db_name": "test",
        "openai_api_key": SecretStr("test-key"),
        "openai_model": "test-model",
        "db_commit_retry_attempts": 3,
    }
    values.update(overrides)
    return Settings(  # type: ignore[call-arg]
        _env_file=None,
        **cast(Any, values),
    )


def make_request() -> TemplateGenerateRequest:
    """Build a valid subscription request."""
    return TemplateGenerateRequest(
        template_name="SUBSCRIPTION_EMAIL",
        placeholders=["customer_name"],
    )


def make_connection_context(connection: object) -> object:
    """Build an async pool connection context."""
    context = MagicMock()
    context.__aenter__ = AsyncMock(return_value=connection)
    context.__aexit__ = AsyncMock(return_value=None)
    return context


def make_background_status_service(
    monkeypatch: pytest.MonkeyPatch,
    generated: dict[str, object],
) -> tuple[TemplateGenerationService, str]:
    """Build a registered service with an isolated workflow result."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    service = TemplateGenerationService(
        cast(Any, object()),
        cast(Any, object()),
        make_settings(),
    )
    monkeypatch.setattr(
        service,
        "_run_workflow",
        AsyncMock(return_value=generated),
    )
    return service, job_id


def assert_failed_status(job_id: str) -> None:
    """Assert only the strict process-local failed snapshot."""
    assert job_status_registry.lookup(job_id) == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "failed",
    }


def assert_one_outer_traceback(
    caplog: pytest.LogCaptureFixture,
    sentinel: str,
) -> None:
    """Assert one server traceback record and no duplicate outer log."""
    assert sentinel in caplog.text
    outer = [
        record
        for record in caplog.records
        if record.getMessage() == "Template background job stopped after failure"
    ]
    assert len(outer) == 1
    assert outer[0].exc_info is not None


def assert_inner_and_outer_traceback_records(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Assert category-only inner and detailed single outer records."""
    inner = [
        record
        for record in caplog.records
        if record.getMessage() == "Template job failed"
    ]
    outer = [
        record
        for record in caplog.records
        if record.getMessage() == "Template background job stopped after failure"
    ]
    assert len(inner) == 1
    assert inner[0].exc_info is None
    assert len(outer) == 1
    assert outer[0].exc_info is not None


async def assert_processing_during_persistence(
    persist_job_id: str,
    request: TemplateGenerateRequest,
    generated: dict[str, object],
) -> None:
    """Verify processing status remains visible during persistence."""
    snapshot = job_status_registry.lookup(persist_job_id)
    assert snapshot["status"] == "processing"


@pytest.mark.asyncio
async def test_confirmed_commit_failure_retries_same_payload_after_rollback() -> None:
    """Confirmed commit failures rollback and retry DB attempts, not AI."""
    config = make_settings(db_commit_retry_attempts=2)
    connection = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    connection.commit.side_effect = CommitConfirmedFailureError
    pool = SimpleNamespace(connection=MagicMock(
        side_effect=[
            make_connection_context(connection),
            make_connection_context(connection),
        ]
    ))
    repository = SimpleNamespace(
        find_active_template_id=AsyncMock(return_value=None),
        insert_template_version=AsyncMock(return_value=uuid4()),
        activate_initial_version=AsyncMock(),
    )
    service = TemplateGenerationService(
        cast(Any, pool),
        cast(Any, repository),
        config,
    )
    with pytest.raises(CommitConfirmedFailureError):
        await service._persist_generated(
            "job-1",
            make_request(),
            {"subject": "S", "body_html": "<p>{{customer_name}}</p>"},
        )
    assert connection.rollback.await_count == 2
    assert pool.connection.call_count == 2
    assert repository.insert_template_version.await_count == 2


@pytest.mark.asyncio
async def test_unknown_commit_outcome_is_not_retried() -> None:
    """An unknown commit result performs one write and no resubmission."""
    config = make_settings(db_commit_retry_attempts=3)
    connection = SimpleNamespace(
        commit=AsyncMock(side_effect=UnknownCommitOutcomeError()),
        rollback=AsyncMock(),
    )
    pool = SimpleNamespace(
        connection=MagicMock(return_value=make_connection_context(connection))
    )
    repository = SimpleNamespace(
        find_active_template_id=AsyncMock(return_value=None),
        insert_template_version=AsyncMock(return_value=uuid4()),
        activate_initial_version=AsyncMock(),
    )
    service = TemplateGenerationService(
        cast(Any, pool),
        cast(Any, repository),
        config,
    )
    with pytest.raises(UnknownCommitOutcomeError):
        await service._persist_generated(
            "job-1",
            make_request(),
            {"subject": "S", "body_html": "<p>{{customer_name}}</p>"},
        )
    assert pool.connection.call_count == 1
    repository.insert_template_version.assert_awaited_once()
    connection.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_permanent_conflict_attempts_one_write_and_no_ai_rerun() -> None:
    """Permanent insert conflict rolls back once and does not rerun workflow."""
    config = make_settings()
    connection = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    pool = SimpleNamespace(
        connection=MagicMock(return_value=make_connection_context(connection))
    )
    repository = SimpleNamespace(
        find_active_template_id=AsyncMock(return_value=None),
        insert_template_version=AsyncMock(
            side_effect=PermanentConflictOrActivationError()
        ),
    )
    service = TemplateGenerationService(
        cast(Any, pool),
        cast(Any, repository),
        config,
    )
    with pytest.raises(PermanentConflictOrActivationError):
        await service._persist_generated(
            "job-1",
            make_request(),
            {"subject": "S", "body_html": "<p>{{customer_name}}</p>"},
        )
    assert pool.connection.call_count == 1
    repository.insert_template_version.assert_awaited_once()
    connection.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_initial_activation_is_separate_from_replacement() -> None:
    """A row with no active template uses initial activation only."""
    connection = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    pool = SimpleNamespace(
        connection=MagicMock(return_value=make_connection_context(connection))
    )
    template_id = uuid4()
    repository = SimpleNamespace(
        find_active_template_id=AsyncMock(return_value=None),
        insert_template_version=AsyncMock(return_value=template_id),
        activate_initial_version=AsyncMock(),
        activate_replacement_version=AsyncMock(),
    )
    service = TemplateGenerationService(
        cast(Any, pool),
        cast(Any, repository),
        make_settings(),
    )
    await service._persist_generated(
        "job-1",
        make_request(),
        {"subject": "S", "body_html": "<p>{{customer_name}}</p>"},
    )
    repository.activate_initial_version.assert_awaited_once()
    repository.activate_replacement_version.assert_not_awaited()


@pytest.mark.asyncio
async def test_rollback_failure_stops_database_retry() -> None:
    """Failed explicit rollback maps to rollback error and no retry."""
    connection = SimpleNamespace(
        commit=AsyncMock(side_effect=CommitConfirmedFailureError()),
        rollback=AsyncMock(side_effect=psycopg.OperationalError("rollback secret")),
    )
    pool = SimpleNamespace(
        connection=MagicMock(return_value=make_connection_context(connection))
    )
    repository = SimpleNamespace(
        find_active_template_id=AsyncMock(return_value=None),
        insert_template_version=AsyncMock(return_value=uuid4()),
        activate_initial_version=AsyncMock(),
    )
    service = TemplateGenerationService(
        cast(Any, pool),
        cast(Any, repository),
        make_settings(db_commit_retry_attempts=3),
    )
    from app.core.exceptions import TransactionRollbackError

    with pytest.raises(TransactionRollbackError):
        await service._persist_with_confirmed_commit_retries(
            "job-1",
            "SUBSCRIPTION_EMAIL",
            "S",
            "<p>{{customer_name}}</p>",
            ["customer_name"],
        )
    assert pool.connection.call_count == 1


@pytest.mark.asyncio
async def test_successful_background_execution_completes_after_persistence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Status becomes completed only after persisted workflow output succeeds."""
    service, job_id = make_background_status_service(
        monkeypatch,
        {
            "subject": "Welcome",
            "body_html": "<p>{{customer_name}}</p>",
        },
    )
    monkeypatch.setattr(
        service,
        "_persist_generated",
        assert_processing_during_persistence,
    )
    await service.execute_template_job(job_id, make_request())
    assert job_status_registry.lookup(job_id) == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "completed",
        "subject": "Welcome",
        "body": "<p>{{customer_name}}</p>",
    }


@pytest.mark.parametrize(
    "error",
    [
        CommitConfirmedFailureError(),
        UnknownCommitOutcomeError(),
        TransactionRollbackError(),
        PermanentConflictOrActivationError(),
        psycopg.OperationalError("database secret"),
        RuntimeError("unexpected secret"),
    ],
)
@pytest.mark.asyncio
async def test_database_and_unexpected_failures_set_failed_status(
    error: Exception,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Persistence failures set failed status and retain no content or exception."""
    service, job_id = make_background_status_service(
        monkeypatch,
        {
            "subject": "secret subject",
            "body_html": "<script>secret body</script>",
        },
    )
    monkeypatch.setattr(
        service,
        "_persist_generated",
        AsyncMock(side_effect=error),
    )
    with pytest.raises(type(error)):
        await service.execute_template_job(job_id, make_request())
    snapshot = job_status_registry.lookup(job_id)
    assert snapshot == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "failed",
    }
    assert "subject" not in snapshot
    assert "body" not in snapshot
    assert "secret" not in str(snapshot)


@pytest.mark.asyncio
async def test_mapped_application_failure_sets_failed_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A mapped provider failure fails safely without generated content."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    service = TemplateGenerationService(
        cast(Any, object()),
        cast(Any, object()),
        make_settings(),
    )
    monkeypatch.setattr(
        service,
        "_run_workflow",
        AsyncMock(side_effect=AIProviderPermanentError("provider secret")),
    )
    with pytest.raises(AIProviderPermanentError):
        await service.execute_template_job(job_id, make_request())
    assert job_status_registry.lookup(job_id) == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "failed",
    }


@pytest.mark.asyncio
async def test_outer_background_wrapper_absorbs_refinement_exhaustion(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Refinement exhaustion becomes failed status and never escapes 202."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")

    async def fail_service_job(
        service: TemplateGenerationService,
        failed_job_id: str,
        request: TemplateGenerateRequest,
    ) -> None:
        raise RefinementExhaustedError("critic secret")

    monkeypatch.setattr(
        TemplateGenerationService,
        "execute_template_job",
        fail_service_job,
    )
    await execute_template_job(job_id, make_request(), cast(Any, object()))
    assert_failed_status(job_id)
    assert_one_outer_traceback(caplog, "critic secret")


@pytest.mark.asyncio
async def test_outer_background_wrapper_absorbs_persistence_failure(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Persistence failure sets failed status and never escapes the wrapper."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    monkeypatch.setattr(
        TemplateGenerationService,
        "_run_workflow",
        AsyncMock(return_value={
            "subject": "secret subject",
            "body_html": "<p>secret body</p>",
        }),
    )
    monkeypatch.setattr(
        TemplateGenerationService,
        "_persist_generated",
        AsyncMock(side_effect=RuntimeError("database secret")),
    )

    await execute_template_job(job_id, make_request(), cast(Any, object()))

    assert_failed_status(job_id)
    assert "Traceback (most recent call last)" in caplog.text
    assert "RuntimeError" in caplog.text
    assert "database secret" in caplog.text
    assert_inner_and_outer_traceback_records(caplog)


def test_inner_failure_log_is_category_only(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Inner service logging has fixed category and no traceback."""
    service = TemplateGenerationService(
        cast(Any, object()),
        cast(Any, object()),
        make_settings(),
    )
    with caplog.at_level(
        logging.ERROR,
        logger="app.services.template_generation",
    ):
        service._log_job_failed(
            "fixed-job-id",
            "SUBSCRIPTION_EMAIL",
            RuntimeError("sentinel raw error"),
        )
    record = next(
        item
        for item in caplog.records
        if item.getMessage() == "Template job failed"
    )
    assert record.exc_info is None
    assert record.stack_info is None
    assert cast(Any, record).failure_category == "unexpected_internal_error"
    assert "Traceback" not in caplog.text
