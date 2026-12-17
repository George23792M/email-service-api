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
    result = await _invoke_structured(provider, GeneratedTemplate, "generation", config)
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
    result = await _invoke_structured(provider, CriticResult, "critique", config)
    status = "PASS" if result.status.upper() == "PASS" else "FAIL"
    return {"critic_status": status, "critic_feedback": result.feedback}


async def refine_template(
    state: dict[str, object],
    config: Settings,
) -> dict[str, object]:
    """Refine content once and increment the configured refinement count."""
    provider = build_provider(config)
    result = await _invoke_structured(provider, GeneratedTemplate, "refinement", config)
    count_value = state.get("refinement_count", 0)
    count = (count_value if isinstance(count_value, int) else 0) + 1
    return {
        "subject": result.subject,
        "body_html": result.body_html,
        "generated_placeholders": result.placeholders,
        "refinement_count": count,
    }


async def _invoke_attempt[ModelT: BaseModel](
    provider: BaseChatModel,
    output_type: type[ModelT],
    stage: str,
) -> ModelT:
    """Invoke one structured provider attempt and validate its result."""
    model = provider.with_structured_output(output_type)
    result = await model.ainvoke(stage)
    if isinstance(result, dict):
        return output_type.model_validate(result)
    return cast(ModelT, result)


async def _invoke_structured[ModelT: BaseModel](
    provider: BaseChatModel,
    output_type: type[ModelT],
    stage: str,
    config: Settings,
) -> ModelT:
    """Invoke a structured provider call with a permanent/transient boundary."""
    for attempt_number in range(1, config.ai_retry_attempts + 1):
        logger.info(
            "AI provider attempt",
            extra={"stage": stage, "attempt_number": attempt_number},
        )
        try:
            return await _invoke_attempt(provider, output_type, stage)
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
