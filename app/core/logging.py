"""Application logging configuration."""

import logging

from app.core.config import Settings

ALLOWED_LOG_FIELDS = frozenset(
    {
        "job_id",
        "template_name",
        "status_category",
        "stage",
        "refinement_count",
        "attempt_number",
        "conflict_category",
        "commit_outcome",
        "failure_category",
    }
)


class AllowlistedFormatter(logging.Formatter):
    """Append only allowlisted structured fields to fixed log output."""

    def format(self, record: logging.LogRecord) -> str:
        """Format a record and append fixed structured fields."""
        message = super().format(record)
        fields = _allowlisted_fields(record)
        if not fields:
            return message
        return f"{message} | {' '.join(fields)}"


def _allowlisted_fields(record: logging.LogRecord) -> list[str]:
    """Return safe key=value fields present on a log record."""
    fields: list[str] = []
    for key in sorted(ALLOWED_LOG_FIELDS):
        value = getattr(record, key, None)
        if value is not None:
            fields.append(f"{key}={value}")
    return fields


def configure_logging(config: Settings) -> None:
    """Configure project logging once from typed settings."""
    formatter = AllowlistedFormatter(
        "%(levelname)s %(name)s %(message)s"
    )
    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    logging.basicConfig(
        level=getattr(logging, config.log_level),
        handlers=[handler],
        force=True,
    )
