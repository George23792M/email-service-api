"""Asynchronous email template generation endpoint."""

import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Request, status

from app.core.exceptions import (
    InternalFailureError,
    TemplateJobNotFoundError,
)
from app.schemas.template_generation import (
    TemplateGenerateRequest,
    TemplateGenerateResponse,
    TemplateStatusCompletedResponse,
    TemplateStatusFailedResponse,
    TemplateStatusProcessingResponse,
)
from app.services.job_status_registry import job_status_registry
from app.services.template_generation import execute_template_job

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/templates", tags=["templates"])


@router.post(
    "/generate",
    response_model=TemplateGenerateResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def generate_template(
    payload: TemplateGenerateRequest,
    background_tasks: BackgroundTasks,
    request: Request,
) -> TemplateGenerateResponse:
    """Accept template generation and schedule a process-local background task."""
    job_id = str(uuid.uuid4())
    pool = request.app.state.db_pool
    job_status_registry.register_accepted(job_id, payload.template_name)
    job_status_registry.mark_processing(job_id)
    background_tasks.add_task(
        execute_template_job,
        job_id,
        payload,
        pool,
    )
    logger.info(
        "Template job accepted",
        extra={
            "job_id": job_id,
            "template_name": payload.template_name,
            "status_category": "accepted",
        },
    )
    return TemplateGenerateResponse(
        job_id=job_id,
        template_name=payload.template_name,
        status="accepted",
    )


@router.get(
    "/generate/{job_id}",
    response_model=(
        TemplateStatusProcessingResponse
        | TemplateStatusCompletedResponse
        | TemplateStatusFailedResponse
    ),
)
async def get_template_generation_status(
    job_id: str,
) -> (
    TemplateStatusProcessingResponse
    | TemplateStatusCompletedResponse
    | TemplateStatusFailedResponse
):
    """Look up only process-local, allowlisted status for one job."""
    try:
        snapshot = job_status_registry.lookup(job_id)
        return _status_response(snapshot)
    except TemplateJobNotFoundError:
        raise
    except Exception as error:
        logger.error(
            "Template status lookup failed",
            extra={"job_id": job_id, "status_category": "failed"},
        )
        raise InternalFailureError() from error


def _status_response(
    snapshot: dict[str, str],
) -> (
    TemplateStatusProcessingResponse
    | TemplateStatusCompletedResponse
    | TemplateStatusFailedResponse
):
    """Convert an allowlisted snapshot into its strict response schema."""
    template_name = snapshot["template_name"]
    if snapshot["status"] == "processing":
        return TemplateStatusProcessingResponse(
            template_name=template_name,
            status="processing",
        )
    if snapshot["status"] == "completed":
        return TemplateStatusCompletedResponse(
            template_name=template_name,
            status="completed",
            subject=snapshot["subject"],
            body=snapshot["body"],
        )
    if snapshot["status"] == "failed":
        return TemplateStatusFailedResponse(
            template_name=template_name,
            status="failed",
        )
    raise RuntimeError("Unexpected template job status")
