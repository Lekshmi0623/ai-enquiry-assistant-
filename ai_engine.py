"""
ai_engine.py – Intent detection + response generation
Works WITHOUT an API key (rule-based fallback) but uses GPT/Claude if configured.
"""

import re
import json
from config import COURSES, FAQS, INSTITUTION_NAME, OPENAI_API_KEY

# ─── Keyword maps ─────────────────────────────────────────────────────────────

COURSE_KEYWORDS = {
    "python":           ["python", "programming", "coding", "code", "py"],
    "data_science":     ["data science", "machine learning", "ml", "ai", "data", "analytics", "deep learning"],
    "web_dev":          ["web", "full stack", "frontend", "backend", "react", "node", "html", "css", "javascript"],
    "ai_automation":    ["automation", "workflow", "n8n", "zapier", "no-code", "nocode", "low-code"],
    "digital_marketing":["marketing", "seo", "digital", "social media", "google ads", "sem"],
}

INTENT_KEYWORDS = {
    "greeting":     ["hi", "hello", "hey", "namaste", "good morning", "good evening", "start"],
    "course_list":  ["courses", "programs", "what do you offer", "offerings", "what can i learn", "list"],
    "fee":          ["fee", "cost", "price", "how much", "charge", "payment", "emi", "discount"],
    "schedule":     ["schedule", "timing", "time", "when", "batch", "weekend", "weekday"],
    "certificate":  ["certificate", "certification", "certified", "recognized"],
    "placement":    ["placement", "job", "career", "hire", "internship", "salary"],
    "demo":         ["demo", "free class", "trial", "try", "sample"],
    "enroll":       ["enroll", "join", "register", "admission", "book", "sign up", "i want to"],
    "refund":       ["refund", "cancel", "money back"],
    "contact":      ["contact", "speak", "call", "email", "talk to", "human", "agent"],
    "name_capture": ["my name is", "i am", "this is", "i'm"],
    "email_capture":["@"],
    "thanks":       ["thank", "thanks", "ok", "okay", "great", "got it", "noted", "perfect"],
    "help":         ["help", "?", "what", "how", "support"],
}


# ─── Simple intent classifier ─────────────────────────────────────────────────

def detect_intent(text: str) -> dict:
    text_l = text.lower().strip()

    result = {"intent": "unknown", "course": None, "entities": {}}

    # Course detection
    for course_key, keywords in COURSE_KEYWORDS.items():
        for kw in keywords:
            if kw in text_l:
                result["course"] = course_key
                break

    # Intent detection (ordered priority)
    for intent, keywords in INTENT_KEYWORDS.items():
        for kw in keywords:
            if kw in text_l:
                result["intent"] = intent
                break
        if result["intent"] != "unknown":
            break

    # Entity extraction
    email_match = re.search(r"[\w.\-+]+@[\w.\-]+\.\w+", text)
    if email_match:
        result["entities"]["email"] = email_match.group()
        if result["intent"] == "unknown":
            result["intent"] = "email_capture"

    name_match = re.search(r"(?:my name is|i am|i'm|this is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)", text, re.IGNORECASE)
    if name_match:
        result["entities"]["name"] = name_match.group(1).strip().title()
        if result["intent"] == "unknown":
            result["intent"] = "name_capture"

    return result


# ─── Response builder ─────────────────────────────────────────────────────────

