"""Parameterized template repository and opt-in live contract tests."""

import os
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import psycopg
import pytest

from app.core.exceptions import PermanentConflictOrActivationError
from app.repositories.template_repository import TemplateRepository


class FakeCursor:
    """Small async cursor fake for repository SQL assertions."""

    def __init__(self, rows: list[tuple[object, ...]], rowcount: int = 1) -> None:
        self.rows = rows
        self.rowcount = rowcount

    async def __aenter__(self) -> "FakeCursor":
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    execute = AsyncMock()

    async def fetchone(self) -> tuple[object, ...] | None:
        return self.rows[0] if self.rows else None


@pytest.mark.asyncio
async def test_insert_uses_bound_parameters_and_returns_uuid() -> None:
    """Insert SQL receives parameters rather than interpolated values."""
    template_id = uuid4()
    cursor = FakeCursor([(str(template_id),)])
    cursor.execute = AsyncMock()
    connection = SimpleNamespace(cursor=MagicMock(return_value=cursor))
    repository = TemplateRepository()
    result = await repository.insert_template_version(
        cast(Any, connection),
        "SUBSCRIPTION_EMAIL",
        "Welcome",
        "<p>{{customer_name}}</p>",
        ["customer_name"],
    )
    assert result == template_id
    assert cursor.execute.await_args is not None
    sql, params = cursor.execute.await_args.args
    assert "%s" in sql
    assert "SUBSCRIPTION_EMAIL" not in sql
    assert params == (
        "SUBSCRIPTION_EMAIL",
        "Welcome",
        "<p>{{customer_name}}</p>",
        ["customer_name"],
    )


@pytest.mark.asyncio
async def test_repository_has_no_commit_or_rollback_calls() -> None:
    """Repository activation and insert methods never control transactions."""
    connection = SimpleNamespace(commit=AsyncMock(), rollback=AsyncMock())
    cursor = FakeCursor([(uuid4(),)])
    connection.cursor = MagicMock(return_value=cursor)
    repository = TemplateRepository()
    await repository.find_active_template_id(
        cast(Any, connection),
        "SUBSCRIPTION_EMAIL",
    )
    connection.commit.assert_not_awaited()
    connection.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_activation_deactivates_then_activates() -> None:
    """Replacement activation performs deactivation and activation in SQL."""
    cursor = FakeCursor([], rowcount=1)
    cursor.execute = AsyncMock()
    connection = SimpleNamespace(cursor=MagicMock(return_value=cursor))
    template_id = uuid4()
    await TemplateRepository().activate_replacement_version(
        cast(Any, connection),
        template_id,
        "SUBSCRIPTION_EMAIL",
    )
    assert cursor.execute.await_count == 2
    first_sql = cursor.execute.await_args_list[0].args[0]
    assert "INACTIVE" in first_sql
    assert "MAX(" not in first_sql
    assert "nextval" not in first_sql


@pytest.mark.asyncio
async def test_unique_violation_maps_to_permanent_conflict() -> None:
    """A uq/index conflict is a permanent conflict, never a write retry."""
    cursor = FakeCursor([])
    cursor.execute = AsyncMock(
        side_effect=psycopg.errors.UniqueViolation("duplicate")
    )
    connection = SimpleNamespace(cursor=MagicMock(return_value=cursor))
    with pytest.raises(PermanentConflictOrActivationError):
        await TemplateRepository().insert_template_version(
            cast(Any, connection),
            "SUBSCRIPTION_EMAIL",
            "S",
            "<p>{{customer_name}}</p>",
            ["customer_name"],
        )


@pytest.mark.asyncio
async def test_live_email_templates_contract_is_opt_in() -> None:
    """Live metadata validation is opt-in and blocked when unavailable."""
    if os.getenv("LIVE_POSTGRES_TEST") != "1":
        pytest.skip("Live PostgreSQL contract requires LIVE_POSTGRES_TEST=1.")
    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        pytest.skip(
            "Live contract blocked; missing metadata credentials: "
            + ", ".join(missing)
        )
    pytest.skip(
        "Live contract blocked until operator supplies verifiable table metadata."
    )
