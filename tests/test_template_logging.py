"""Focused failure-category and traceback logging tests."""

import logging
from typing import Any, cast
from uuid import uuid4

import pytest

from app.core.exceptions import (
    UNEXPECTED_INTERNAL_ERROR,
    AIProviderPermanentError,
    CommitConfirmedFailureError,
    DatabaseConflictError,
    RefinementExhaustedError,
    TemplateValidationError,
    TransactionRollbackError,
    categorize_template_failure,
)
from app.core.logging import ALLOWED_LOG_FIELDS, AllowlistedFormatter
from app.schemas.template_generation import TemplateGenerateRequest
from app.services.job_status_registry import job_status_registry
from app.services.template_generation import (
    TemplateGenerationService,
    execute_template_job,
)


@pytest.mark.parametrize(
    ("error", "category"),
    [
        (AIProviderPermanentError(), "provider_failure"),
        (TemplateValidationError(), "validation_failure"),
        (RefinementExhaustedError(), "refinement_failure"),
        (DatabaseConflictError(), "conflict_failure"),
        (TransactionRollbackError(), "rollback_failure"),
        (CommitConfirmedFailureError(), "commit_failure"),
    ],
)
def test_category_mapping_is_fixed(error: Exception, category: str) -> None:
    """Known custom exceptions map to fixed category values."""
    assert categorize_template_failure(error) == category


def test_unknown_category_mapping_is_unexpected() -> None:
    """Raw exceptions never expose exception text as category data."""
    assert (
        categorize_template_failure(RuntimeError("raw provider secret"))
        == UNEXPECTED_INTERNAL_ERROR
    )


def test_allowlist_excludes_payload_and_trace_fields() -> None:
    """Only structured allowlisted fields are formatter-visible."""
    forbidden = {
        "subject",
        "body",
        "body_html",
        "placeholders",
        "sql",
        "exception",
        "secret",
        "provider_response",
    }
    assert forbidden.isdisjoint(ALLOWED_LOG_FIELDS)
    assert "failure_category" in ALLOWED_LOG_FIELDS


def test_allowlisted_formatter_prints_structured_fields() -> None:
    """The formatter prints fixed fields and retains formatted traceback text."""
    record = logging.LogRecord(
        "app.services.template_generation",
        logging.ERROR,
        __file__,
        1,
        "Template job failed",
        (),
        None,
    )
    record.failure_category = "unexpected_internal_error"
    record.job_id = "fixed-job-id"
    record.status_category = "failed"
    formatted = AllowlistedFormatter(
        "%(levelname)s %(name)s %(message)s"
    ).format(record)
    assert "failure_category=unexpected_internal_error" in formatted
    assert "job_id=fixed-job-id" in formatted


@pytest.mark.asyncio
async def test_outer_wrapper_logs_one_detailed_traceback(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The outer catch logs one server traceback and absorbs the failure."""
    job_id = await run_outer_sentinel_wrapper(monkeypatch, caplog)
    assert_failed_template_status(job_id)
    assert_outer_sentinel_evidence(caplog)


async def run_outer_sentinel_wrapper(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> str:
    """Register and execute one sentinel failure through the outer wrapper."""
    job_id = str(uuid4())
    job_status_registry.register_accepted(job_id, "SUBSCRIPTION_EMAIL")
    monkeypatch.setattr(
        TemplateGenerationService,
        "execute_template_job",
        fail_template_job,
    )
    with caplog.at_level(
        logging.ERROR,
        logger="app.services.template_generation",
    ):
        await execute_template_job(
            job_id,
            TemplateGenerateRequest(
                template_name="SUBSCRIPTION_EMAIL",
                placeholders=["customer_name"],
            ),
            cast(Any, object()),
        )
    return job_id


async def fail_template_job(
    self: TemplateGenerationService,
    failed_job_id: str,
    request: TemplateGenerateRequest,
) -> None:
    """Raise the sentinel that exercises the outer wrapper."""
    raise RuntimeError("outer sentinel message")


def assert_failed_template_status(job_id: str) -> None:
    """Assert the outer wrapper reconciles the registry to failed."""
    assert job_status_registry.lookup(job_id) == {
        "template_name": "SUBSCRIPTION_EMAIL",
        "status": "failed",
    }


def assert_outer_sentinel_evidence(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Assert one detailed outer record and no inner traceback record."""
    outer = [
        record
        for record in caplog.records
        if record.getMessage()
        == "Template background job stopped after failure"
    ]
    inner = [
        record
        for record in caplog.records
        if record.getMessage() == "Template job failed"
    ]
    assert len(outer) == 1
    assert outer[0].exc_info is not None
    assert inner == []
    assert "Traceback (most recent call last)" in caplog.text
    assert "RuntimeError" in caplog.text
    assert "outer sentinel message" in caplog.text
