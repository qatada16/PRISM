"""Picks the right AI provider/model based on stored admin settings."""
from sqlalchemy.orm import Session

from backend.database import crud
from backend.services import gemini, groq, openai, openrouter

# provider name -> service module exposing async complete(prompt, api_key, model)
_PROVIDERS = {
    "gemini": gemini,
    "groq": groq,
    "openrouter": openrouter,
    "openai": openai,
}


class RouterError(Exception):
    """Raised when routing cannot proceed (missing key, unknown provider)."""


def resolve(db: Session) -> tuple[str, str, str]:
    """Return (provider, model, api_key) from current settings.

    Raises RouterError if the provider is unknown or the key is missing.
    """
    provider = crud.get_setting(db, "active_provider", "groq")
    model = crud.get_setting(db, "active_model", "llama-3.3-70b-versatile")

    if provider not in _PROVIDERS:
        raise RouterError(f"Unknown provider: {provider}")

    api_key = crud.get_api_key(db, provider)
    if not api_key:
        raise RouterError(
            f"No API key saved for '{provider}'. Add one in the Admin panel."
        )
    return provider, model, api_key


async def complete(db: Session, prompt: str) -> tuple[str, str]:
    """Route the prompt to the active provider. Returns (raw_text, model_used)."""
    provider, model, api_key = resolve(db)
    service = _PROVIDERS[provider]
    raw = await service.complete(prompt, api_key, model)
    return raw, model


async def test_connection(provider: str, api_key: str, model: str) -> tuple[bool, str]:
    """Send a tiny prompt to verify a key works. Returns (ok, message)."""
    if provider not in _PROVIDERS:
        return False, f"Unknown provider: {provider}"
    service = _PROVIDERS[provider]
    try:
        text = await service.complete(
            'Reply with the single word: OK', api_key, model
        )
        return True, (text or "").strip()[:120] or "Connected."
    except Exception as exc:  # noqa: BLE001 - surface any provider error to UI
        return False, str(exc)
