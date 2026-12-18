"""Custom application exceptions and stable HTTP handlers."""

from typing import Any, cast

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError as FastAPIRequestValidationError
from fastapi.responses import JSONResponse


class EmailTemplateError(Exception):
    """Base exception for template generation failures."""


class RequestValidationError(EmailTemplateError):
    """Request payload validation failure."""


class UnsupportedTemplateError(EmailTemplateError):
    """Unsupported template name."""


class UnsupportedPlaceholderError(EmailTemplateError):
    """Unsupported placeholder name or duplicate placeholder."""


class AIProviderTransientError(EmailTemplateError):
    """Transient provider failure."""


class AIProviderPermanentError(EmailTemplateError):
    """Permanent provider failure."""


class TemplateValidationError(EmailTemplateError):
    """Generated content failed deterministic validation."""


class RefinementExhaustedError(EmailTemplateError):
    """Critic never accepted generated content within the limit."""


class CommitConfirmedFailureError(EmailTemplateError):
    """The database reported a confirmed commit failure."""


class DatabaseConflictError(EmailTemplateError):
    """Database uniqueness or activation conflict."""


class PermanentConflictOrActivationError(DatabaseConflictError):
    """Permanent insert, conflict, or activation failure."""


class TransactionRollbackError(EmailTemplateError):
    """The service could not complete a transaction rollback."""


class UnknownCommitOutcomeError(EmailTemplateError):
    """The commit result could not be confirmed safely."""


class InternalFailureError(EmailTemplateError):
    """Unexpected internal failure."""


class TemplateJobNotFoundError(EmailTemplateError):
    """Template generation job lookup did not find a known job."""


PROVIDER_FAILURE = "provider_failure"
VALIDATION_FAILURE = "validation_failure"
REFINEMENT_FAILURE = "refinement_failure"
CONFLICT_FAILURE = "conflict_failure"
ROLLBACK_FAILURE = "rollback_failure"
COMMIT_FAILURE = "commit_failure"
UNEXPECTED_INTERNAL_ERROR = "unexpected_internal_error"


AI_PROVIDER_FAILURE = PROVIDER_FAILURE
TEMPLATE_VALIDATION_FAILURE = VALIDATION_FAILURE
TEMPLATE_REFINEMENT_FAILURE = REFINEMENT_FAILURE
TEMPLATE_CONFLICT_FAILURE = CONFLICT_FAILURE
TEMPLATE_ROLLBACK_FAILURE = ROLLBACK_FAILURE
TEMPLATE_COMMIT_FAILURE = COMMIT_FAILURE
PROVIDER_FAILURE_CATEGORY = PROVIDER_FAILURE
VALIDATION_FAILURE_CATEGORY = VALIDATION_FAILURE
REFINEMENT_FAILURE_CATEGORY = REFINEMENT_FAILURE
CONFLICT_FAILURE_CATEGORY = CONFLICT_FAILURE
ROLLBACK_FAILURE_CATEGORY = ROLLBACK_FAILURE
COMMIT_FAILURE_CATEGORY = COMMIT_FAILURE
UNEXPECTED_INTERNAL_ERROR_CATEGORY = UNEXPECTED_INTERNAL_ERROR


def categorize_template_failure(error: BaseException) -> str:
    """Map exceptions to fixed, allowlisted template failure categories."""
    if isinstance(error, (AIProviderTransientError, AIProviderPermanentError)):
        return PROVIDER_FAILURE
    if isinstance(error, TemplateValidationError):
        return VALIDATION_FAILURE
    if isinstance(error, RefinementExhaustedError):
        return REFINEMENT_FAILURE
    if isinstance(error, (DatabaseConflictError, PermanentConflictOrActivationError)):
        return CONFLICT_FAILURE
    if isinstance(error, TransactionRollbackError):
        return ROLLBACK_FAILURE
    if isinstance(
        error,
        (
            CommitConfirmedFailureError,
            UnknownCommitOutcomeError,
        ),
    ):
        return COMMIT_FAILURE
    return UNEXPECTED_INTERNAL_ERROR


def _error_response(code: str, detail: str, status_code: int) -> JSONResponse:
    """Build a generic client-safe error response."""
    return JSONResponse(
        status_code=status_code, content={"code": code, "detail": detail}
    )


def register_exception_handlers(app: FastAPI) -> None:
    """Register stable exception mappings for the application."""
    _register_request_handlers(app)
    _register_ai_handlers(app)
    _register_transaction_handlers(app)
    app.add_exception_handler(
        TemplateJobNotFoundError,
        cast(Any, _template_job_not_found_handler),
    )
    app.add_exception_handler(
        InternalFailureError,
        cast(Any, _internal_handler),
    )


def _register_request_handlers(app: FastAPI) -> None:
    """Register request and domain validation handlers."""
    app.add_exception_handler(
        FastAPIRequestValidationError,
        cast(Any, _request_validation_handler),
    )
    app.add_exception_handler(
        UnsupportedTemplateError,
        cast(Any, _unsupported_template_handler),
    )
    app.add_exception_handler(
        UnsupportedPlaceholderError,
        cast(Any, _unsupported_placeholder_handler),
    )


