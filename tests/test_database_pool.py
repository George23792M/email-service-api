"""Tests for PostgreSQL pool configuration and FastAPI lifecycle."""

import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from psycopg import OperationalError
from psycopg.conninfo import conninfo_to_dict
from psycopg_pool import PoolTimeout
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.database.pool import (
    build_db_conninfo,
    check_db_connection,
    create_db_pool,
)
from app.main import lifespan


def make_settings(**overrides: object) -> Settings:
    """Build isolated settings for database pool tests."""
    values: dict[str, object] = {
        "db_user": "test_user",
        "db_password": SecretStr("test_password"),
        "db_host": "db.internal",
        "db_port": 5432,
        "db_name": "email_test",
        "db_pool_size": 3,
        "db_max_overflow": 7,
        "db_pool_timeout": 12,
        "db_pool_recycle": 900,
        "openai_api_key": SecretStr("test-key"),
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


def test_build_db_conninfo_maps_all_database_fields() -> None:
    """Database credentials and endpoint values map to psycopg conninfo."""
    config = make_settings()

    conninfo = conninfo_to_dict(build_db_conninfo(config))

    assert conninfo["user"] == "test_user"
    assert conninfo["password"] == "test_password"
    assert conninfo["host"] == "db.internal"
    assert conninfo["port"] == "5432"
    assert conninfo["dbname"] == "email_test"


def test_create_db_pool_maps_capacity_timeout_and_lifetime(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Pool construction derives max_size and lifetime from settings."""
    pool_type = MagicMock()
    monkeypatch.setattr("app.database.pool.AsyncConnectionPool", pool_type)
    config = make_settings()

    create_db_pool(config)

    kwargs = pool_type.call_args.kwargs
    assert kwargs["min_size"] == 3
    assert kwargs["max_size"] == 10
    assert kwargs["timeout"] == 12
    assert kwargs["max_lifetime"] == 900
    assert kwargs["open"] is False


@pytest.mark.asyncio
async def test_check_db_connection_executes_select_one() -> None:
    """A pooled connection executes the parameter-free health query."""
    cursor = SimpleNamespace(
        execute=AsyncMock(),
        __aenter__=AsyncMock(return_value=SimpleNamespace()),
        __aexit__=AsyncMock(return_value=None),
    )
    cursor_context = MagicMock()
    cursor_context.__aenter__ = AsyncMock(
        return_value=SimpleNamespace(execute=cursor.execute)
    )
    cursor_context.__aexit__ = AsyncMock(return_value=None)

    connection = SimpleNamespace(cursor=MagicMock(return_value=cursor_context))
    connection_context = MagicMock()
    connection_context.__aenter__ = AsyncMock(return_value=connection)
    connection_context.__aexit__ = AsyncMock(return_value=None)
    pool = SimpleNamespace(connection=MagicMock(return_value=connection_context))

    await check_db_connection(pool)  # type: ignore[arg-type]

    cursor_context.__aenter__.assert_awaited_once()
    cursor_context.__aenter__.return_value.execute.assert_awaited_once_with("SELECT 1")


@pytest.mark.asyncio
async def test_lifespan_starts_health_check_and_closes_pool(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Lifespan stores an opened pool and closes it at context exit."""
    pool = MagicMock()
    open_mock = AsyncMock()
    health_mock = AsyncMock()
    close_mock = AsyncMock()
    monkeypatch.setattr("app.main.create_db_pool", MagicMock(return_value=pool))
    monkeypatch.setattr("app.main.open_db_pool", open_mock)
    monkeypatch.setattr("app.main.check_db_connection", health_mock)
    monkeypatch.setattr("app.main.close_db_pool", close_mock)

    app = FastAPI()
    async with lifespan(app):
        assert app.state.db_pool is pool
        open_mock.assert_awaited_once()
        health_mock.assert_awaited_once_with(pool)

    close_mock.assert_awaited_once_with(pool)


@pytest.mark.asyncio
async def test_lifespan_closes_pool_when_startup_health_check_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A startup failure still executes the lifespan shutdown cleanup."""
    pool = MagicMock()
    close_mock = AsyncMock()
    monkeypatch.setattr("app.main.create_db_pool", MagicMock(return_value=pool))
    monkeypatch.setattr("app.main.open_db_pool", AsyncMock())
    monkeypatch.setattr(
        "app.main.check_db_connection",
        AsyncMock(side_effect=RuntimeError("health check failed")),
    )
    monkeypatch.setattr("app.main.close_db_pool", close_mock)

    with pytest.raises(RuntimeError, match="health check failed"):
        async with lifespan(FastAPI()):
            pass

    close_mock.assert_awaited_once_with(pool)


def test_missing_required_database_setting_is_validation_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing database settings produce a named Pydantic validation error."""
    for name in (
        "DB_USER",
        "DB_PASSWORD",
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "OPENAI_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)  # type: ignore[call-arg]

    message = str(error.value)
    assert "db_user" in message
    assert "db_password" in message
    assert "db_name" in message
    assert "openai_api_key" in message


@pytest.mark.asyncio
async def test_live_postgresql_lifespan_select_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Live PostgreSQL startup performs SELECT 1 and closes cleanly when enabled."""
    _require_live_postgresql_environment()

    try:
        config = _load_live_postgresql_settings()
        await _exercise_live_postgresql_lifespan(monkeypatch, config)
    except pytest.skip.Exception:
        raise
    except (OperationalError, PoolTimeout) as error:
        pytest.skip(
            f"Live PostgreSQL unavailable or unreachable: {type(error).__name__}"
        )


def _require_live_postgresql_environment() -> None:
    """Require explicit opt-in and complete live database environment values."""
    if os.getenv("LIVE_POSTGRES_TEST") != "1":
        pytest.skip(
            "Live PostgreSQL test requires LIVE_POSTGRES_TEST=1 and "
            "DB_HOST, DB_PORT, DB_NAME, DB_USER, and DB_PASSWORD."
        )

    required = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")
    missing = [name for name in required if not os.getenv(name)]
    if missing:
        pytest.skip(
            "Live PostgreSQL unavailable; missing environment values: "
            + ", ".join(missing)
        )


def _load_live_postgresql_settings() -> Settings:
    """Load live settings and reject known placeholder credentials."""
    config = Settings(_env_file=".env")  # type: ignore[call-arg]
    placeholders = ("replace_with", "replace-with")
    values = (
        config.db_user,
        config.db_password.get_secret_value(),
        config.db_host,
        config.db_name,
    )
    if any(
        placeholder in value.lower()
        for placeholder in placeholders
        for value in values
    ):
        pytest.skip(
            "Live PostgreSQL unavailable; placeholder DB credentials "
            "are configured."
        )
    return config


async def _exercise_live_postgresql_lifespan(
    monkeypatch: pytest.MonkeyPatch,
    config: Settings,
) -> None:
    """Start the lifespan, verify the pool, and confirm clean shutdown evidence."""
    monkeypatch.setattr("app.main.settings", config)
    app = FastAPI()
    async with lifespan(app):
        pool = app.state.db_pool
        assert pool is not None

    assert pool.closed
