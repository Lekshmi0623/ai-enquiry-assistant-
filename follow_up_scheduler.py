"""
follow_up_scheduler.py – Background job that auto-sends follow-up messages
Run this in a separate process or use a cron job / APScheduler.

Usage:
    python follow_up_scheduler.py               # run once
    python follow_up_scheduler.py --loop        # run every 30 min (blocking)
"""

import sys
import time
import logging
from datetime import datetime

from config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_NUMBER
from database import (
    init_db, leads_needing_follow_up, bump_follow_up,
    log_message, get_pending_follow_ups, mark_follow_up_sent,
)
from ai_engine import follow_up_message

logging.basicConfig(
    filename="logs/follow_up.log",
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
)
logger = logging.getLogger(__name__)


def send_via_twilio(to: str, body: str):
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        client.messages.create(from_=TWILIO_WHATSAPP_NUMBER, to=to, body=body)
        return True
    except Exception as e:
        logger.error(f"Twilio error sending to {to}: {e}")
        return False


def run_follow_ups():
    """Check and send pending follow-ups."""
    import pathlib
    pathlib.Path("logs").mkdir(exist_ok=True)

    init_db()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"\n⏰  Follow-up check at {now_str}")

    # 1. Queue-based follow-ups (explicitly scheduled)
    pending = get_pending_follow_ups()
    print(f"   📬 Pending queue items : {len(pending)}")
    for item in pending:
        success = send_via_twilio(item["phone"], item["message"])
        if success:
            mark_follow_up_sent(item["id"])
            log_message(item["phone"], "outbound", item["message"])
            print(f"   ✅ Sent queued follow-up to {item['phone']}")
        else:
            print(f"   ❌ Failed queued follow-up to {item['phone']}")

    # 2. Lead-level automated follow-ups
    leads = leads_needing_follow_up()
    print(f"   👥 Leads needing follow-up: {len(leads)}")
    for lead in leads:
        count = lead.get("follow_up_count") or 0
        msg = follow_up_message(lead, count)
        success = send_via_twilio(lead["phone"], msg)
        if success:
            bump_follow_up(lead["phone"])
            log_message(lead["phone"], "outbound", msg)
            print(f"   ✅ Follow-up #{count+1} sent to {lead['phone']}")
            logger.info(f"Follow-up #{count+1} sent to {lead['phone']}")
        else:
            print(f"   ❌ Failed follow-up to {lead['phone']}")
            logger.warning(f"Failed follow-up to {lead['phone']}")

    print("   ✔  Follow-up run complete.\n")


if __name__ == "__main__":
    loop_mode = "--loop" in sys.argv
    if loop_mode:
        interval = 30 * 60  # 30 minutes
        print(f"🔄  Running in loop mode (every 30 minutes). Press Ctrl+C to stop.")
        while True:
            run_follow_ups()
            time.sleep(interval)
    else:
        run_follow_ups()
