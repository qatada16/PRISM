"""Environment variables, constants, and defaults for Prism."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Resolve paths relative to the backend directory so the app runs from anywhere.
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"

load_dotenv(PROJECT_DIR / ".env")

# --- Server -----------------------------------------------------------------
HOST = os.getenv("PRISM_HOST", "0.0.0.0")
PORT = int(os.getenv("PRISM_PORT", "8000"))

# --- Database ---------------------------------------------------------------
DB_URL = os.getenv("PRISM_DB_URL", f"sqlite:///{BACKEND_DIR / 'prism.db'}")

# --- Encryption -------------------------------------------------------------
# If no key is provided we derive a stable one from a file so keys survive
# restarts during local development. In production set PRISM_SECRET_KEY.
SECRET_KEY = os.getenv("PRISM_SECRET_KEY", "").strip()

# --- AI model catalogue -----------------------------------------------------
# provider -> list of models, with a "free" flag for UI badges.
MODEL_CATALOG = {
    "gemini": {
        "label": "Google Gemini",
        "models": [
            {"id": "gemini-2.5-flash", "free": True},
        ],
    },
    "groq": {
        "label": "Groq",
        "models": [
            {"id": "llama-3.3-70b-versatile", "free": True},
            {"id": "mixtral-8x7b-32768", "free": True},
            {"id": "llama-3.1-8b-instant", "free": True},
        ],
    },
    "openrouter": {
        "label": "OpenRouter",
        "models": [
            {"id": "mistralai/mistral-7b-instruct", "free": True},
            {"id": "meta-llama/llama-3-8b-instruct", "free": True},
        ],
    },
    "openai": {
        "label": "OpenAI",
        "models": [
            {"id": "gpt-4o-mini", "free": False},
            {"id": "gpt-4o", "free": False},
        ],
    },
}

PROVIDERS = list(MODEL_CATALOG.keys())

# --- Classification taxonomy ------------------------------------------------
CATEGORIES = [
    "Complaint",
    "Refund / Return",
    "Sales Inquiry",
    "Delivery Question",
    "Account / Technical Issue",
    "General Query",
    "Spam",
]

# 2-letter abbreviations used by the UI category pills.
CATEGORY_ABBREV = {
    "Complaint": "CP",
    "Refund / Return": "RF",
    "Sales Inquiry": "SI",
    "Delivery Question": "DQ",
    "Account / Technical Issue": "AT",
    "General Query": "GQ",
    "Spam": "SP",
}

SENTIMENTS = ["Positive", "Neutral", "Negative"]

TONES = ["Professional", "Friendly", "Formal", "Concise"]

# --- Default admin settings -------------------------------------------------
DEFAULT_SYSTEM_PROMPT = """\
You are Prism, a customer support intelligence engine.
Given a customer message, return ONLY a valid JSON object with exactly these keys:
- "category": one of {categories}
- "sentiment": one of [Positive, Neutral, Negative]
- "reply": a professional auto-reply from {company_name}. Tone: {tone}. Max length: {max_words} words. End with: {signoff}

Return nothing except the JSON object. No markdown. No explanation."""

DEFAULT_SETTINGS = {
    "active_provider": "groq",
    "active_model": "llama-3.3-70b-versatile",
    "system_prompt": DEFAULT_SYSTEM_PROMPT,
    "tone": "Professional",
    "max_words": "150",
    "company_name": "Acme Support",
    "signoff": "Warm regards, Support Team",
    # JSON-encoded list of {name, enabled} preserving order.
    "categories": "",
}
