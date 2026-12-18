import os, sys
os.environ["DATABASE_PATH"] = "/tmp/frontdesk-test.db"
if os.path.exists("/tmp/frontdesk-test.db"): os.remove("/tmp/frontdesk-test.db")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app)

def test_health(): assert c.get("/health").json()["ok"]

def test_full_booking_flow():
    r = c.post("/voice", data={"CallSid":"t1","From":"+15551234567"})
    assert "May I have your name" in r.text and "<Gather" in r.text
    for answer in ["Priya Sharma","plumbing leak repair","12 MG Road Bengaluru","tomorrow morning"]:
        r = c.post("/voice/step", data={"CallSid":"t1","From":"+15551234567","SpeechResult":answer})
    assert "booked" in r.text.lower() or "Perfect" in r.text
    bookings = c.get("/api/bookings").json()
    assert bookings[0]["name"] == "Priya Sharma" and bookings[0]["status"] == "booked"
    assert "leak" in bookings[0]["summary"]
    msgs = c.get("/api/messages").json()
    assert any(m["kind"]=="booking-confirmation" for m in msgs)

def test_missed_call_textback():
    r = c.post("/voice/status", data={"CallSid":"t2","From":"+15559999999","CallStatus":"no-answer"})
    assert r.json()["textback"]["kind"] == "missed-call-textback"

def test_sms_lead():
    c.post("/sms", data={"From":"+15558888888","Body":"AC repair Saturday"})
    assert any(b["status"]=="callback-requested" for b in c.get("/api/bookings").json())

def test_dashboard():
    assert "FrontDesk AI" in c.get("/").text
