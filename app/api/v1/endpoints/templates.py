"""Asynchronous email template generation endpoint."""

import logging
import uuid

from fastapi import APIRouter, BackgroundTasks, Request, status

from app.schemas.template_generation import (
    TemplateGenerateRequest,
    TemplateGenerateResponse,
)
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
