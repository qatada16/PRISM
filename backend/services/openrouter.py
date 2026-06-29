"""OpenRouter integration (OpenAI-compatible chat completions API)."""
import httpx

API_URL = "https://openrouter.ai/api/v1/chat/completions"


async def complete(prompt: str, api_key: str, model: str = "mistralai/mistral-7b-instruct") -> str:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "http://localhost:8000",
        "X-Title": "Prism",
    }
    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(API_URL, json=payload, headers=headers)
        resp.raise_for_status()
        data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise RuntimeError(f"Unexpected OpenRouter response: {data}") from exc
