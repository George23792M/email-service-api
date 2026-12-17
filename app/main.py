"""FastAPI application entry point."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.templates import router as templates_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.database.pool import (
    check_db_connection,
    close_db_pool,
    create_db_pool,
    open_db_pool,
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Open database connectivity at startup and close it at shutdown."""
    pool = create_db_pool(settings)
    try:
        await open_db_pool(pool, settings.db_pool_timeout)
        await check_db_connection(pool)
        app.state.db_pool = pool
        yield
    finally:
        await close_db_pool(pool)


configure_logging(settings)
app = FastAPI(title=settings.app_name, lifespan=lifespan)
register_exception_handlers(app)

app.include_router(health_router)
app.include_router(templates_router)

if __name__ == "__main__" and settings.app_env.lower() == "local":
    import asyncio
    import sys

    import uvicorn

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    uvicorn.run(
        "app.main:app",
        host=getattr(settings, "host", "127.0.0.1"),
        port=getattr(settings, "port", 8080),
        reload=True,
    )
