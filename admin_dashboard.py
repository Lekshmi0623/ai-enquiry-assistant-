"""
admin_dashboard.py – CLI tool to view leads, conversations, and stats
Usage:
    python admin_dashboard.py leads         # list all leads
    python admin_dashboard.py stats         # summary stats
    python admin_dashboard.py chat <phone>  # view conversation history
    python admin_dashboard.py export        # export leads to CSV
"""

import sys
import json
import csv
from datetime import datetime
from database import init_db, get_all_leads, get_conversation
from config import COURSES


STAGE_EMOJI = {
    "new":      "🆕",
    "engaged":  "💬",
    "hot":      "🔥",
    "enrolled": "✅",
    "cold":     "🧊",
}


def print_leads():
    leads = get_all_leads()
    if not leads:
        print("No leads yet.")
        return

    print(f"\n{'='*80}")
    print(f"  {'#':<4} {'Phone':<22} {'Name':<18} {'Stage':<10} {'Interested In':<30} {'Follow-ups'}")
    print(f"{'='*80}")
    for i, lead in enumerate(leads, 1):
        interests = json.loads(lead.get("interested_in") or "[]")
        course_names = ", ".join(
            COURSES[c]["name"].split("(")[0].strip() for c in interests if c in COURSES
        ) or "—"
        stage = lead.get("stage") or "new"
        emoji = STAGE_EMOJI.get(stage, "❓")
        print(
            f"  {i:<4} {lead['phone']:<22} {(lead.get('name') or '—'):<18} "
            f"{emoji} {stage:<8} {course_names:<30} {lead.get('follow_up_count') or 0}"
        )
    print(f"{'='*80}")
    print(f"  Total leads: {len(leads)}\n")


def print_stats():
    leads = get_all_leads()
    stages = {}
    for lead in leads:
        s = lead.get("stage") or "new"
        stages[s] = stages.get(s, 0) + 1

    course_counts = {}
    for lead in leads:
        interests = json.loads(lead.get("interested_in") or "[]")
        for c in interests:
            course_counts[c] = course_counts.get(c, 0) + 1

    print("\n📊  LEAD STATS")
    print("─" * 40)
    print("\n  By Stage:")
    for stage, count in sorted(stages.items()):
        bar = "█" * count
        print(f"    {STAGE_EMOJI.get(stage,'❓')} {stage:<12} {bar} {count}")

    print("\n  By Course Interest:")
    for course_key, count in sorted(course_counts.items(), key=lambda x: -x[1]):
        name = COURSES.get(course_key, {}).get("name", course_key)
        bar = "█" * count
        print(f"    📚 {name[:35]:<35} {bar} {count}")

    print(f"\n  Total Leads : {len(leads)}")
    enrolled = sum(1 for l in leads if l.get("stage") == "enrolled")
    hot      = sum(1 for l in leads if l.get("stage") == "hot")
    print(f"  Hot Leads   : {hot}")
    print(f"  Enrolled    : {enrolled}")
    if leads:
        print(f"  Conversion  : {enrolled/len(leads)*100:.1f}%")
    print()


def print_conversation(phone: str):
    messages = get_conversation(phone, limit=50)
    if not messages:
        print(f"No conversation found for {phone}")
        return

    print(f"\n💬  Conversation with {phone}")
    print("─" * 60)
    for msg in messages:
        ts = msg.get("timestamp", "")[:16]
        direction = msg.get("direction", "")
        prefix = "👤 User" if direction == "inbound" else "🤖 Bot "
        print(f"\n  [{ts}] {prefix}")
        for line in msg.get("body", "").split("\n"):
            print(f"    {line}")
    print("\n" + "─" * 60 + "\n")


def export_csv():
    leads = get_all_leads()
    filename = f"data/leads_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["id","phone","name","email","interested_in","stage",
                        "follow_up_count","last_contact","created_at","notes"],
        )
        writer.writeheader()
        writer.writerows(leads)
    print(f"✅  Exported {len(leads)} leads to {filename}")


if __name__ == "__main__":
    init_db()
    args = sys.argv[1:]

    if not args or args[0] == "leads":
        print_leads()
    elif args[0] == "stats":
        print_stats()
    elif args[0] == "chat" and len(args) > 1:
        print_conversation(args[1])
    elif args[0] == "export":
        export_csv()
    else:
        print(
            "\nUsage:\n"
            "  python admin_dashboard.py leads\n"
            "  python admin_dashboard.py stats\n"
            "  python admin_dashboard.py chat <phone>\n"
            "  python admin_dashboard.py export\n"
        )
