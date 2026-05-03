"""
simulate.py – LOCAL terminal simulator for testing without WhatsApp/Twilio

Simulates a full conversation flow:
  - Intent detection
  - Lead creation & updates
  - Follow-up scheduling
  - Admin view

Usage:
    python simulate.py
    python simulate.py --phone +919876543210   # use a specific test number
"""

import sys
import time
import argparse
from datetime import datetime

from database import init_db, upsert_lead, get_lead, add_interest, log_message, bump_follow_up, update_lead_stage
from ai_engine import detect_intent, build_response


def print_banner():
    print("\n" + "="*60)
    print("  🎓  EduPath Academy – AI Enquiry Assistant Simulator")
    print("  📱  WhatsApp-style Terminal Interface")
    print("="*60)
    print("  Commands: 'quit' to exit | 'lead' to view your lead info")
    print("  'admin' to open admin view | 'clear' to reset conversation")
    print("="*60 + "\n")


def print_bot(text: str):
    """Pretty-print bot messages with typing simulation."""
    print(f"\n  🤖  EduPath Bot")
    print(f"  {'─'*50}")
    for line in text.split("\n"):
        time.sleep(0.02)
        print(f"     {line}")
    print(f"  {'─'*50}")
    timestamp = datetime.now().strftime("%I:%M %p")
    print(f"  ✓✓ {timestamp}\n")


def print_user(text: str):
    timestamp = datetime.now().strftime("%I:%M %p")
    print(f"\n  👤  You  [{timestamp}]")
    print(f"  {'─'*50}")
    print(f"     {text}")
    print(f"  {'─'*50}\n")


def run_simulation(phone: str):
    init_db()
    print_banner()

    # Ensure fresh lead
    upsert_lead(phone)
    lead = get_lead(phone)
    print(f"  ℹ️  Test phone number: {phone}\n")

    while True:
        try:
            user_input = input("  You ▶  ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\n  👋  Goodbye! Session ended.\n")
            break

        if not user_input:
            continue

        # ── Special simulator commands ────────────────────────────────────────
        if user_input.lower() == "quit":
            print("\n  👋  Goodbye! Session ended.\n")
            break

        if user_input.lower() == "lead":
            lead = get_lead(phone)
            print(f"\n  📋  Your Lead Record:")
            for k, v in (lead or {}).items():
                print(f"       {k:<20}: {v}")
            print()
            continue

        if user_input.lower() == "admin":
            import admin_dashboard
            admin_dashboard.print_leads()
            admin_dashboard.print_stats()
            continue

        if user_input.lower() == "clear":
            upsert_lead(phone, name=None, email=None, interested_in="[]", stage="new",
                        follow_up_count=0, notes=None)
            print("  🔄  Lead data cleared. Starting fresh!\n")
            continue

        # ── Normal message flow ────────────────────────────────────────────────
        print_user(user_input)
        log_message(phone, "inbound", user_input)

        analysis = detect_intent(user_input)
        intent   = analysis["intent"]
        course   = analysis["course"]
        entities = analysis["entities"]

        # Update lead
        updates = {"last_contact": datetime.now().isoformat()}
        if "name" in entities:
            updates["name"] = entities["name"]
        if "email" in entities:
            updates["email"] = entities["email"]
        if course:
            add_interest(phone, course)
        if intent == "enroll":
            update_lead_stage(phone, "hot")
        elif intent in ("greeting", "course_list", "help"):
            update_lead_stage(phone, "engaged")
        upsert_lead(phone, **updates)
        bump_follow_up(phone)

        lead = get_lead(phone)
        reply = build_response(intent, course, lead, user_input)
        log_message(phone, "outbound", reply)

        print_bot(reply)

        # Debug hint
        print(f"  [DEBUG] intent={intent} | course={course} | entities={entities}\n")


def run_demo_script():
    """Auto-run a scripted demo conversation."""
    phone = "whatsapp:+919999999999"
    init_db()

    test_messages = [
        "Hi",
        "I want to learn Python",
        "What is the fee?",
        "Can I get a demo class?",
        "My name is Arjun Kumar",
        "my email is arjun@example.com",
        "I want to enroll",
        "Thank you!",
    ]

    print_banner()
    print("  🎬  Running DEMO script automatically...\n")
    upsert_lead(phone)

    for msg in test_messages:
        print_user(msg)
        time.sleep(0.5)

        log_message(phone, "inbound", msg)
        analysis = detect_intent(msg)
        intent, course, entities = analysis["intent"], analysis["course"], analysis["entities"]

        updates = {"last_contact": datetime.now().isoformat()}
        if "name" in entities: updates["name"] = entities["name"]
        if "email" in entities: updates["email"] = entities["email"]
        if course: add_interest(phone, course)
        if intent == "enroll": update_lead_stage(phone, "hot")
        elif intent in ("greeting","course_list","help"): update_lead_stage(phone, "engaged")
        upsert_lead(phone, **updates)

        lead = get_lead(phone)
        reply = build_response(intent, course, lead, msg)
        log_message(phone, "outbound", reply)
        print_bot(reply)
        time.sleep(1)

    print("\n  ✅  Demo complete! Showing lead record:\n")
    import admin_dashboard
    admin_dashboard.print_leads()
    admin_dashboard.print_stats()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="EduPath WhatsApp Bot Simulator")
    parser.add_argument("--phone", default="whatsapp:+919876543210", help="Simulated phone number")
    parser.add_argument("--demo", action="store_true", help="Run auto demo script")
    args = parser.parse_args()

    if args.demo:
        run_demo_script()
    else:
        run_simulation(args.phone)
