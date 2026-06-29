"""Parses structured AI JSON output with robust fallback handling."""
import json
import re

from backend import config

_JSON_BLOCK = re.compile(r"\{.*\}", re.DOTALL)


def _coerce_category(value: str) -> str:
    if not value:
        return "General Query"
    value = value.strip()
    # Exact match first.
    for cat in config.CATEGORIES:
        if value.lower() == cat.lower():
            return cat
    # Loose match ignoring spaces/slashes (e.g. "Refund/Return").
    norm = re.sub(r"[^a-z]", "", value.lower())
    for cat in config.CATEGORIES:
        if re.sub(r"[^a-z]", "", cat.lower()) == norm:
            return cat
    return "General Query"


def _coerce_sentiment(value: str) -> str:
    if not value:
        return "Neutral"
    value = value.strip().lower()
    for s in config.SENTIMENTS:
        if value == s.lower() or value.startswith(s.lower()):
            return s
    return "Neutral"


def parse(raw: str) -> dict:
    """Parse raw model output into {category, sentiment, reply}.

    Always returns a usable dict, even if the model returned malformed JSON.
    """
    result = {"category": "General Query", "sentiment": "Neutral", "reply": ""}
    if not raw:
        return result

    text = raw.strip()
    # Strip markdown code fences if present.
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?", "", text)
        text = re.sub(r"\n?```$", "", text).strip()

    data = None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = _JSON_BLOCK.search(text)
        if match:
            try:
                data = json.loads(match.group(0))
            except json.JSONDecodeError:
                data = None

    if isinstance(data, dict):
        result["category"] = _coerce_category(str(data.get("category", "")))
        result["sentiment"] = _coerce_sentiment(str(data.get("sentiment", "")))
        result["reply"] = str(data.get("reply", "")).strip()
    else:
        # Total failure to parse — use the raw text as the reply.
        result["reply"] = text

    if not result["reply"]:
        result["reply"] = "Thank you for reaching out. Our team will follow up shortly."
    return result
