"""Prompt templates for template generation workflow."""

GENERATOR_PROMPT = (
    "Generate an email template for {template_name}.\n"
    "Requested placeholders (use exactly this subset): {placeholders}\n"
    "Brand guidelines:\n{brand_guidelines}\n"
    "Template requirements:\n{template_requirements}\n"
    "Product information:\n{product_information}\n"
    "Return the subject, body HTML, and generated placeholder metadata."
)

CRITIC_PROMPT = (
    "Evaluate this generated {template_name} template.\n"
    "Requested placeholders: {placeholders}\n"
    "Generated placeholder metadata: {generated_placeholders}\n"
    "Subject: {subject}\n"
    "Body HTML: {body_html}\n"
    "Return PASS only when the subject and body are appropriate and metadata "
    "matches the requested placeholder subset. Otherwise return FAIL with feedback."
)

REFINER_PROMPT = (
    "Revise the generated {template_name} template.\n"
    "Current subject: {subject}\n"
    "Current body HTML: {body_html}\n"
    "Preserve exactly these placeholders: {placeholders}\n"
    "Critic feedback: {critic_feedback}\n"
    "Return the revised subject, body HTML, and generated placeholder metadata."
)
