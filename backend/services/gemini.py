"""Google Gemini integration."""
import httpx

API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"


async def complete(prompt: str, api_key: str, model: str = "gemini-2.5-flash") -> str:
    url = f"{API_BASE}/{model}:generateContent"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.4, "response_mime_type": "application/json"},
    }
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            url, params={"key": api_key}, json=payload
        )
        resp.raise_for_status()
        data = resp.json()
    try:
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"Unexpected Gemini response: {data}") from exc
