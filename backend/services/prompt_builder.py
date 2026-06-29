"""Builds the classification + reply system prompt from admin settings."""
from sqlalchemy.orm import Session

from backend import config
from backend.database import crud


def _enabled_categories(db: Session) -> list:
    cats = crud.get_categories(db)
    enabled = [c["name"] for c in cats if c.get("enabled", True)]
    return enabled or config.CATEGORIES


def build_system_prompt(db: Session) -> str:
    """Render the stored system-prompt template with current settings."""
    settings = crud.get_all_settings(db)
    template = settings.get("system_prompt") or config.DEFAULT_SYSTEM_PROMPT

    categories = _enabled_categories(db)
    category_list = "[" + ", ".join(categories) + "]"

    # Fill placeholders defensively — missing keys fall back to defaults.
    replacements = {
        "categories": category_list,
        "company_name": settings.get("company_name", "Acme Support"),
        "tone": settings.get("tone", "Professional"),
        "max_words": settings.get("max_words", "150"),
        "signoff": settings.get("signoff", "Warm regards, Support Team"),
    }
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace("{" + key + "}", str(value))
    return rendered


def build_user_prompt(message: str) -> str:
    return f'Customer message:\n"""\n{message.strip()}\n"""'


def build_full_prompt(db: Session, message: str) -> str:
    """Combine system + user into a single prompt string for `complete()`."""
    return build_system_prompt(db) + "\n\n" + build_user_prompt(message)
