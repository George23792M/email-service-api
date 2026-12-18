"""Template workflow, deterministic validation, and AI retry tests."""

import os
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock

import httpx
import pytest
from openai import APIConnectionError
from pydantic import SecretStr, ValidationError

from app.ai.agents import (
    GeneratedTemplate,
    _invoke_attempt,
    _invoke_structured,
    build_provider,
    critique_template,
    generate_template,
    refine_template,
)
from app.ai.nodes.deterministic_validator import validate_template
from app.ai.workflow import (
    _initial_critic_route,
    _second_critic_route,
)
from app.core.config import Settings
from app.core.exceptions import AIProviderPermanentError


def make_settings(**overrides: object) -> Settings:
    """Build settings with fake provider and database values."""
    values: dict[str, object] = {
        "db_user": "test",
        "db_password": SecretStr("test"),
        "db_name": "test",
        "openai_api_key": SecretStr("test-key"),
        "openai_model": "test-model",
    }
    values.update(overrides)
    return Settings(  # type: ignore[call-arg]
        _env_file=None,
        **cast(Any, values),
    )


def test_critic_pass_routes_directly_to_validation() -> None:
    """A first-pass critic result skips refiner and reaches validation."""
    assert _initial_critic_route({"critic_status": "PASS"}) == "validator"


def test_critic_fail_routes_to_refiner() -> None:
    """A first-fail critic result invokes the refiner."""
    assert _initial_critic_route({"critic_status": "FAIL"}) == "refiner"


def test_critic_second_fail_stops_at_configured_limit() -> None:
    """A repeated FAIL at the limit routes to exhaustion."""
    route = _second_critic_route(make_settings(max_refinement_count=2))
    assert route({"critic_status": "FAIL", "refinement_count": 2}) == "exhausted"


def test_deterministic_validation_accepts_exact_subset() -> None:
    """Generated metadata and HTML placeholders exactly match the request."""
    state = {
        "template_name": "SUBSCRIPTION_EMAIL",
        "placeholders": ["customer_name", "product_name"],
        "generated_placeholders": ["customer_name", "product_name"],
        "subject": "Welcome",
        "body_html": "<p>{{customer_name}} {{product_name}}</p>",
    }
    assert validate_template(cast(dict[str, object], state))["subject"] == "Welcome"


@pytest.mark.parametrize(
    ("generated", "body"),
    [
        (["customer_name"], "<p>{{unsupported}}</p>"),
        (["customer_name", "product_name"], "<p>{{customer_name}}</p>"),
        (["customer_name"], "<script>{{customer_name}}</script>"),
    ],
)
def test_deterministic_validation_rejects_extra_missing_or_unsafe(
    generated: list[str],
    body: str,
) -> None:
    """Metadata/HTML mismatch or unsafe HTML never reaches persistence."""
    from app.core.exceptions import TemplateValidationError

    with pytest.raises(TemplateValidationError):
        validate_template(
            {
                "template_name": "SUBSCRIPTION_EMAIL",
                "placeholders": ["customer_name"],
                "generated_placeholders": generated,
                "subject": "Welcome",
                "body_html": body,
            }
        )


@pytest.mark.parametrize("field", [
    "ai_retry_attempts",
    "db_commit_retry_attempts",
    "db_retry_attempts",
    "max_refinement_count",
])
@pytest.mark.parametrize("value", [0, 4])
def test_attempt_settings_reject_values_outside_bounds(
    field: str,
    value: int,
) -> None:
    """All attempt and refinement settings accept only 1 through 3."""
    with pytest.raises(ValidationError):
        make_settings(**{field: value})


def test_provider_settings_read_secret_and_model_from_settings() -> None:
    """Provider construction consumes SecretStr and model without defaults."""
    config = make_settings(openai_api_key=SecretStr("test-key"), openai_model="m")
    provider = build_provider(config)
    assert isinstance(config.openai_api_key, SecretStr)
    assert provider.model_name == "m"
    assert "test-key" not in str(config.openai_api_key)


def test_openai_model_has_no_source_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """OPENAI_MODEL is environment-backed and missing values fail."""
    monkeypatch.delenv("OPENAI_MODEL", raising=False)
    values = {
        "db_user": "test",
        "db_password": SecretStr("test"),
        "db_name": "test",
        "openai_api_key": SecretStr("test-key"),
    }
    with pytest.raises(ValidationError):
        Settings(  # type: ignore[call-arg]
            _env_file=None,
            **cast(Any, values),
        )


@pytest.mark.asyncio
async def test_ai_retries_use_configured_attempt_limit() -> None:
    """A transient provider failure retries within AI_RETRY_ATTEMPTS."""
    config = make_settings(ai_retry_attempts=2)
    transient_error = APIConnectionError(
        message="provider unavailable",
        request=cast(Any, httpx.Request("POST", "https://example.invalid")),
    )
    model = SimpleNamespace(
        ainvoke=AsyncMock(side_effect=[transient_error, GeneratedTemplate(
            subject="S", body_html="<p>{{customer_name}}</p>",
            placeholders=["customer_name"],
        )])
    )
    provider = SimpleNamespace(
        with_structured_output=lambda output_type: model,
    )
    result = await _invoke_structured(
        cast(Any, provider),
        GeneratedTemplate,
        "generation",
        "complete generation prompt",
        config,
    )
    assert result.subject == "S"
    assert model.ainvoke.await_count == 2


