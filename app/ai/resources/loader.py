"""Loader for version-controlled AI resources."""

from pathlib import Path

RESOURCE_DIR = Path(__file__).resolve().parent


def load_ai_resource(name: str) -> str:
    """Load one approved Markdown resource by filename."""
    allowed = {
        "brand_guidelines.md",
        "subscription_email_requirements.md",
        "unsubscription_email_requirements.md",
        "product_information.md",
    }
    if name not in allowed:
        raise ValueError("Unsupported AI resource")
    resource = RESOURCE_DIR / name
    if not resource.is_file():
        raise FileNotFoundError("AI resource is unavailable")
    return resource.read_text(encoding="utf-8")
