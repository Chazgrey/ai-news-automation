import json
import re
from urllib.parse import parse_qs

from fastapi import FastAPI, Request

app = FastAPI()

KEYWORDS = [
    "artificial intelligence", "ai", "generative ai", "openai", "anthropic",
    "claude", "chatgpt", "gemini", "llm", "llms", "large language model",
    "ai agent", "ai agents", "machine learning", "deep learning", "ai tool",
    "ai tools", "ai automation", "ai model", "robotics",
]
PATTERNS = [re.compile(r"\b" + re.escape(k) + r"\b") for k in KEYWORDS]


async def read_payload(request: Request) -> dict:
    """Accepts JSON, form-encoded, or plain-text bodies."""
    raw = (await request.body()).decode("utf-8", errors="replace").strip()
    if not raw:
        return {}
    ctype = request.headers.get("content-type", "")
    if "json" in ctype or raw.startswith("{"):
        try:
            data = json.loads(raw, strict=False)
            return data if isinstance(data, dict) else {}
        except json.JSONDecodeError:
            pass
    if "x-www-form-urlencoded" in ctype:
        return {k: v[0] for k, v in parse_qs(raw).items()}
    return {"text": raw}


@app.get("/")
def health():
    return {"status": "ok"}


@app.get("/version")
def version():
    return {"version": "v4"}


@app.post("/pick")
async def pick(request: Request):
    data = await read_payload(request)
    headlines = data.get("headlines")
    if isinstance(headlines, str):
        headlines = headlines.splitlines()
    if not headlines:
        headlines = str(data.get("headlines_text", "")).splitlines()

    seen, scored = set(), []
    for h in headlines:
        headline = str(h).strip()
        key = headline.lower()
        if not key or key in seen:
            continue
        seen.add(key)
        score = sum(1 for p in PATTERNS if p.search(key))
        if score > 0:
            scored.append({"headline": headline, "score": score})

    scored.sort(key=lambda x: x["score"], reverse=True)

    if not scored:
        return {"top": [], "headline": "", "relevant": False,
                "message": "No relevant AI news stories found."}

    return {"top": scored[:1], "headline": scored[0]["headline"], "relevant": True}


@app.post("/split")
async def split(request: Request):
    data = await read_payload(request)
    text = str(data.get("text", ""))
    parts = [p.strip() for p in text.split("---") if p.strip()]
    posts = [{"text": p, "length": len(p), "valid": len(p) <= 280} for p in parts]
    valid = [p for p in posts if p["valid"]]
    best = valid[0]["text"] if valid else ""
    return {"posts": posts, "best": best, "length": len(best), "valid": bool(best)}