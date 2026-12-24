"""Optional API coach. Sends only recognized skill labels, never resume/job text."""
import os
import httpx

def coach(result: dict) -> tuple[str | None, str]:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        return None, "AI coach not configured; local recommendations remain available."
    prompt = ("Give 3 concise, honest portfolio and interview preparation suggestions. "
              "Never suggest fabricating experience. Skills present: " + ", ".join(result["matched"]) +
              ". Learning gaps: " + ", ".join(result["missing"]))
    try:
        response = httpx.post("https://api.openai.com/v1/chat/completions",
            headers={"Authorization": "Bearer "+key},
            json={"model":os.getenv("OPENAI_MODEL","gpt-4o-mini"),"messages":[{"role":"user","content":prompt}],"max_tokens":350},
            timeout=20)
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return str(content)[:3000], "AI tips generated from skill labels only."
    except Exception:
        return None, "AI coach unavailable; local recommendations remain available."
