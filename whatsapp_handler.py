"""
whatsapp_handler.py – Flask webhook for Twilio WhatsApp
Receives inbound messages and sends AI responses.
"""

from flask import Flask, request, Response
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client

from config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER
from database import (
    init_db, upsert_lead, get_lead, update_lead_stage,
    add_interest, log_message, bump_follow_up,
)
from ai_engine import detect_intent, build_response

app = Flask(__name__)

# Initialise DB on startup
init_db()


def send_whatsapp(to: str, body: str):
    """Send a WhatsApp message via Twilio REST API (used for follow-ups)."""
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    client.messages.create(
        from_=TWILIO_WHATSAPP_NUMBER,
        to=to,
        body=body,
    )


@app.route("/webhook", methods=["POST"])
def webhook():
    """Twilio WhatsApp webhook – handles inbound messages."""
    incoming_msg = request.form.get("Body", "").strip()
    from_number  = request.form.get("From", "").strip()   # e.g. whatsapp:+919876543210

    print(f"\n📩 [{from_number}] → {incoming_msg}")

    # ── Ensure lead exists ────────────────────────────────────────────────────
    lead = get_lead(from_number)
    if lead is None:
        upsert_lead(from_number)
        lead = get_lead(from_number)

    log_message(from_number, "inbound", incoming_msg)

    # ── Detect intent ─────────────────────────────────────────────────────────
    analysis = detect_intent(incoming_msg)
    intent   = analysis["intent"]
    course   = analysis["course"]
    entities = analysis["entities"]

    # ── Update lead with any captured entities ────────────────────────────────
    updates = {"last_contact": __import__("datetime").datetime.now().isoformat()}

    if "name" in entities:
        updates["name"] = entities["name"]
    if "email" in entities:
        updates["email"] = entities["email"]
    if course:
        add_interest(from_number, course)
    if intent == "enroll":
        update_lead_stage(from_number, "hot")
    elif intent in ("greeting", "course_list", "help"):
        update_lead_stage(from_number, "engaged")

    upsert_lead(from_number, **updates)
    bump_follow_up(from_number)   # refresh follow-up timer on activity

    # ── Build reply ───────────────────────────────────────────────────────────
    lead = get_lead(from_number)  # reload after updates
    reply = build_response(intent, course, lead, incoming_msg)

    print(f"📤 [{from_number}] ← {reply[:80]}…")
    log_message(from_number, "outbound", reply)

    # ── Return TwiML ──────────────────────────────────────────────────────────
    resp = MessagingResponse()
    resp.message(reply)
    return Response(str(resp), mimetype="application/xml")


@app.route("/health", methods=["GET"])
def health():
    return {"status": "ok", "service": "EduPath Enquiry Assistant"}, 200


if __name__ == "__main__":
    print("🚀 Starting WhatsApp Enquiry Bot…")
    app.run(debug=True, port=5000)
