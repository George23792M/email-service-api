"""Pydantic schemas for template generation."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SUBSCRIPTION_PLACEHOLDERS = frozenset(
    {"customer_name", "subscription_date", "product_name"}
)
UNSUBSCRIPTION_PLACEHOLDERS = frozenset(
    {"customer_name", "unsubscribe_date", "support_email"}
)
TEMPLATE_PLACEHOLDERS = {
    "SUBSCRIPTION_EMAIL": SUBSCRIPTION_PLACEHOLDERS,
    "UNSUBSCRIPTION_EMAIL": UNSUBSCRIPTION_PLACEHOLDERS,
}


class TemplateGenerateRequest(BaseModel):
    """Strict template generation request."""

    model_config = ConfigDict(extra="forbid")

    template_name: str = Field(min_length=1, max_length=100)
    placeholders: list[str] = Field(min_length=1, max_length=3)

    @model_validator(mode="after")
    def validate_placeholders(self) -> "TemplateGenerateRequest":
        """Validate template name and exact per-template placeholder subset."""
        allowed = TEMPLATE_PLACEHOLDERS.get(self.template_name)
        if allowed is None:
            raise ValueError("Unsupported template name")
        if len(set(self.placeholders)) != len(self.placeholders):
            raise ValueError("Duplicate placeholders are not allowed")
        if any(not item or len(item) > 100 for item in self.placeholders):
            raise ValueError("Invalid placeholder")
        if any(item not in allowed for item in self.placeholders):
            raise ValueError("Unsupported placeholder")
        return self


class TemplateGenerateResponse(BaseModel):
    """The exact asynchronous response contract."""

    model_config = ConfigDict(extra="forbid")

    job_id: str
    template_name: str
    status: str


class TemplateStatusProcessingResponse(BaseModel):
    """Strict processing status response."""

    model_config = ConfigDict(extra="forbid")

    template_name: str
    status: Literal["processing"]


class TemplateStatusCompletedResponse(BaseModel):
    """Strict completed status response."""

    model_config = ConfigDict(extra="forbid")

    template_name: str
    status: Literal["completed"]
    subject: str
    body: str


class TemplateStatusFailedResponse(BaseModel):
    """Strict failed status response with no failure details."""

    model_config = ConfigDict(extra="forbid")

    template_name: str
    status: Literal["failed"]
