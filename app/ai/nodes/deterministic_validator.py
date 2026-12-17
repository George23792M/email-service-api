"""Deterministic, non-provider template validation."""

import re

from app.core.exceptions import TemplateValidationError
from app.schemas.template_generation import TEMPLATE_PLACEHOLDERS


def validate_template(state: dict[str, object]) -> dict[str, object]:
    """Validate generated subject, HTML placeholders, and metadata exactly."""
    template_name = str(state.get("template_name", ""))
    placeholder_value = state.get("placeholders", [])
    requested = set(placeholder_value if isinstance(placeholder_value, list) else [])
    allowed = TEMPLATE_PLACEHOLDERS.get(template_name)
    body = str(state.get("body_html", ""))
    generated_value = state.get("generated_placeholders", [])
    generated = set(generated_value if isinstance(generated_value, list) else [])
    found = set(re.findall(r"{{([a-z_]+)}}", body))
    if allowed is None or requested != generated or found != requested:
        raise TemplateValidationError()
    if generated != requested or requested - allowed or not _safe_html(body):
        raise TemplateValidationError()
    subject = str(state.get("subject", ""))
    if not subject or len(subject) > 300:
        raise TemplateValidationError()
    return dict(state)


def _safe_html(body: str) -> bool:
    """Reject unsafe HTML constructs and require simple HTML text."""
    lowered = body.lower()
    return "<html" not in lowered and "<script" not in lowered
