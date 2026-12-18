# FrontDesk AI — AI receptionist for home-services booking

Built for the Twilio Voice AI Hackathon (deadline 26 Jan 2027 06:30 IST); doubles as a
client demo for voice-agent work. AI assistance used in development, disclosed.

## What it does
Answers a business phone line, greets the caller, captures **name → service → address →
preferred time** by speech, stores the booking, sends an SMS confirmation, and shows
bookings/calls/messages on a live dashboard. Missed calls trigger an automatic
**text-back**; inbound SMS creates a callback lead.

## Architecture
```
Caller ──► Twilio Voice ──webhook──► FastAPI /voice ──TwiML <Gather speech>──► /voice/step (loop)
                                        │  state machine (app/agent.py, optional Claude polish)
                                        ├─► SQLite bookings/calls/messages (app/store.py, Postgres-ready)
                                        ├─► SMS confirm / missed-call text-back (mock or Twilio API)
                                        └─► Dashboard /  +  /api/bookings|calls|messages
Twilio status callback ──► /voice/status (no-answer/busy/failed → text-back)
Inbound SMS ──► /sms (callback lead + ack)
```
Mock-first: runs and tests with **no keys**. Set env vars (see `.env.example`) for real
Twilio SMS and Claude-polished prompts. Next hackathon step: Twilio Conversation Relay
for real-time streaming voice instead of Gather turns.

## Run
```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --port 8000
# dashboard: http://localhost:8000   tests: .venv/bin/python -m pytest tests -q
bash demo.sh   # simulated full call + missed-call text-back, no keys needed
```

## Demo video
A <3-minute demo video (`frontdesk-ai-demo.mp4`, ~140s) is provided separately
from the source bundle (not committed to the repo); upload it to YouTube and link
it here / in the Devpost submission before submitting.

## Demo script (<3 min video)
1. Problem (20s): home-services firms miss calls = missed jobs; owners can't answer on-site.
2. Call the number (60s): “Priya Sharma… plumbing leak repair… 12 MG Road… tomorrow morning.”
   Agent confirms booking; SMS arrives on camera.
3. Dashboard (30s): booking + summary + confirmation text already there.
4. Missed call (20s): let it ring out → text-back SMS arrives; reply creates callback lead.
5. Close (20s): stack, guardrails (structured capture, no invented availability), roadmap
   (Conversation Relay, calendar check, human handoff, Jobber/Housecall Pro sync).

## Real Twilio setup (needs Teja)
1. Free Twilio account + hackathon promo code ($25 credit) — sign-up is the account owner's.
2. Buy/claim a voice+SMS number (US number easiest; India numbers have regulatory docs).
3. Deploy this app to a public HTTPS URL (Azure/AWS/GCP free tier) or ngrok for demo.
4. Number webhooks: Voice → `POST /voice`, Status callback → `POST /voice/status`,
   Messaging → `POST /sms`.
5. Put `TWILIO_ACCOUNT_SID/AUTH_TOKEN/PHONE_NUMBER` in host env (never commit).
6. Judges need the number/trigger in the Devpost submission; keep it live through judging.

## Guardrails / honesty
No invented availability or pricing; booking = request captured for owner confirmation.
SMS includes opt-out line. No real customer data in demo. Licence: MIT (see LICENSE).
