"""Prompt templates for template generation workflow."""

GENERATOR_PROMPT = (
    "Generate an email template for {template_name}. "
    "Use only these placeholders: {placeholders}. "
    "Follow the supplied brand guidelines and email requirements."
)

CRITIC_PROMPT = (
    "Evaluate the generated template against the requested template type "
    "and placeholder subset. Return PASS or FAIL."
)

REFINER_PROMPT = (
    "Revise the generated template using critic feedback. "
    "Preserve the exact placeholder subset."
)
