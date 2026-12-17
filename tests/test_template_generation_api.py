"""Strict template-generation endpoint and error-mapping tests."""

from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.v1.endpoints import templates as template_endpoint
from app.core.exceptions import (
    AIProviderPermanentError,
    PermanentConflictOrActivationError,
    RefinementExhaustedError,
    TransactionRollbackError,
    UnknownCommitOutcomeError,
    register_exception_handlers,
)
from app.schemas.template_generation import TemplateGenerateRequest


def make_template_app() -> FastAPI:
    """Build an isolated template app without the production lifespan."""
    app = FastAPI()
    app.state.db_pool = object()
    register_exception_handlers(app)
    app.include_router(template_endpoint.router)
    return app


@pytest.mark.parametrize(
    ("template_name", "placeholders"),
    [
        ("SUBSCRIPTION_EMAIL", ["customer_name"]),
        (
            "SUBSCRIPTION_EMAIL",
            ["customer_name", "subscription_date", "product_name"],
        ),
        ("UNSUBSCRIPTION_EMAIL", ["customer_name", "support_email"]),
    ],
)
def test_valid_request_returns_exact_202_shape(
    template_name: str,
    placeholders: list[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Supported subsets return only the three-field 202 contract."""
    monkeypatch.setattr(template_endpoint, "execute_template_job", AsyncMock())
    app = make_template_app()
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/templates/generate",
            json={"template_name": template_name, "placeholders": placeholders},
        )
    assert response.status_code == 202
    assert set(response.json()) == {"job_id", "template_name", "status"}
    assert response.json()["template_name"] == template_name
    assert response.json()["status"] == "accepted"


@pytest.mark.parametrize(
    "payload",
    [
        {"template_name": "UNKNOWN", "placeholders": ["customer_name"]},
        {"template_name": "SUBSCRIPTION_EMAIL", "placeholders": ["bad_name"]},
        {"template_name": "SUBSCRIPTION_EMAIL", "placeholders": ["customer_name"] * 2},
        {"template_name": "SUBSCRIPTION_EMAIL", "placeholders": {"customer_name": "A"}},
        {
            "template_name": "SUBSCRIPTION_EMAIL",
            "placeholders": ["customer_name"],
            "subject": "x",
        },
        {"template_name": "SUBSCRIPTION_EMAIL", "body_html": "<p>x</p>"},
    ],
)
def test_invalid_request_returns_generic_422(payload: dict[str, object]) -> None:
    """Invalid structure and unknown fields never echo submitted values."""
    app = make_template_app()
    with TestClient(app) as client:
        response = client.post("/api/v1/templates/generate", json=payload)
    assert response.status_code == 422
    assert response.json() == {"code": "INVALID_REQUEST", "detail": "Invalid request."}


def test_background_task_receives_job_request_and_pool(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The endpoint schedules exactly job_id, request, and app pool."""
    job = AsyncMock()
    monkeypatch.setattr(template_endpoint, "execute_template_job", job)
    app = make_template_app()
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/templates/generate",
            json={
                "template_name": "SUBSCRIPTION_EMAIL",
                "placeholders": ["customer_name"],
            },
        )
    assert response.status_code == 202
    assert job.await_args is not None
    args = job.await_args.args
    assert args[0] == response.json()["job_id"]
    assert isinstance(args[1], TemplateGenerateRequest)
    assert args[2] is app.state.db_pool


@pytest.mark.parametrize(
    ("error", "code", "status_code"),
    [
        (AIProviderPermanentError(), "AI_PROVIDER_ERROR", 502),
        (
            RefinementExhaustedError(),
            "TEMPLATE_REFINEMENT_EXHAUSTED",
            422,
        ),
        (
            PermanentConflictOrActivationError(),
            "TEMPLATE_CONFLICT",
            409,
        ),
        (
            TransactionRollbackError(),
            "TEMPLATE_TRANSACTION_ROLLBACK_FAILED",
            500,
        ),
        (
            UnknownCommitOutcomeError(),
            "TEMPLATE_COMMIT_OUTCOME_UNKNOWN",
            500,
        ),
    ],
)
def test_custom_error_mappings_are_client_safe(
    error: Exception,
    code: str,
    status_code: int,
) -> None:
    """Custom failures return fixed codes without raw exception details."""
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/failure")
    async def failure() -> None:
        raise error

    with TestClient(app) as client:
        response = client.get("/failure")
    assert response.status_code == status_code
    assert response.json()["code"] == code
    assert "secret" not in response.text


def test_placeholder_validator_rejects_wrong_template_subset() -> None:
    """Direct Pydantic construction enforces exact template allowlists."""
    with pytest.raises(ValidationError):
        TemplateGenerateRequest(
            template_name="UNSUBSCRIPTION_EMAIL",
            placeholders=["subscription_date"],
        )
