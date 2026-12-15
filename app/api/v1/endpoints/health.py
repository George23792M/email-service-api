"""Public database health endpoint."""

import logging

import psycopg
from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from psycopg_pool import PoolClosed, PoolTimeout

from app.database.pool import check_db_connection

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check(request: Request) -> JSONResponse:
    """Return database connectivity status without exposing internal details."""
    try:
        await check_db_connection(request.app.state.db_pool)
    except (AttributeError, PoolTimeout, PoolClosed, psycopg.Error):
        logger.error(
            "Database health check failed",
            extra={"component": "database", "health_status": "unhealthy"},
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy"},
        )

    logger.info(
        "Database health check succeeded",
        extra={"component": "database", "health_status": "healthy"},
    )
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"status": "healthy"},
    )
