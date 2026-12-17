"""Typed state for bounded template generation workflow."""

from typing import Literal, TypedDict


class TemplateGenerationState(TypedDict, total=False):
    """State passed between LangGraph workflow nodes."""

    template_name: str
    placeholders: list[str]
    subject: str
    body_html: str
    generated_placeholders: list[str]
    critic_status: Literal["PASS", "FAIL"]
    critic_feedback: str
    refinement_count: int
