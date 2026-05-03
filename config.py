"""
Configuration file for Educational Institution Enquiry Assistant
QuAnHack AI Workflow Challenge
"""

import os

# ─── API / WhatsApp Settings ──────────────────────────────────────────────────
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "YOUR_TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN  = os.getenv("TWILIO_AUTH_TOKEN",  "YOUR_TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")

# ─── Institution Details ──────────────────────────────────────────────────────
INSTITUTION_NAME = "EduPath Academy"
INSTITUTION_EMAIL = "admissions@edupathacademy.com"
INSTITUTION_PHONE = "+1-800-EDU-PATH"
INSTITUTION_WEBSITE = "www.edupathacademy.com"

# ─── Follow-up Settings ──────────────────────────────────────────────────────
FOLLOW_UP_DELAY_HOURS = 24        # hours after first contact
FOLLOW_UP_REMINDER_DAYS = 3       # days after if no response
MAX_FOLLOW_UPS = 3                # max follow-up messages per lead

# ─── Gemini / OpenAI (optional AI backend) ────────────────────────────────────
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")   # optional

# ─── Database ────────────────────────────────────────────────────────────────
DB_PATH = "data/leads.db"

# ─── Courses Catalogue ───────────────────────────────────────────────────────
COURSES = {
    "python": {
        "id": "PY101",
        "name": "Python Programming (Beginner to Advanced)",
        "duration": "3 months",
        "fee": "$299",
        "schedule": "Mon / Wed / Fri – 6 PM to 8 PM",
        "mode": "Online + Recorded",
        "certification": "Yes – Industry Recognized",
        "highlights": [
            "Hands-on projects",
            "Live mentorship sessions",
            "Job placement assistance",
            "Lifetime access to recordings",
        ],
        "next_batch": "June 10, 2026",
        "seats_left": 12,
    },
    "data_science": {
        "id": "DS201",
        "name": "Data Science & Machine Learning",
        "duration": "6 months",
        "fee": "$699",
        "schedule": "Tue / Thu / Sat – 7 PM to 9 PM",
        "mode": "Online Live",
        "certification": "Yes – Dual Certification",
        "highlights": [
            "Real-world datasets",
            "Capstone project",
            "Resume & interview prep",
            "Cloud lab access",
        ],
        "next_batch": "June 15, 2026",
        "seats_left": 8,
    },
    "web_dev": {
        "id": "WD301",
        "name": "Full-Stack Web Development",
        "duration": "4 months",
        "fee": "$449",
        "schedule": "Mon – Fri – 8 PM to 9:30 PM",
        "mode": "Online Live",
        "certification": "Yes",
        "highlights": [
            "HTML/CSS/JS + React + Node.js",
            "Build 5 portfolio projects",
            "Freelance kickstart module",
            "1-on-1 code reviews",
        ],
        "next_batch": "June 5, 2026",
        "seats_left": 15,
    },
    "ai_automation": {
        "id": "AI401",
        "name": "AI & Workflow Automation",
        "duration": "2 months",
        "fee": "$249",
        "schedule": "Sat / Sun – 10 AM to 1 PM",
        "mode": "Online Live",
        "certification": "Yes",
        "highlights": [
            "n8n, Zapier, Make.com",
            "AI API integrations",
            "Build real business automations",
            "No-code & low-code tools",
        ],
        "next_batch": "June 20, 2026",
        "seats_left": 20,
    },
    "digital_marketing": {
        "id": "DM501",
        "name": "Digital Marketing & SEO",
        "duration": "2 months",
        "fee": "$199",
        "schedule": "Tue / Thu – 7 PM to 9 PM",
        "mode": "Online + Offline",
        "certification": "Yes – Google & Meta Certified",
        "highlights": [
            "SEO, SEM, Social Media",
            "Live ad campaign practice",
            "Google Analytics & Ads",
            "Portfolio-ready case studies",
        ],
        "next_batch": "June 12, 2026",
        "seats_left": 18,
    },
}

# ─── FAQ ─────────────────────────────────────────────────────────────────────
FAQS = {
    "payment": (
        "We accept credit/debit cards, UPI, bank transfer, and EMI (0% for 3 months). "
        "A 10% early-bird discount is available if you register before the batch start date."
    ),
    "refund": (
        "Full refund within 7 days of purchase if you are not satisfied. "
        "After 7 days, a 50% refund is available up to 30 days."
    ),
    "certificate": (
        "Yes! All courses come with an industry-recognized certificate upon successful completion. "
        "Certificates are issued digitally and can be verified online."
    ),
    "placement": (
        "We have a dedicated placement cell. Our last batch had 85% placement within 3 months. "
        "We partner with 50+ companies for internships and jobs."
    ),
    "demo": (
        "Absolutely! You can attend a FREE demo class before enrolling. "
        "Reply with 'demo' and the course name to schedule yours."
    ),
}
