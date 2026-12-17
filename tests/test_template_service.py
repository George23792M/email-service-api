"""Template service retry, rollback, and activation transaction tests."""

from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import psycopg
import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.core.exceptions import (
    CommitConfirmedFailureError,
    PermanentConflictOrActivationError,
    UnknownCommitOutcomeError,
)
from app.schemas.template_generation import TemplateGenerateRequest
from app.services.template_generation import TemplateGenerationService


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