def _register_ai_handlers(app: FastAPI) -> None:
    """Register AI and refinement handlers."""
    app.add_exception_handler(
        AIProviderTransientError,
        cast(Any, _ai_unavailable_handler),
    )
    app.add_exception_handler(AIProviderPermanentError, cast(Any, _ai_error_handler))
    app.add_exception_handler(TemplateValidationError, cast(Any, _validation_handler))
    app.add_exception_handler(
        RefinementExhaustedError,
        cast(Any, _refinement_handler),
    )


def _register_transaction_handlers(app: FastAPI) -> None:
    """Register database conflict and commit handlers."""
    app.add_exception_handler(DatabaseConflictError, cast(Any, _conflict_handler))
    app.add_exception_handler(
        PermanentConflictOrActivationError,
        cast(Any, _conflict_handler),
    )
    app.add_exception_handler(
        TransactionRollbackError,
        cast(Any, _rollback_handler),
    )
    app.add_exception_handler(
        UnknownCommitOutcomeError,
        cast(Any, _unknown_commit_handler),
    )
    app.add_exception_handler(
        CommitConfirmedFailureError,
        cast(Any, _commit_handler),
    )
    app.add_exception_handler(EmailTemplateError, cast(Any, _internal_handler))


async def _request_validation_handler(
    request: Request,
    exc: FastAPIRequestValidationError,
) -> JSONResponse:
    """Map Pydantic and parser validation to a generic 422."""
    return _error_response(
        "INVALID_REQUEST", "Invalid request.", status.HTTP_422_UNPROCESSABLE_CONTENT
    )


async def _unsupported_template_handler(
    request: Request,
    exc: UnsupportedTemplateError,
) -> JSONResponse:
    """Map unsupported templates to a stable error."""
    return _error_response(
        "UNSUPPORTED_TEMPLATE", "Unsupported template.", status.HTTP_400_BAD_REQUEST
    )


async def _unsupported_placeholder_handler(
    request: Request,
    exc: UnsupportedPlaceholderError,
) -> JSONResponse:
    """Map unsupported placeholders to a stable error."""
    return _error_response(
        "UNSUPPORTED_PLACEHOLDER",
        "Unsupported placeholder.",
        status.HTTP_400_BAD_REQUEST,
    )


async def _ai_unavailable_handler(
    request: Request,
    exc: AIProviderTransientError,
) -> JSONResponse:
    """Map exhausted transient provider failures."""
    return _error_response(
        "AI_PROVIDER_UNAVAILABLE",
        "AI provider unavailable.",
        status.HTTP_503_SERVICE_UNAVAILABLE,
    )


async def _ai_error_handler(
    request: Request,
    exc: AIProviderPermanentError,
) -> JSONResponse:
    """Map permanent provider failures."""
    return _error_response(
        "AI_PROVIDER_ERROR", "AI provider error.", status.HTTP_502_BAD_GATEWAY
    )


async def _validation_handler(
    request: Request,
    exc: TemplateValidationError,
) -> JSONResponse:
    """Map deterministic template validation failures."""
    return _error_response(
        "TEMPLATE_VALIDATION_FAILED",
        "Template validation failed.",
        status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


async def _refinement_handler(
    request: Request,
    exc: RefinementExhaustedError,
) -> JSONResponse:
    """Map critic refinement exhaustion."""
    return _error_response(
        "TEMPLATE_REFINEMENT_EXHAUSTED",
        "Template refinement exhausted.",
        status.HTTP_422_UNPROCESSABLE_CONTENT,
    )


async def _conflict_handler(
    request: Request,
    exc: DatabaseConflictError,
) -> JSONResponse:
    """Map uniqueness and activation conflicts."""
    return _error_response(
        "TEMPLATE_CONFLICT", "Template conflict.", status.HTTP_409_CONFLICT
    )


async def _rollback_handler(
    request: Request,
    exc: TransactionRollbackError,
) -> JSONResponse:
    """Map rollback failures."""
    return _error_response(
        "TEMPLATE_TRANSACTION_ROLLBACK_FAILED",
        "Template transaction rollback failed.",
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


async def _unknown_commit_handler(
    request: Request,
    exc: UnknownCommitOutcomeError,
) -> JSONResponse:
    """Map unknown commit outcomes."""
    return _error_response(
        "TEMPLATE_COMMIT_OUTCOME_UNKNOWN",
        "Template commit outcome is unknown.",
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


async def _commit_handler(
    request: Request,
    exc: CommitConfirmedFailureError,
) -> JSONResponse:
    """Map exhausted confirmed commit failures."""
    return _error_response(
        "TEMPLATE_COMMIT_FAILED",
        "Template commit failed.",
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


async def _internal_handler(
    request: Request,
    exc: EmailTemplateError,
) -> JSONResponse:
    """Map unexpected application failures."""
    return _error_response(
        "INTERNAL_ERROR",
        "Internal server error.",
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


async def _template_job_not_found_handler(
    request: Request,
    exc: TemplateJobNotFoundError,
) -> JSONResponse:
    """Map malformed and unknown job IDs to one stable 404."""
    return _error_response(
        "TEMPLATE_JOB_NOT_FOUND",
        "Template generation job not found.",
        status.HTTP_404_NOT_FOUND,
    )