@pytest.mark.asyncio
async def test_invoke_attempt_passes_complete_prompt_to_ainvoke() -> None:
    """One provider attempt sends the complete prompt, not a stage label."""
    model = SimpleNamespace(ainvoke=AsyncMock(return_value=GeneratedTemplate(
        subject="S",
        body_html="<p>{{customer_name}}</p>",
        placeholders=["customer_name"],
    )))
    provider = SimpleNamespace(with_structured_output=lambda output_type: model)

    result = await _invoke_attempt(
        cast(Any, provider),
        GeneratedTemplate,
        "generation",
        "complete generation prompt",
    )

    assert result.subject == "S"
    model.ainvoke.assert_awaited_once_with("complete generation prompt")


@pytest.mark.asyncio
async def test_permanent_ai_failure_is_not_retried() -> None:
    """Permanent provider failures stop immediately."""
    config = make_settings(ai_retry_attempts=3)
    model = SimpleNamespace(
        ainvoke=AsyncMock(side_effect=AIProviderPermanentError())
    )
    provider = SimpleNamespace(with_structured_output=lambda output_type: model)
    with pytest.raises(AIProviderPermanentError):
        await _invoke_structured(
            cast(Any, provider),
            GeneratedTemplate,
            "generation",
            "complete generation prompt",
            config,
        )
    model.ainvoke.assert_awaited_once()


@pytest.mark.asyncio
async def test_generator_prompt_contains_template_resources(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Generator provider input includes name, placeholders, and resources."""
    model = SimpleNamespace(ainvoke=AsyncMock(return_value=GeneratedTemplate(
        subject="Welcome", body_html="<p>{{customer_name}}</p>",
        placeholders=["customer_name"],
    )))
    provider = SimpleNamespace(with_structured_output=lambda output_type: model)
    monkeypatch.setattr("app.ai.agents.build_provider", lambda config: provider)
    state = cast(dict[str, object], {
        "template_name": "SUBSCRIPTION_EMAIL",
        "placeholders": ["customer_name"],
    })
    await generate_template(state, make_settings())
    prompt = model.ainvoke.await_args.args[0]
    assert "SUBSCRIPTION_EMAIL" in prompt
    assert "customer_name" in prompt
    assert "Brand guidelines:" in prompt
    assert "Subscription Email Requirements" in prompt
    assert "Product Information" in prompt


@pytest.mark.asyncio
async def test_critic_prompt_contains_generated_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Critic provider input includes subject, body, and placeholder metadata."""
    model = SimpleNamespace(ainvoke=AsyncMock(return_value={
        "status": "PASS", "feedback": "Looks correct",
    }))
    provider = SimpleNamespace(with_structured_output=lambda output_type: model)
    monkeypatch.setattr("app.ai.agents.build_provider", lambda config: provider)
    state = cast(dict[str, object], {
        "template_name": "SUBSCRIPTION_EMAIL",
        "placeholders": ["customer_name"],
        "generated_placeholders": ["customer_name"],
        "subject": "Welcome",
        "body_html": "<p>{{customer_name}}</p>",
    })
    await critique_template(state, make_settings())
    prompt = model.ainvoke.await_args.args[0]
    assert "Welcome" in prompt
    assert "<p>{{customer_name}}</p>" in prompt
    assert "Generated placeholder metadata: customer_name" in prompt


@pytest.mark.asyncio
async def test_refiner_prompt_contains_feedback_and_content(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Refiner provider input includes current content and critic feedback."""
    model = SimpleNamespace(ainvoke=AsyncMock(return_value=GeneratedTemplate(
        subject="Welcome again", body_html="<p>{{customer_name}}</p>",
        placeholders=["customer_name"],
    )))
    provider = SimpleNamespace(with_structured_output=lambda output_type: model)
    monkeypatch.setattr("app.ai.agents.build_provider", lambda config: provider)
    state = cast(dict[str, object], {
        "template_name": "SUBSCRIPTION_EMAIL",
        "placeholders": ["customer_name"],
        "subject": "Welcome",
        "body_html": "<p>Hi</p>",
        "critic_feedback": "Include the customer name",
    })
    await refine_template(state, make_settings())
    prompt = model.ainvoke.await_args.args[0]
    assert "Welcome" in prompt
    assert "<p>Hi</p>" in prompt
    assert "Include the customer name" in prompt


@pytest.mark.asyncio
async def test_live_openai_is_opt_in() -> None:
    """Live provider tests remain opt-in and credential-safe."""
    if os.getenv("LIVE_OPENAI_TEST") != "1":
        pytest.skip("Live OpenAI test requires LIVE_OPENAI_TEST=1.")
    config = Settings(_env_file=".env")  # type: ignore[call-arg]
    if "replace_with" in config.openai_api_key.get_secret_value():
        pytest.skip("Live OpenAI unavailable; placeholder API key.")
