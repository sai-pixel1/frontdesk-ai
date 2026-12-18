#!/usr/bin/env bash
# Mock demo without Twilio keys: simulates a full call against local server
set -e; B=${BASE:-http://localhost:8000}
curl -s -X POST $B/voice -d 'CallSid=demo1&From=%2B15551234567'; echo
for a in "Priya Sharma" "plumbing leak repair" "12 MG Road Bengaluru" "tomorrow morning"; do
  curl -s -X POST $B/voice/step --data-urlencode "CallSid=demo1" --data-urlencode "From=+15551234567" --data-urlencode "SpeechResult=$a"; echo
done
curl -s -X POST $B/voice/status -d 'CallSid=demo2&From=%2B15559999999&CallStatus=no-answer'; echo
curl -s $B/api/bookings; echo
