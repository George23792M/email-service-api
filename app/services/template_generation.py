"""Application service for AI generation and transactional persistence."""

import logging
from uuid import UUID

import psycopg
from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from app.ai.workflow import run_template_workflow
from app.core.config import Settings, settings
from app.core.exceptions import (
    CommitConfirmedFailureError,
    PermanentConflictOrActivationError,
    TransactionRollbackError,
    UnknownCommitOutcomeError,
    categorize_template_failure,
)
from app.repositories.template_repository import TemplateRepository
from app.schemas.template_generation import TemplateGenerateRequest
from app.services.job_status_registry import job_status_registry

logger = logging.getLogger(__name__)


class TemplateGenerationService:
    """Coordinate one AI generation and its database transaction."""

    def __init__(
        self,
        pool: AsyncConnectionPool,
        repository: TemplateRepository,
        config: Settings,
    ) -> None:
        """Initialize service dependencies."""
        self.pool = pool
        self.repository = repository
        self.config = config

    async def execute_template_job(
        self,
        job_id: str,
        request: TemplateGenerateRequest,
    ) -> None:
        """Run generation once and persist the already-generated result."""
        job_status_registry.mark_processing(job_id)
        self._log_job_started(job_id, request.template_name)
        try:
            generated = await self._run_workflow(request)
            await self._persist_generated(job_id, request, generated)
        except Exception as error:
            job_status_registry.mark_failed(job_id, request.template_name)
            self._log_job_failed(
                job_id,
                request.template_name,
                error,
            )
            raise
        job_status_registry.mark_completed(
            job_id,
            request.template_name,
            str(generated["subject"]),
            str(generated["body_html"]),
        )
        self._log_job_completed(job_id, request.template_name)

    def _log_job_started(self, job_id: str, template_name: str) -> None:
        """Log fixed job start fields."""
        logger.info(
            "Template job started",
            extra={
                "job_id": job_id,
                "template_name": template_name,
                "stage": "workflow",
            },
        )

    async def _run_workflow(
        self,
        request: TemplateGenerateRequest,
    ) -> dict[str, object]:
        """Run AI generation once."""
        return await run_template_workflow(
            request.template_name,
            request.placeholders,
            self.config,
        )

    async def _persist_generated(
        self,
        job_id: str,
        request: TemplateGenerateRequest,
        generated: dict[str, object],
    ) -> None:
        """Persist one generated payload."""
        await self._persist_with_confirmed_commit_retries(
            job_id,
            request.template_name,
            str(generated["subject"]),
            str(generated["body_html"]),
            request.placeholders,
        )

    def _log_job_completed(self, job_id: str, template_name: str) -> None:
        """Log fixed job completion fields."""
        logger.info(
            "Template job completed",
            extra={
                "job_id": job_id,
                "template_name": template_name,
                "status_category": "completed",
            },
        )

    def _log_job_failed(
        self,
        job_id: str,
        template_name: str,
        error: Exception | None = None,
    ) -> None:
        """Log fixed job failure fields without exception or content details."""
        logger.error(
            "Template job failed",
            extra={
                "job_id": job_id,
                "template_name": template_name,
                "status_category": "failed",
                "failure_category": categorize_template_failure(
                    error or RuntimeError()
                ),
            },
            exc_info=None,
        )

    async def _persist_with_confirmed_commit_retries(
        self,
        job_id: str,
        template_name: str,
        subject: str,
        body_html: str,
        placeholders: list[str],
    ) -> None:
        """Retry only confirmed commit failures after successful rollback."""
        for attempt_number in range(1, self.config.db_commit_retry_attempts + 1):
            try:
                await self._one_transaction(
                    template_name, subject, body_html, placeholders
                )
                return
            except CommitConfirmedFailureError as error:
                await self._rollback_confirmed_attempt(
                    job_id,
                    template_name,
                    attempt_number,
                )
                if attempt_number == self.config.db_commit_retry_attempts:
                    raise error

    async def _one_transaction(
        self,
        template_name: str,
        subject: str,
        body_html: str,
        placeholders: list[str],
    ) -> None:
        """Execute one fresh service-owned transaction."""
        async with self.pool.connection() as connection:
            await self._execute_write(
                connection,
                template_name,
                subject,
                body_html,
                placeholders,
            )
            await self._commit_transaction(connection)

    async def _execute_write(
        self,
        connection: AsyncConnection,
        template_name: str,
        subject: str,
        body_html: str,
        placeholders: list[str],
    ) -> None:
        """Execute insert and activation, rolling back write failures."""
        try:
            await self._write_template(
                connection,
                template_name,
                subject,
                body_html,
                placeholders,
            )
        except PermanentConflictOrActivationError:
            await self._rollback_connection(connection)
            raise
        except psycopg.Error as error:
            await self._rollback_connection(connection)
            raise PermanentConflictOrActivationError() from error

    async def _commit_transaction(self, connection: AsyncConnection) -> None:
        """Commit once and classify only explicit confirmed failures."""
        try:
            await connection.commit()
        except CommitConfirmedFailureError:
            await self._rollback_connection(connection)
            raise
        except UnknownCommitOutcomeError:
            raise
        except psycopg.Error as error:
            raise UnknownCommitOutcomeError() from error

    async def _write_template(
        self,
        connection: AsyncConnection,
        template_name: str,
        subject: str,
        body_html: str,
        placeholders: list[str],
    ) -> None:
        """Insert and activate one already-generated immutable version."""
        active_id = await self.repository.find_active_template_id(
            connection, template_name
        )
        template_id = await self.repository.insert_template_version(
            connection,
            template_name,
            subject,
            body_html,
            placeholders,
        )
        if active_id is None:
            await self.repository.activate_initial_version(
                connection,
                template_id,
                template_name,
            )
            return
        await self._activate_replacement(connection, template_id, template_name)

    async def _activate_replacement(
        self,
        connection: AsyncConnection,
        template_id: UUID,
        template_name: str,
    ) -> None:
        """Activate a replacement row after deactivation."""
        await self.repository.activate_replacement_version(
            connection,
            template_id,
            template_name,
        )

    async def _rollback_confirmed_attempt(
        self,
        job_id: str,
        template_name: str,
        attempt_number: int,
    ) -> None:
        """The transaction helper already rolled back; log the outcome only."""
        logger.info(
            "Template commit failure rolled back",
            extra={
                "job_id": job_id,
                "template_name": template_name,
                "stage": "rollback",
                "attempt_number": attempt_number,
                "commit_outcome": "confirmed_failure",
            },
        )

    async def _rollback_connection(self, connection: AsyncConnection) -> None:
        """Roll back explicitly and map rollback failures."""
        try:
            await connection.rollback()
        except psycopg.Error as error:
            raise TransactionRollbackError() from error


async def execute_template_job(
    job_id: str,
    request: TemplateGenerateRequest,
    pool: AsyncConnectionPool,
) -> None:
    """Execute the background job with the process settings."""
    service = TemplateGenerationService(pool, TemplateRepository(), settings)
    try:
        await service.execute_template_job(job_id, request)
    except Exception as error:
        _mark_failed_best_effort(job_id, request.template_name)
        logger.exception(
            "Template background job stopped after failure",
            extra={
                "job_id": job_id,
                "template_name": request.template_name,
                "status_category": "failed",
                "failure_category": categorize_template_failure(error),
            },
        )


def _mark_failed_best_effort(job_id: str, template_name: str) -> None:
    """Reconcile the process-local status without masking the original failure."""
    try:
        job_status_registry.mark_failed(job_id, template_name)
    except Exception:
        pass