def build_response(intent: str, course_key: str | None, lead: dict | None, user_text: str) -> str:

    name = (lead or {}).get("name") or "there"

    if intent == "greeting":
        return (
            f"👋 Hello {name}! Welcome to *{INSTITUTION_NAME}* 🎓\n\n"
            "I'm your AI Enquiry Assistant. I can help you with:\n"
            "📚 Course details & fees\n"
            "🗓️ Batch schedules\n"
            "🎓 Certifications & placements\n"
            "🆓 Free demo class booking\n\n"
            "Type *courses* to see all programs, or tell me what you'd like to learn! 😊"
        )

    if intent == "course_list":
        lines = ["📚 *Our Current Programs:*\n"]
        for key, c in COURSES.items():
            lines.append(f"  • *{c['name']}* ({c['duration']}) – {c['fee']}")
        lines.append("\nReply with a course name for full details, fees & schedule! 👇")
        return "\n".join(lines)

    if course_key and course_key in COURSES:
        c = COURSES[course_key]
        highlights = "\n".join(f"   ✅ {h}" for h in c["highlights"])
        return (
            f"🎓 *{c['name']}*\n\n"
            f"🆔 Course Code : {c['id']}\n"
            f"⏱️ Duration    : {c['duration']}\n"
            f"💰 Fee         : {c['fee']}\n"
            f"🗓️ Schedule    : {c['schedule']}\n"
            f"💻 Mode        : {c['mode']}\n"
            f"📜 Certificate : {c['certification']}\n"
            f"🚀 Next Batch  : {c['next_batch']}\n"
            f"🪑 Seats Left  : {c['seats_left']}\n\n"
            f"🌟 *Highlights:*\n{highlights}\n\n"
            "Reply *enroll* to register, *demo* for a free class, or ask me anything! 😊"
        )

    if intent == "fee":
        return (
            "💰 *Fee & Payment Info:*\n\n"
            + "\n".join(f"  • {c['name']}: *{c['fee']}*" for c in COURSES.values())
            + f"\n\n{FAQS['payment']}\n\n"
            "Type a course name for detailed info or *enroll* to register!"
        )

    if intent == "schedule":
        lines = ["🗓️ *Batch Schedules:*\n"]
        for c in COURSES.values():
            lines.append(f"  • *{c['name']}*\n    {c['schedule']} | Next: {c['next_batch']}")
        return "\n".join(lines)

    if intent == "certificate":
        return f"📜 *Certification:*\n\n{FAQS['certificate']}"

    if intent == "placement":
        return f"💼 *Placement Support:*\n\n{FAQS['placement']}"

    if intent == "demo":
        course_hint = COURSES[course_key]["name"] if course_key else "your preferred course"
        return (
            f"🆓 *Free Demo Class – {course_hint}*\n\n"
            "To book your free demo, I just need a couple of details:\n\n"
            "1️⃣ Your *full name*\n"
            "2️⃣ Your *email address*\n\n"
            "Please share them and we'll confirm your slot within 24 hours! 🎉"
        )

    if intent == "refund":
        return f"💸 *Refund Policy:*\n\n{FAQS['refund']}"

    if intent == "enroll":
        course_hint = COURSES[course_key]["name"] if course_key else "a course"
        return (
            f"🎉 Great choice! Let's get you enrolled in *{course_hint}*.\n\n"
            "Please share:\n"
            "1️⃣ Your *full name*\n"
            "2️⃣ Your *email address*\n\n"
            "Our admissions team will reach out within a few hours with the payment link. 🚀"
        )

    if intent in ("name_capture", "email_capture"):
        return (
            f"✅ Got it, {name}! Thanks for sharing your details.\n\n"
            "Our counsellor will contact you shortly. Meanwhile, feel free to ask about:\n"
            "📚 Courses | 💰 Fees | 🗓️ Schedules | 🎓 Certifications"
        )

    if intent == "contact":
        return (
            "📞 *Contact Us Directly:*\n\n"
            f"📧 Email   : admissions@edupathacademy.com\n"
            f"📱 Phone   : +1-800-EDU-PATH\n"
            f"🌐 Website : www.edupathacademy.com\n\n"
            "Our team is available Mon–Sat, 9 AM – 6 PM. 😊"
        )

    if intent == "thanks":
        return (
            f"😊 You're welcome, {name}! Feel free to ask anything anytime.\n\n"
            "Type *courses* to explore programs or *demo* to book a free class! 🎓"
        )

    # Fallback
    return (
        f"🤔 I didn't quite catch that, {name}. Here's what I can help with:\n\n"
        "📚 *courses* – View all programs\n"
        "💰 *fee* – Pricing & payment options\n"
        "🗓️ *schedule* – Batch timings\n"
        "🆓 *demo* – Book a free class\n"
        "📝 *enroll* – Register for a course\n"
        "📞 *contact* – Reach our team\n\n"
        "Just type any keyword above! 😊"
    )


# ─── Follow-up message templates ──────────────────────────────────────────────

def follow_up_message(lead: dict, follow_up_count: int) -> str:
    name = lead.get("name") or "there"
    interests = json.loads(lead.get("interested_in") or "[]")
    course_name = COURSES[interests[0]]["name"] if interests and interests[0] in COURSES else "our programs"

    templates = [
        (
            f"👋 Hi {name}! This is {INSTITUTION_NAME}.\n\n"
            f"We noticed you enquired about *{course_name}*. "
            f"Seats are filling up fast! 🔥\n\n"
            "Would you like to book a FREE demo class or get more details? Just reply *demo* or *info*. 😊"
        ),
        (
            f"🎓 Hello {name}! Just a friendly reminder from {INSTITUTION_NAME}.\n\n"
            f"The next batch for *{course_name}* starts soon. "
            "We'd love to have you on board! 🚀\n\n"
            "Reply *enroll* to register or *contact* to speak with a counsellor."
        ),
        (
            f"⏰ Last reminder, {name}! Seats for *{course_name}* are almost full.\n\n"
            "Don't miss this opportunity to upskill and advance your career. "
            "Reply *enroll* to secure your spot today! 🌟\n\n"
            "_(This is our final follow-up. We'll respect your decision either way!)_"
        ),
    ]

    idx = min(follow_up_count, len(templates) - 1)
    return templates[idx]
