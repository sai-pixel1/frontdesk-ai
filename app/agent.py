"""Receptionist brain. Mock rule-based flow by default; optional Claude via env."""
import os, re

STEPS = [
    ("name", "Thanks for calling FrontDesk AI home services. May I have your name?"),
    ("service", "What service do you need today? For example, plumbing leak repair, HVAC, or electrical."),
    ("address", "What is the service address?"),
    ("preferred_time", "When would you prefer the visit? For example, tomorrow morning."),
]
BUSINESS = os.getenv("BUSINESS_NAME", "FrontDesk AI Home Services")

def next_prompt(state: dict):
    for key, prompt in STEPS:
        if not state.get(key):
            return key, prompt
    return None, None

def summarize(state: dict) -> str:
    return (f"{state.get('name','Customer')} booked {state.get('service','a service')} "
            f"at {state.get('address','address pending')}, preferred {state.get('preferred_time','time pending')}.")

def clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip()[:300]

async def llm_reply(state: dict, user_text: str):
    """Optional Claude polish; returns None in mock mode / on any failure."""
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        return None
    try:
        import httpx
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post("https://api.anthropic.com/v1/messages",
                headers={"x-api-key": key, "anthropic-version": "2023-06-01"},
                json={"model": os.getenv("ANTHROPIC_MODEL","claude-sonnet-4-5"), "max_tokens": 120,
                      "system": f"You are a friendly receptionist for {BUSINESS}. Ask only the next missing booking detail. Known: {state}",
                      "messages": [{"role":"user","content": user_text}]})
            return r.json()["content"][0]["text"]
    except Exception:
        return None
