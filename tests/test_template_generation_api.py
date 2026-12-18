"""Strict template-generation endpoint and error-mapping tests."""

from unittest.mock import AsyncMock
from uuid import uuid4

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
from app.services.job_status_registry import JobStatusRegistry, job_status_registry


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
    assert "failure_category" not in response.text
    assert "Traceback" not in response.text
    assert "Exception" not in response.text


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


def test_processing_status_returns_exact_shape() -> None:
    """An accepted job polled before persistence returns only processing fields."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    job_status_registry.mark_processing(job_id)
    app = make_template_app()
    with TestClient(app) as client:
        response = client.get(f"/api/v1/templates/generate/{job_id}")
    assert response.status_code == 200
    assert response.json() == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "processing",
    }


def test_completed_status_returns_exact_generated_shape() -> None:
    """A persisted job exposes exactly template name, status, subject, and body."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    job_status_registry.mark_completed(
        job_id,
        "SUBSCRIPTION_EMAIL",
        "Welcome",
        "<p>Hello</p>",
    )
    app = make_template_app()
    with TestClient(app) as client:
        response = client.get(f"/api/v1/templates/generate/{job_id}")
    assert response.status_code == 200
    assert response.json() == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "completed",
        "subject": "Welcome",
        "body": "<p>Hello</p>",
    }


def test_existing_failed_status_exposes_no_failure_or_generated_content() -> None:
    """An existing failed job returns the exact two-field failed contract."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    job_status_registry.mark_failed(job_id, "SUBSCRIPTION_EMAIL")
    app = make_template_app()
    with TestClient(app) as client:
        response = client.get(f"/api/v1/templates/generate/{job_id}")
    assert response.status_code == 200
    assert response.json() == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "failed",
    }
    assert "subject" not in response.text
    assert "body" not in response.text
    assert "secret" not in response.text
    assert "failure_category" not in response.text
    assert "Traceback" not in response.text


@pytest.mark.parametrize("job_id", ["not-a-uuid", str(uuid4())])
def test_unknown_or_malformed_job_has_exact_not_found_shape(job_id: str) -> None:
    """Unknown and malformed opaque IDs share the client-safe 404 contract."""
    app = make_template_app()
    with TestClient(app) as client:
        response = client.get(f"/api/v1/templates/generate/{job_id}")
    assert response.status_code == 404
    assert response.json() == {
        "code": "TEMPLATE_JOB_NOT_FOUND",
        "detail": "Template generation job not found.",
    }


def test_unexpected_status_lookup_failure_has_exact_500_shape(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unexpected registry failures become a generic internal 500."""
    def fail_lookup(job_id: str) -> dict[str, str]:
        raise RuntimeError("secret registry detail")

    monkeypatch.setattr(job_status_registry, "lookup", fail_lookup)
    app = make_template_app()
    with TestClient(app) as client:
        response = client.get(
            f"/api/v1/templates/generate/{uuid4()}"
        )
    assert response.status_code == 500
    assert response.json() == {
        "code": "INTERNAL_ERROR",
        "detail": "Internal server error.",
    }
    assert "secret" not in response.text


def test_registry_completed_transition_keeps_exact_allowlist() -> None:
    """Unit registry completion retains only subject and body after success."""
    registry = JobStatusRegistry()
    job_id = str(uuid4())
    registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    assert registry.lookup(job_id)["status"] == "accepted"
    registry.mark_processing(job_id)
    assert registry.lookup(job_id) == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "processing",
    }
    registry.mark_completed(job_id, "SUBSCRIPTION_EMAIL", "S", "<p>B</p>")
    assert registry.lookup(job_id) == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "completed",
        "subject": "S",
        "body": "<p>B</p>",
    }
