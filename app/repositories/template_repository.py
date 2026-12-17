"""Parameterized repository for immutable email template versions."""

import logging
from uuid import UUID

import psycopg
from psycopg import AsyncConnection

from app.core.exceptions import PermanentConflictOrActivationError

logger = logging.getLogger(__name__)


class TemplateRepository:
    """Execute template SQL without transaction control."""

    async def find_active_template_id(
        self,
        connection: AsyncConnection,
        template_name: str,
    ) -> UUID | None:
        """Return the active template identifier without selecting a version."""
        async with connection.cursor() as cursor:
            await cursor.execute(
                "SELECT id FROM email_templates "
                "WHERE template_name = %s AND status = 'ACTIVE'",
                (template_name,),
            )
            row = await cursor.fetchone()
        return None if row is None else UUID(str(row[0]))

    async def insert_template_version(
        self,
        connection: AsyncConnection,
        template_name: str,
        subject: str,
        body_html: str,
        placeholders: list[str],
    ) -> UUID:
        """Insert an INACTIVE immutable version and return its identifier."""
        try:
            return await self._execute_insert(
                connection,
                template_name,
                subject,
                body_html,
                placeholders,
            )
        except psycopg.errors.UniqueViolation as error:
            self._log_conflict(template_name)
            raise PermanentConflictOrActivationError() from error

    async def _execute_insert(
        self,
        connection: AsyncConnection,
        template_name: str,
        subject: str,
        body_html: str,
        placeholders: list[str],
    ) -> UUID:
        """Execute the parameterized immutable insert."""
        async with connection.cursor() as cursor:
            await cursor.execute(
                "INSERT INTO email_templates "
                "(template_name, subject, body_html, placeholders, status) "
                "VALUES (%s, %s, %s, %s, 'INACTIVE') "
                "RETURNING id",
                (template_name, subject, body_html, placeholders),
            )
            row = await cursor.fetchone()
        if row is None:
            raise PermanentConflictOrActivationError()
        return UUID(str(row[0]))

    def _log_conflict(self, template_name: str) -> None:
        """Log a fixed conflict category."""
        logger.warning(
            "Template repository conflict",
            extra={
                "template_name": template_name,
                "conflict_category": "unique",
                "status_category": "conflict",
            },
        )

    async def activate_initial_version(
        self,
        connection: AsyncConnection,
        template_id: UUID,
        template_name: str,
    ) -> None:
        """Activate a newly inserted initial version."""
        await self._activate_by_id(connection, template_id, template_name)

    async def activate_replacement_version(
        self,
        connection: AsyncConnection,
        template_id: UUID,
        template_name: str,
    ) -> None:
        """Deactivate the old active row and activate the replacement atomically."""
        await self._deactivate_active(connection, template_name)
        await self._activate_by_id(connection, template_id, template_name)

    async def _activate_by_id(
        self,
        connection: AsyncConnection,
        template_id: UUID,
        template_name: str,
    ) -> None:
        """Activate exactly the inserted immutable row."""
        try:
            async with connection.cursor() as cursor:
                await cursor.execute(
                    "UPDATE email_templates SET status = 'ACTIVE' "
                    "WHERE id = %s AND template_name = %s",
                    (template_id, template_name),
                )
                if cursor.rowcount != 1:
                    raise PermanentConflictOrActivationError()
        except psycopg.errors.UniqueViolation as error:
            raise PermanentConflictOrActivationError() from error

    async def _deactivate_active(
        self,
        connection: AsyncConnection,
        template_name: str,
    ) -> None:
        """Deactivate the current active row before replacement activation."""
        async with connection.cursor() as cursor:
            await cursor.execute(
                "UPDATE email_templates SET status = 'INACTIVE' "
                "WHERE template_name = %s AND status = 'ACTIVE'",
                (template_name,),
            )
