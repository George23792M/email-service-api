"""Tests for the public database-backed health endpoint."""

import logging
from unittest.mock import AsyncMock

import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from psycopg_pool import PoolClosed, PoolTimeout

from app.api.v1.endpoints.health import router


def make_health_app() -> FastAPI:
    """Build an isolated app with a fake pool and no live lifespan."""
    app = FastAPI()
    app.state.db_pool = object()
    app.include_router(router)
    return app


def test_health_database_success_returns_200(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A successful database check returns the exact healthy payload."""
    check_mock = AsyncMock()
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_db_connection",
        check_mock,
    )
    app = make_health_app()

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
    check_mock.assert_awaited_once_with(app.state.db_pool)


@pytest.mark.parametrize(
    "database_error",
    [
        AttributeError("missing db_pool attribute"),
        psycopg.OperationalError("postgresql://admin:secret@db.internal/email"),
        PoolTimeout("pool acquisition timed out"),
        PoolClosed("pool is closed"),
    ],
)
def test_health_database_failure_returns_503(
    monkeypatch: pytest.MonkeyPatch,
    database_error: Exception,
) -> None:
    """A representative database or pool exception returns a generic payload."""
    check_mock = AsyncMock(side_effect=database_error)
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_db_connection",
        check_mock,
    )
    app = make_health_app()

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy"}
    assert "secret" not in response.text
    assert "db.internal" not in response.text


def test_health_unexpected_exception_is_not_converted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An unexpected programming error remains visible for normal handling."""
    check_mock = AsyncMock(side_effect=RuntimeError("unexpected failure"))
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_db_connection",
        check_mock,
    )
    app = make_health_app()

    with pytest.raises(RuntimeError, match="unexpected failure"):
        with TestClient(app) as client:
            client.get("/health")


def test_health_missing_pool_returns_503(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing lifespan pool state produces unhealthy without an exception leak."""
    check_mock = AsyncMock()
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_db_connection",
        check_mock,
    )
    app = make_health_app()
    del app.state.db_pool

    with TestClient(app) as client:
        response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy"}
    check_mock.assert_not_awaited()


def test_health_success_log_is_fixed_and_safe(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Success logging contains fixed fields and no exception context."""
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_db_connection",
        AsyncMock(),
    )
    app = make_health_app()

    with caplog.at_level(
        logging.INFO,
        logger="app.api.v1.endpoints.health",
    ):
        with TestClient(app) as client:
            client.get("/health")

    record = next(
        item
        for item in caplog.records
        if item.getMessage() == "Database health check succeeded"
    )
    assert record.__dict__["component"] == "database"
    assert record.__dict__["health_status"] == "healthy"
    assert record.exc_info is None
    assert record.stack_info is None


def test_health_failure_log_is_fixed_and_safe(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Failure logging omits request and exception details."""
    check_mock = AsyncMock(
        side_effect=psycopg.OperationalError(
            "postgresql://admin:secret@db.internal/email"
        )
    )
    monkeypatch.setattr(
        "app.api.v1.endpoints.health.check_db_connection",
        check_mock,
    )
    app = make_health_app()

    with caplog.at_level(
        logging.ERROR,
        logger="app.api.v1.endpoints.health",
    ):
        with TestClient(app) as client:
            client.get("/health")

    _assert_fixed_failure_log(caplog)


def _assert_fixed_failure_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Assert the failure log has fixed fields and no sensitive details."""
    record = next(
        item
        for item in caplog.records
        if item.getMessage() == "Database health check failed"
    )
    assert record.__dict__["component"] == "database"
    assert record.__dict__["health_status"] == "unhealthy"
    assert record.exc_info is None
    assert record.stack_info is None
    assert "secret" not in caplog.text
    assert "db.internal" not in caplog.text


def test_health_route_is_registered_as_public_get() -> None:
    """The app route table exposes unauthenticated GET /health."""
    app = make_health_app()
    schema = app.openapi()
    operation = schema["paths"]["/health"]["get"]

    assert "security" not in operation
