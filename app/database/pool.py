"""Asynchronous PostgreSQL connection pool lifecycle."""

from psycopg.conninfo import make_conninfo
from psycopg_pool import AsyncConnectionPool

from app.core.config import Settings


def build_db_conninfo(config: Settings) -> str:
    """Build PostgreSQL connection information from typed settings."""
    return make_conninfo(
        user=config.db_user,
        password=config.db_password.get_secret_value(),
        host=config.db_host,
        port=config.db_port,
        dbname=config.db_name,
    )


def create_db_pool(config: Settings) -> AsyncConnectionPool:
    """Create a configured asynchronous PostgreSQL connection pool."""
    max_size = config.db_pool_size + config.db_max_overflow
    return AsyncConnectionPool(
        build_db_conninfo(config),
        min_size=config.db_pool_size,
        max_size=max_size,
        timeout=config.db_pool_timeout,
        max_lifetime=config.db_pool_recycle,
        open=False,
    )


async def open_db_pool(pool: AsyncConnectionPool, timeout: float) -> None:
    """Open a pool and wait until minimum connections are available."""
    await pool.open(wait=True, timeout=timeout)


async def check_db_connection(pool: AsyncConnectionPool) -> None:
    """Verify that a pooled connection can execute a health query."""
    async with pool.connection() as connection:
        async with connection.cursor() as cursor:
            await cursor.execute("SELECT 1")


async def close_db_pool(pool: AsyncConnectionPool) -> None:
    """Close a pool and wait for pooled resources to be released."""
    await pool.close()
