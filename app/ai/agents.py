"""Structured AI agents for generation and critique."""

import logging
from typing import cast

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_openai import ChatOpenAI
from openai import (
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
    RateLimitError,
)
from pydantic import BaseModel, Field, ValidationError

from app.ai.prompts.template_generation import (
    CRITIC_PROMPT,
    GENERATOR_PROMPT,
    REFINER_PROMPT,
)
from app.ai.resources.loader import load_ai_resource
from app.core.config import Settings
from app.core.exceptions import AIProviderPermanentError, AIProviderTransientError

logger = logging.getLogger(__name__)


class GeneratedTemplate(BaseModel):
    """Structured provider result."""

    subject: str = Field(min_length=1, max_length=300)
    body_html: str = Field(min_length=1)
    placeholders: list[str] = Field(min_length=1, max_length=3)


class CriticResult(BaseModel):
    """Structured critic result."""

    status: str
    feedback: str = Field(max_length=1000)


def build_provider(config: Settings) -> ChatOpenAI:
    """Build provider client only from typed settings."""
    return ChatOpenAI(
        api_key=config.openai_api_key,
        model=config.openai_model,
    )


async def generate_template(
    state: dict[str, object],
    config: Settings,
) -> dict[str, object]:
    """Generate structured template content."""
    provider = build_provider(config)
    prompt = _format_generator_prompt(state)
    result = await _invoke_structured(
        provider, GeneratedTemplate, "generation", prompt, config
    )
    return {
        "subject": result.subject,
        "body_html": result.body_html,
        "generated_placeholders": result.placeholders,
    }


async def critique_template(
    state: dict[str, object],
    config: Settings,
) -> dict[str, object]:
    """Critique generated content with a structured provider call."""
    provider = build_provider(config)
    prompt = _format_critic_prompt(state)
    result = await _invoke_structured(
        provider, CriticResult, "critique", prompt, config
    )
    status = "PASS" if result.status.upper() == "PASS" else "FAIL"
    return {"critic_status": status, "critic_feedback": result.feedback}


async def refine_template(
    state: dict[str, object],
    config: Settings,
) -> dict[str, object]:
    """Refine content once and increment the configured refinement count."""
    provider = build_provider(config)
    prompt = _format_refiner_prompt(state)
    result = await _invoke_structured(
        provider, GeneratedTemplate, "refinement", prompt, config
    )
    count_value = state.get("refinement_count", 0)
    count = (count_value if isinstance(count_value, int) else 0) + 1
    return {
        "subject": result.subject,
        "body_html": result.body_html,
        "generated_placeholders": result.placeholders,
        "refinement_count": count,
    }


def _format_generator_prompt(state: dict[str, object]) -> str:
    """Format approved resources and requested generator context."""
    template_name = str(state.get("template_name", ""))
    placeholders = state.get("placeholders", [])
    return GENERATOR_PROMPT.format(
        template_name=template_name,
        placeholders=_format_placeholders(placeholders),
        brand_guidelines=load_ai_resource("brand_guidelines.md"),
        template_requirements=_load_template_requirements(template_name),
        product_information=load_ai_resource("product_information.md"),
    )


def _format_critic_prompt(state: dict[str, object]) -> str:
    """Format current generated content and requested metadata."""
    return CRITIC_PROMPT.format(
        template_name=str(state.get("template_name", "")),
        placeholders=_format_placeholders(state.get("placeholders", [])),
        generated_placeholders=_format_placeholders(
            state.get("generated_placeholders", [])
        ),
        subject=str(state.get("subject", "")),
        body_html=str(state.get("body_html", "")),
    )


def _format_refiner_prompt(state: dict[str, object]) -> str:
    """Format current content and critic feedback for refinement."""
    return REFINER_PROMPT.format(
        template_name=str(state.get("template_name", "")),
        subject=str(state.get("subject", "")),
        body_html=str(state.get("body_html", "")),
        placeholders=_format_placeholders(state.get("placeholders", [])),
        critic_feedback=str(state.get("critic_feedback", "")),
    )


def _format_placeholders(value: object) -> str:
    """Render a placeholder list in stable comma-separated form."""
    if not isinstance(value, list):
        return ""
    return ", ".join(str(item) for item in value)


def _load_template_requirements(template_name: str) -> str:
    """Load the approved requirements resource for one template type."""
    resource_names = {
        "SUBSCRIPTION_EMAIL": "subscription_email_requirements.md",
        "UNSUBSCRIPTION_EMAIL": "unsubscription_email_requirements.md",
    }
    return load_ai_resource(resource_names.get(template_name, ""))


async def _invoke_attempt[ModelT: BaseModel](
    provider: BaseChatModel,
    output_type: type[ModelT],
    stage: str,
    prompt: str,
) -> ModelT:
    """Invoke one structured provider attempt and validate its result."""
    model = provider.with_structured_output(output_type)
    result = await model.ainvoke(prompt)
    if isinstance(result, dict):
        return output_type.model_validate(result)
    return cast(ModelT, result)


async def _invoke_structured[ModelT: BaseModel](
    provider: BaseChatModel,
    output_type: type[ModelT],
    stage: str,
    prompt: str,
    config: Settings,
) -> ModelT:
    """Invoke a structured provider call with a permanent/transient boundary."""
    for attempt_number in range(1, config.ai_retry_attempts + 1):
        logger.info(
            "AI provider attempt",
            extra={"stage": stage, "attempt_number": attempt_number},
        )
        try:
            return await _invoke_attempt(provider, output_type, stage, prompt)
        except AIProviderPermanentError:
            raise
        except ValidationError as error:
            raise AIProviderPermanentError() from error
        except (
            APIConnectionError,
            APITimeoutError,
            RateLimitError,
            InternalServerError,
        ) as error:
            if attempt_number == config.ai_retry_attempts:
                raise AIProviderTransientError() from error
    raise AIProviderTransientError()
