"""All database read/write operations, plus API-key encryption helpers."""
import base64
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import func
from sqlalchemy.orm import Session

from backend import config
from backend.database.models import ApiKey, Message, Setting


# --- Encryption -------------------------------------------------------------

def _fernet() -> Fernet:
    """Return a Fernet built from the configured secret.

    If PRISM_SECRET_KEY is unset, derive and persist a stable key on disk so
    encrypted values remain readable across restarts during development.
    """
    secret = config.SECRET_KEY
    if not secret:
        key_file = config.BACKEND_DIR / ".prism_secret"
        if key_file.exists():
            secret = key_file.read_text().strip()
        else:
            secret = Fernet.generate_key().decode()
            key_file.write_text(secret)
    # Accept either a raw Fernet key or any passphrase (derive a Fernet key).
    try:
        return Fernet(secret.encode())
    except (ValueError, TypeError):
        digest = hashlib.sha256(secret.encode()).digest()
        return Fernet(base64.urlsafe_b64encode(digest))


def encrypt(plaintext: str) -> str:
    return _fernet().encrypt(plaintext.encode()).decode()


def decrypt(ciphertext: str) -> str:
    try:
        return _fernet().decrypt(ciphertext.encode()).decode()
    except (InvalidToken, ValueError):
        return ""


# --- Settings ---------------------------------------------------------------

def get_setting(db: Session, key: str, default: Optional[str] = None) -> Optional[str]:
    row = db.get(Setting, key)
    return row.value if row else default


def get_all_settings(db: Session) -> dict:
    rows = db.query(Setting).all()
    return {r.key: r.value for r in rows}


def set_setting(db: Session, key: str, value: str) -> None:
    row = db.get(Setting, key)
    if row:
        row.value = value
    else:
        db.add(Setting(key=key, value=value))
    db.commit()


def ensure_defaults(db: Session) -> None:
    """Populate any missing settings with their defaults."""
    for key, value in config.DEFAULT_SETTINGS.items():
        if db.get(Setting, key) is None:
            if key == "categories" and not value:
                value = json.dumps(
                    [{"name": c, "enabled": True} for c in config.CATEGORIES]
                )
            db.add(Setting(key=key, value=value))
    db.commit()


def get_categories(db: Session) -> list:
    """Return ordered category config: [{name, enabled}, ...]."""
    raw = get_setting(db, "categories", "")
    if raw:
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            pass
    return [{"name": c, "enabled": True} for c in config.CATEGORIES]


def set_categories(db: Session, categories: list) -> None:
    set_setting(db, "categories", json.dumps(categories))


# --- API keys ---------------------------------------------------------------

def save_api_key(db: Session, provider: str, plaintext_key: str) -> None:
    encrypted = encrypt(plaintext_key)
    row = db.get(ApiKey, provider)
    if row:
        row.encrypted_key = encrypted
        row.created_at = datetime.utcnow()
    else:
        db.add(ApiKey(provider=provider, encrypted_key=encrypted))
    db.commit()


def get_api_key(db: Session, provider: str) -> Optional[str]:
    """Return the decrypted key for a provider, or None."""
    row = db.get(ApiKey, provider)
    if not row:
        return None
    return decrypt(row.encrypted_key)


def get_api_key_masks(db: Session) -> dict:
    """Return provider -> last-4-chars mask for keys that exist."""
    masks = {}
    for row in db.query(ApiKey).all():
        plain = decrypt(row.encrypted_key)
        masks[row.provider] = ("…" + plain[-4:]) if plain else "(unreadable)"
    return masks


def delete_api_key(db: Session, provider: str) -> None:
    row = db.get(ApiKey, provider)
    if row:
        db.delete(row)
        db.commit()


# --- Messages ---------------------------------------------------------------

def create_message(
    db: Session,
    content: str,
    category: str,
    sentiment: str,
    reply: str,
    model_used: str,
) -> Message:
    msg = Message(
        content=content,
        category=category,
        sentiment=sentiment,
        reply=reply,
        model_used=model_used,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return msg


def list_messages(
    db: Session,
    search: Optional[str] = None,
    category: Optional[str] = None,
    sentiment: Optional[str] = None,
    limit: int = 200,
) -> list:
    q = db.query(Message)
    if search:
        q = q.filter(Message.content.ilike(f"%{search}%"))
    if category:
        q = q.filter(Message.category == category)
    if sentiment:
        q = q.filter(Message.sentiment == sentiment)
    return q.order_by(Message.created_at.desc()).limit(limit).all()


def clear_messages(db: Session) -> int:
    count = db.query(func.count(Message.id)).scalar() or 0
    db.query(Message).delete()
    db.commit()
    return count
