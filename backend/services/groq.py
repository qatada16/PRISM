"""Groq integration (OpenAI-compatible chat completions API)."""
import httpx

API_URL = "https://api.groq.com/openai/v1/chat/completions"


async def complete(prompt: str, api_key: str, model: str = "llama-3.3-70b-versatile") -> str:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(API_URL, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"Unexpected Groq response: {data}") from exc
