"""LangGraph workflow for bounded template generation."""

import logging
from collections.abc import Callable
from typing import Any

from langgraph.graph import END, StateGraph

from app.ai.agents import critique_template, generate_template, refine_template
from app.ai.nodes.deterministic_validator import validate_template
from app.ai.state import TemplateGenerationState
from app.core.config import Settings
from app.core.exceptions import RefinementExhaustedError

logger = logging.getLogger(__name__)


def build_template_workflow(config: Settings) -> object:
    """Compile the bounded Generator-Critic-Refiner-Critic workflow."""
    graph = StateGraph(TemplateGenerationState)
    graph.add_node("generator", _generator(config))
    graph.add_node("critic", _critic(config))
    graph.add_node("refiner", _refiner(config))
    graph.add_node("critic_again", _critic(config))
    graph.add_node("validator", validate_template)
    graph.add_node("exhausted", _exhausted)
    graph.set_entry_point("generator")
    graph.add_edge("generator", "critic")
    graph.add_conditional_edges("critic", _initial_critic_route)
    graph.add_edge("refiner", "critic_again")
    graph.add_conditional_edges(
        "critic_again",
        _second_critic_route(config),
    )
    graph.add_edge("validator", END)
    graph.add_edge("exhausted", END)
    return graph.compile()


async def run_template_workflow(
    template_name: str,
    placeholders: list[str],
    config: Settings,
) -> dict[str, object]:
    """Execute and deterministically validate a template workflow."""
    workflow: Any = build_template_workflow(config)
    initial = {
        "template_name": template_name,
        "placeholders": placeholders,
        "refinement_count": 0,
    }
    logger.info(
        "AI workflow started",
        extra={"template_name": template_name, "stage": "workflow"},
    )
    result = await workflow.ainvoke(initial)
    logger.info(
        "AI workflow completed",
        extra={"template_name": template_name, "stage": "workflow"},
    )
    return dict(result)


def _generator(config: Settings) -> Callable[..., object]:
    """Create a generator node with settings."""

    async def node(state: dict[str, object]) -> dict[str, object]:
        """Generate structured template content."""
        return await generate_template(state, config)

    return node


def _critic(config: Settings) -> Callable[..., object]:
    """Create a critic node with settings."""

    async def node(state: dict[str, object]) -> dict[str, object]:
        """Critique the current template."""
        return await critique_template(state, config)

    return node


def _refiner(config: Settings) -> Callable[..., object]:
    """Create a refiner node with settings."""

    async def node(state: dict[str, object]) -> dict[str, object]:
        """Refine once and increment the configured count."""
        return await refine_template(state, config)

    return node


def _initial_critic_route(state: dict[str, object]) -> str:
    """Route a first critic result."""
    if state.get("critic_status") == "PASS":
        return "validator"
    return "refiner"


def _second_critic_route(config: Settings) -> Callable[..., str]:
    """Create the repeated critic routing function."""

    def route(state: dict[str, object]) -> str:
        """Route PASS, exhaustion, or another refiner."""
        if state.get("critic_status") == "PASS":
            return "validator"
        count_value = state.get("refinement_count", 0)
        count = count_value if isinstance(count_value, int) else 0
        if count >= config.max_refinement_count:
            return "exhausted"
        return "refiner"

    return route


async def _exhausted(state: dict[str, object]) -> dict[str, object]:
    """Raise the bounded refinement exhaustion error."""
    raise RefinementExhaustedError()
