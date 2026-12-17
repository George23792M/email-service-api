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
    }
)


def configure_logging(config: Settings) -> None:
    """Configure project logging once from typed settings."""
    logging.basicConfig(
        level=getattr(logging, config.log_level),
        format="%(levelname)s %(name)s %(message)s",
    )
