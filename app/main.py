import os
from xml.sax.saxutils import escape
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from . import store
from .agent import BUSINESS, STEPS, clean, llm_reply, next_prompt, summarize

app = FastAPI(title="FrontDesk AI")
store.init_db()
sessions: dict[str, dict] = {}  # call_sid -> booking state (demo; use Redis/Postgres in prod)
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def twiml(body: str) -> PlainTextResponse:
    return PlainTextResponse(f'<?xml version="1.0" encoding="UTF-8"?><Response>{body}</Response>',
                             media_type="application/xml")

def gather(prompt: str) -> PlainTextResponse:
    return twiml(f'<Gather input="speech" action="/voice/step" method="POST" speechTimeout="auto" '
                 f'language="en-US"><Say>{escape(prompt)}</Say></Gather>'
                 f'<Say>Sorry, I did not hear that. Please call back.</Say>')

async def send_sms(phone: str, body: str, kind: str):
    """Mock by default (stored + dashboard). Real Twilio if env keys set."""
    msg = store.save_message(phone, body, kind)
    sid, token, frm = os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"), os.getenv("TWILIO_PHONE_NUMBER")
    if sid and token and frm and phone:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10) as c:
                await c.post(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                             auth=(sid, token), data={"From": frm, "To": phone, "Body": body})
            msg["sent_via"] = "twilio"
        except Exception as e:
            msg["sent_via"] = f"mock (twilio failed: {e})"
    else:
        msg["sent_via"] = "mock"
    return msg

@app.get("/health")
def health(): return {"ok": True, "business": BUSINESS, "mock_llm": not bool(os.getenv("ANTHROPIC_API_KEY")),
                      "mock_twilio": not bool(os.getenv("TWILIO_ACCOUNT_SID"))}

@app.post("/voice")
async def voice(CallSid: str = Form("demo-call"), From: str = Form("")):
    sessions[CallSid] = {"phone": From}
    store.save_call(CallSid, From, "in-progress")
    return gather(f"Hello, thanks for calling {BUSINESS}. I can book your service visit. May I have your name?")

@app.post("/voice/step")
async def voice_step(CallSid: str = Form("demo-call"), From: str = Form(""), SpeechResult: str = Form("")):
    state = sessions.setdefault(CallSid, {"phone": From})
    key, _ = next_prompt(state)
    if key:
        state[key] = clean(SpeechResult) or "not provided"
    nxt, prompt = next_prompt(state)
    if nxt:
        polished = await llm_reply(state, SpeechResult)
        return gather(polished or prompt)
    summary = summarize(state)
    booking = store.save_booking(call_sid=CallSid, name=state.get("name"), service=state.get("service"),
        address=state.get("address"), preferred_time=state.get("preferred_time"),
        phone=state.get("phone") or From, status="booked", summary=summary)
    store.save_call(CallSid, state.get("phone") or From, "completed", summary)
    await send_sms(booking["phone"],
        f"{BUSINESS}: You're booked for {booking['service']} ({booking['preferred_time']}). Ref {booking['id']}. Reply STOP to opt out.",
        "booking-confirmation")
    sessions.pop(CallSid, None)
    return twiml(f"<Say>Perfect. {escape(summary)} We have sent a text confirmation. Goodbye.</Say><Hangup/>")

@app.post("/voice/status")
async def voice_status(CallSid: str = Form(""), From: str = Form(""), CallStatus: str = Form("")):
    """Twilio status callback: missed-call text-back."""
    if CallStatus in ("no-answer", "busy", "failed", "canceled"):
        store.save_call(CallSid, From, CallStatus, "Missed call — text-back sent")
        msg = await send_sms(From, f"Sorry we missed your call at {BUSINESS}. Reply with the service you need and a preferred time, and we'll book you in.",
                             "missed-call-textback")
        return JSONResponse({"textback": msg})
    store.save_call(CallSid, From, CallStatus or "unknown")
    return JSONResponse({"ok": True})

@app.post("/sms")
async def sms(From: str = Form(""), Body: str = Form("")):
    """Inbound SMS: create a callback booking request."""
    booking = store.save_booking(call_sid="sms", name="SMS lead", service=clean(Body), address="",
        preferred_time="", phone=From, status="callback-requested", summary=f"SMS lead: {clean(Body)}")
    await send_sms(From, f"Thanks! {BUSINESS} will call you back shortly to confirm. Ref {booking['id']}.", "sms-ack")
    return twiml("")  # ack already sent via API/mock; empty TwiML avoids double-send

@app.get("/api/bookings")
def bookings(): return store.list_bookings()

@app.get("/api/calls")
def calls(): return store.list_calls()

@app.get("/api/messages")
def messages(): return store.list_messages()

@app.get("/", response_class=HTMLResponse)
def dashboard():
    return open(os.path.join(BASE, "static", "index.html")).read()

app.mount("/static", StaticFiles(directory=os.path.join(BASE, "static")), name="static")
