"""
web_app.py – Beautiful Web Chat Interface for EduPath Enquiry Assistant
Run: python web_app.py
Then open: http://127.0.0.1:5000
"""

from flask import Flask, request, jsonify, render_template_string
from datetime import datetime

from database import (
    init_db, upsert_lead, get_lead, add_interest,
    log_message, bump_follow_up, update_lead_stage,
)
from ai_engine import detect_intent, build_response

app = Flask(__name__)
init_db()

# ── HTML Template ─────────────────────────────────────────────────────────────
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>EduPath Academy – AI Enquiry Assistant</title>
<link href="https://fonts.googleapis.com/css2?family=Sora:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet"/>
<style>
  :root {
    --green:   #25d366;
    --green2:  #128c7e;
    --dark:    #0a1628;
    --darker:  #060e1a;
    --card:    #111c2e;
    --card2:   #162036;
    --border:  #1e2f47;
    --text:    #e8f0fe;
    --muted:   #7a9cc0;
    --bubble-bot:  #1a2d45;
    --bubble-user: #075e54;
    --accent:  #25d366;
  }

  * { margin:0; padding:0; box-sizing:border-box; }

  body {
    font-family: 'Sora', sans-serif;
    background: var(--darker);
    color: var(--text);
    height: 100vh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }

  /* ── Header ── */
  .header {
    background: var(--card);
    border-bottom: 1px solid var(--border);
    padding: 0 24px;
    height: 68px;
    display: flex;
    align-items: center;
    gap: 14px;
    flex-shrink: 0;
    box-shadow: 0 2px 20px rgba(0,0,0,0.4);
  }

  .avatar {
    width: 46px; height: 46px;
    background: linear-gradient(135deg, var(--green), var(--green2));
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 22px;
    flex-shrink: 0;
    box-shadow: 0 0 0 3px rgba(37,211,102,0.2);
  }

  .header-info h1 {
    font-size: 16px; font-weight: 600; color: var(--text);
    letter-spacing: 0.01em;
  }
  .header-info p {
    font-size: 12px; color: var(--green);
    display: flex; align-items: center; gap: 5px;
  }
  .online-dot {
    width: 7px; height: 7px;
    background: var(--green);
    border-radius: 50%;
    animation: pulse 2s infinite;
  }
  @keyframes pulse {
    0%,100% { opacity:1; transform:scale(1); }
    50%      { opacity:0.5; transform:scale(1.3); }
  }

  .header-right {
    margin-left: auto;
    display: flex; align-items: center; gap: 10px;
  }
  .badge {
    background: rgba(37,211,102,0.15);
    border: 1px solid rgba(37,211,102,0.3);
    color: var(--green);
    font-size: 11px; font-weight: 500;
    padding: 4px 10px; border-radius: 20px;
    font-family: 'JetBrains Mono', monospace;
  }

  /* ── Layout ── */
  .main {
    display: flex;
    flex: 1;
    overflow: hidden;
  }

  /* ── Sidebar ── */
  .sidebar {
    width: 280px;
    background: var(--card);
    border-right: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    flex-shrink: 0;
  }

  .sidebar-title {
    padding: 16px 18px 10px;
    font-size: 11px;
    font-weight: 600;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.1em;
    border-bottom: 1px solid var(--border);
  }

  .quick-btns {
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    overflow-y: auto;
  }

  .qbtn {
    background: var(--card2);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 10px 14px;
    border-radius: 10px;
    font-family: 'Sora', sans-serif;
    font-size: 13px;
    cursor: pointer;
    text-align: left;
    transition: all 0.2s;
    display: flex; align-items: center; gap: 8px;
  }
  .qbtn:hover {
    background: var(--border);
    border-color: var(--green);
    color: var(--green);
    transform: translateX(3px);
  }
  .qbtn .icon { font-size: 15px; }

  .lead-panel {
    margin-top: auto;
    border-top: 1px solid var(--border);
    padding: 14px;
  }
  .lead-title {
    font-size: 11px; color: var(--muted);
    text-transform: uppercase; letter-spacing: 0.08em;
    margin-bottom: 10px; font-weight: 600;
  }
  .lead-row {
    display: flex; justify-content: space-between;
    font-size: 12px; padding: 4px 0;
    border-bottom: 1px solid rgba(255,255,255,0.04);
  }
  .lead-row span:first-child { color: var(--muted); }
  .lead-row span:last-child  { color: var(--text); font-weight: 500; }
  .stage-badge {
    display: inline-block;
    padding: 2px 8px; border-radius: 10px;
    font-size: 11px; font-weight: 600;
  }
  .stage-new      { background: rgba(100,100,255,0.15); color: #8888ff; }
  .stage-engaged  { background: rgba(37,211,102,0.15);  color: var(--green); }
  .stage-hot      { background: rgba(255,100,50,0.15);  color: #ff7744; }
  .stage-enrolled { background: rgba(37,211,102,0.25);  color: #00ff88; }

  /* ── Chat area ── */
  .chat-wrap {
    flex: 1;
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: var(--darker);
    background-image:
      radial-gradient(circle at 20% 20%, rgba(37,211,102,0.03) 0%, transparent 50%),
      radial-gradient(circle at 80% 80%, rgba(18,140,126,0.03) 0%, transparent 50%);
  }

  .messages {
    flex: 1;
    overflow-y: auto;
    padding: 24px 20px;
    display: flex;
    flex-direction: column;
    gap: 14px;
    scroll-behavior: smooth;
  }
  .messages::-webkit-scrollbar { width: 4px; }
  .messages::-webkit-scrollbar-track { background: transparent; }
  .messages::-webkit-scrollbar-thumb { background: var(--border); border-radius: 2px; }

  /* ── Bubbles ── */
  .msg-row {
    display: flex;
    gap: 10px;
    animation: fadeUp 0.3s ease;
  }
  @keyframes fadeUp {
    from { opacity:0; transform:translateY(10px); }
    to   { opacity:1; transform:translateY(0); }
  }

  .msg-row.user { flex-direction: row-reverse; }

  .msg-avatar {
    width: 32px; height: 32px;
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    font-size: 14px; flex-shrink: 0; margin-top: 2px;
  }
  .msg-row.bot  .msg-avatar { background: linear-gradient(135deg,var(--green),var(--green2)); }
  .msg-row.user .msg-avatar { background: var(--card2); border: 1px solid var(--border); }

  .bubble {
    max-width: 70%;
    padding: 12px 16px;
    border-radius: 16px;
    font-size: 14px;
    line-height: 1.6;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .msg-row.bot  .bubble {
    background: var(--bubble-bot);
    border: 1px solid var(--border);
    border-top-left-radius: 4px;
  }
  .msg-row.user .bubble {
    background: var(--bubble-user);
    border: 1px solid rgba(37,211,102,0.2);
    border-top-right-radius: 4px;
  }

  .msg-time {
    font-size: 10px; color: var(--muted);
    margin-top: 4px;
    font-family: 'JetBrains Mono', monospace;
  }
  .msg-row.user .msg-time { text-align: right; }

  /* Typing indicator */
  .typing-row { display: flex; gap: 10px; align-items: center; }
  .typing-bubble {
    background: var(--bubble-bot);
    border: 1px solid var(--border);
    border-radius: 16px; border-top-left-radius: 4px;
    padding: 14px 18px;
    display: flex; gap: 5px; align-items: center;
  }
  .dot {
    width: 7px; height: 7px;
    background: var(--muted);
    border-radius: 50%;
    animation: bounce 1.2s infinite;
  }
  .dot:nth-child(2) { animation-delay: 0.2s; }
  .dot:nth-child(3) { animation-delay: 0.4s; }
  @keyframes bounce {
    0%,60%,100% { transform: translateY(0); }
    30%          { transform: translateY(-6px); background: var(--green); }
  }

  /* ── Input bar ── */
  .input-bar {
    padding: 16px 20px;
    background: var(--card);
    border-top: 1px solid var(--border);
    display: flex;
    gap: 10px;
    align-items: center;
    flex-shrink: 0;
  }

  #msg-input {
    flex: 1;
    background: var(--card2);
    border: 1px solid var(--border);
    border-radius: 24px;
    padding: 12px 20px;
    font-family: 'Sora', sans-serif;
    font-size: 14px;
    color: var(--text);
    outline: none;
    transition: border-color 0.2s;
  }
  #msg-input:focus { border-color: var(--green); }
  #msg-input::placeholder { color: var(--muted); }

  #send-btn {
    width: 46px; height: 46px;
    background: linear-gradient(135deg, var(--green), var(--green2));
    border: none; border-radius: 50%;
    cursor: pointer;
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
    transition: transform 0.15s, box-shadow 0.15s;
    flex-shrink: 0;
    box-shadow: 0 4px 15px rgba(37,211,102,0.3);
  }
  #send-btn:hover  { transform: scale(1.08); box-shadow: 0 6px 20px rgba(37,211,102,0.5); }
  #send-btn:active { transform: scale(0.95); }

  /* ── Welcome card ── */
  .welcome-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 20px;
    margin-bottom: 8px;
    border-left: 3px solid var(--green);
  }
  .welcome-card h3 {
    color: var(--green); font-size: 15px; margin-bottom: 6px;
  }
  .welcome-card p { font-size: 13px; color: var(--muted); line-height: 1.6; }
</style>
</head>
<body>

<!-- Header -->
<div class="header">
  <div class="avatar">🎓</div>
  <div class="header-info">
    <h1>EduPath Academy</h1>
    <p><span class="online-dot"></span> AI Enquiry Assistant • Online</p>
  </div>
  <div class="header-right">
    <span class="badge">🤖 AI Powered</span>
  </div>
</div>

<div class="main">

  <!-- Sidebar -->
  <div class="sidebar">
    <div class="sidebar-title">⚡ Quick Queries</div>
    <div class="quick-btns">
      <button class="qbtn" onclick="sendQuick('Hi')"><span class="icon">👋</span> Say Hello</button>
      <button class="qbtn" onclick="sendQuick('What courses do you offer?')"><span class="icon">📚</span> All Courses</button>
      <button class="qbtn" onclick="sendQuick('Tell me about Python course')"><span class="icon">🐍</span> Python</button>
      <button class="qbtn" onclick="sendQuick('Data Science course details')"><span class="icon">📊</span> Data Science</button>
      <button class="qbtn" onclick="sendQuick('Full Stack Web Development')"><span class="icon">💻</span> Web Dev</button>
      <button class="qbtn" onclick="sendQuick('AI and Automation course')"><span class="icon">🤖</span> AI Automation</button>
      <button class="qbtn" onclick="sendQuick('Digital Marketing course')"><span class="icon">📣</span> Digital Marketing</button>
      <button class="qbtn" onclick="sendQuick('What is the fee?')"><span class="icon">💰</span> Fees & Payment</button>
      <button class="qbtn" onclick="sendQuick('What are the batch timings?')"><span class="icon">🗓️</span> Schedule</button>
      <button class="qbtn" onclick="sendQuick('Do you provide certificate?')"><span class="icon">🎓</span> Certificate</button>
      <button class="qbtn" onclick="sendQuick('Tell me about placement support')"><span class="icon">💼</span> Placement</button>
      <button class="qbtn" onclick="sendQuick('I want a free demo class')"><span class="icon">🆓</span> Free Demo</button>
      <button class="qbtn" onclick="sendQuick('I want to enroll')"><span class="icon">📝</span> Enroll Now</button>
      <button class="qbtn" onclick="sendQuick('How to contact you?')"><span class="icon">📞</span> Contact Us</button>
    </div>

    <!-- Lead info panel -->
    <div class="lead-panel">
      <div class="lead-title">📋 Your Lead Info</div>
      <div id="lead-info">
        <div class="lead-row"><span>Name</span><span id="li-name">—</span></div>
        <div class="lead-row"><span>Email</span><span id="li-email">—</span></div>
        <div class="lead-row"><span>Phone</span><span id="li-phone">—</span></div>
        <div class="lead-row"><span>Stage</span><span id="li-stage">—</span></div>
        <div class="lead-row"><span>Interested</span><span id="li-interest">—</span></div>
      </div>
    </div>
  </div>

  <!-- Chat -->
  <div class="chat-wrap">
    <div class="messages" id="messages">
      <div class="welcome-card">
        <h3>👋 Welcome to EduPath Academy!</h3>
        <p>Ask me anything about our courses, fees, schedules, certifications, or placement support. Use the quick buttons on the left or type your question below!</p>
      </div>
    </div>

    <div class="input-bar">
      <input id="msg-input" type="text" placeholder="Type your message…" autocomplete="off"/>
      <button id="send-btn" onclick="sendMessage()">➤</button>
    </div>
  </div>

</div>

<script>
  const SESSION_PHONE = 'web:user_' + Math.random().toString(36).slice(2, 9);
  const messagesEl   = document.getElementById('messages');
  const inputEl      = document.getElementById('msg-input');

  // Send on Enter
  inputEl.addEventListener('keydown', e => { if (e.key === 'Enter') sendMessage(); });

  function sendQuick(text) {
    inputEl.value = text;
    sendMessage();
  }

  function now() {
    return new Date().toLocaleTimeString([], {hour:'2-digit', minute:'2-digit'});
  }

  function appendMsg(text, role) {
    const row = document.createElement('div');
    row.className = `msg-row ${role}`;

    const av = document.createElement('div');
    av.className = 'msg-avatar';
    av.textContent = role === 'bot' ? '🎓' : '👤';

    const wrap = document.createElement('div');

    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.textContent = text;

    const time = document.createElement('div');
    time.className = 'msg-time';
    time.textContent = now();

    wrap.appendChild(bubble);
    wrap.appendChild(time);
    row.appendChild(av);
    row.appendChild(wrap);
    messagesEl.appendChild(row);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function showTyping() {
    const row = document.createElement('div');
    row.className = 'typing-row';
    row.id = 'typing';

    const av = document.createElement('div');
    av.className = 'msg-avatar';
    av.style.cssText = 'width:32px;height:32px;border-radius:50%;background:linear-gradient(135deg,#25d366,#128c7e);display:flex;align-items:center;justify-content:center;font-size:14px;';
    av.textContent = '🎓';

    const bubble = document.createElement('div');
    bubble.className = 'typing-bubble';
    bubble.innerHTML = '<div class="dot"></div><div class="dot"></div><div class="dot"></div>';

    row.appendChild(av);
    row.appendChild(bubble);
    messagesEl.appendChild(row);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function hideTyping() {
    const t = document.getElementById('typing');
    if (t) t.remove();
  }

  function updateLeadPanel(lead) {
    if (!lead) return;
    document.getElementById('li-name').textContent    = lead.name  || '—';
    document.getElementById('li-email').textContent   = lead.email || '—';
    document.getElementById('li-phone').textContent   = lead.notes || '—';

    const stageEl = document.getElementById('li-stage');
    const stage   = lead.stage || 'new';
    const icons   = {new:'🆕',engaged:'💬',hot:'🔥',enrolled:'✅',cold:'🧊'};
    stageEl.innerHTML = `<span class="stage-badge stage-${stage}">${icons[stage]||''} ${stage}</span>`;

    let interests = [];
    try { interests = JSON.parse(lead.interested_in || '[]'); } catch(e){}
    const names = {
      python:'Python', data_science:'Data Science', web_dev:'Web Dev',
      ai_automation:'AI Auto', digital_marketing:'Digital Mktg'
    };
    document.getElementById('li-interest').textContent =
      interests.map(i => names[i]||i).join(', ') || '—';
  }

  async function sendMessage() {
    const text = inputEl.value.trim();
    if (!text) return;

    inputEl.value = '';
    appendMsg(text, 'user');
    showTyping();

    try {
      const res  = await fetch('/chat', {
        method: 'POST',
        headers: {'Content-Type':'application/json'},
        body: JSON.stringify({ message: text, phone: SESSION_PHONE })
      });
      const data = await res.json();
      hideTyping();
      appendMsg(data.reply, 'bot');
      updateLeadPanel(data.lead);
    } catch(err) {
      hideTyping();
      appendMsg('⚠️ Something went wrong. Please try again.', 'bot');
    }
  }

  // Auto-greet
  window.onload = () => {
    setTimeout(() => {
      fetch('/chat', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify({message:'Hi', phone: SESSION_PHONE})
      })
      .then(r => r.json())
      .then(d => { appendMsg(d.reply, 'bot'); updateLeadPanel(d.lead); });
    }, 600);
  };
</script>
</body>
</html>
"""

# ── Conversation state tracker ────────────────────────────────────────────────
# States: None | "waiting_name" | "waiting_email" | "waiting_phone" | "demo_waiting_name" | "demo_waiting_email" | "demo_waiting_phone"
conversation_state = {}

import re as _re

def extract_phone_number(text):
    """Extract a phone/mobile number from text."""
    match = _re.search(r"[\+]?[\d][\d\s\-().]{8,14}[\d]", text)
    if match:
        digits = _re.sub(r"[^\d+]", "", match.group())
        if len(digits) >= 10:
            return digits
    return None

def all_steps_done(lead):
    """Check if name, email and phone are all collected."""
    return lead.get("name") and lead.get("email") and lead.get("notes")

def enrollment_complete_msg(lead):
    name  = lead.get("name", "there")
    email = lead.get("email", "")
    ph    = lead.get("notes", "")
    return (
        f"🎉 *Enrollment Request Received!*\n\n"
        f"✅ Name  : *{name}*\n"
        f"✅ Email : *{email}*\n"
        f"✅ Phone : *{ph}*\n\n"
        f"Our admissions counsellor will call you within a few hours with the payment link and batch details. 🚀\n\n"
        f"Thank you for choosing *EduPath Academy*! 🎓"
    )

def demo_complete_msg(lead):
    name  = lead.get("name", "there")
    email = lead.get("email", "")
    ph    = lead.get("notes", "")
    return (
        f"🆓 *Free Demo Class Booked!*\n\n"
        f"✅ Name  : *{name}*\n"
        f"✅ Email : *{email}*\n"
        f"✅ Phone : *{ph}*\n\n"
        f"We will send the demo class link to *{email}* and also call you on *{ph}* to confirm your slot. 📅\n\n"
        f"See you in class! 🎓"
    )


def smart_reply(phone, message, lead, analysis):
    """
    Full 3-step state machine:
    enroll / demo → ask name → ask email → ask phone → confirm ✅
    """
    intent   = analysis["intent"]
    course   = analysis["course"]
    entities = analysis["entities"]
    state    = conversation_state.get(phone)  # current waiting state

    updates = {"last_contact": datetime.now().isoformat()}

    # ── Determine flow type (enroll or demo) ─────────────────────────────────
    flow = "enroll" if "enroll" in (state or "") or state == "waiting_name" or state == "waiting_email" or state == "waiting_phone" else \
           "demo"   if "demo"   in (state or "") else None

    # ─────────────────────────────────────────────────────────────────────────
    # STEP HANDLER: if we are mid-flow, handle the current waiting step
    # ─────────────────────────────────────────────────────────────────────────
    if state in ("waiting_name", "demo_waiting_name"):
        # Accept anything 1-4 alpha words as a name
        words = message.strip().split()
        name_from_entity = entities.get("name")
        if name_from_entity:
            captured = name_from_entity
        elif 1 <= len(words) <= 4 and all(w.replace("'","").replace("-","").isalpha() for w in words):
            captured = message.strip().title()
        else:
            return "😊 Please enter your *full name* (e.g. Arjun Kumar):"

        updates["name"] = captured
        upsert_lead(phone, **updates)

        # Next step → ask email
        next_state = "waiting_email" if state == "waiting_name" else "demo_waiting_email"
        conversation_state[phone] = next_state
        return f"👋 Nice to meet you, *{captured}*!\n\nNow please share your *email address* 📧\nExample: yourname@gmail.com"

    if state in ("waiting_email", "demo_waiting_email"):
        # Try to find email
        email_from_entity = entities.get("email")
        em_match = _re.search(r"[\w.\-+]+@[\w.\-]+\.\w+", message)
        captured_email = email_from_entity or (em_match.group() if em_match else None)

        if not captured_email:
            return "⚠️ That doesn't look like a valid email.\nPlease enter your *email address*:\nExample: yourname@gmail.com"

        updates["email"] = captured_email
        upsert_lead(phone, **updates)

        # Next step → ask phone
        next_state = "waiting_phone" if state == "waiting_email" else "demo_waiting_phone"
        conversation_state[phone] = next_state
        lead_name = get_lead(phone).get("name") or "there"
        return f"✅ Email saved!\n\nAlmost done, *{lead_name}*!\nPlease share your *WhatsApp / mobile number* 📱\nExample: +91 98765 43210"

    if state in ("waiting_phone", "demo_waiting_phone"):
        # Try to find phone number
        captured_phone = extract_phone_number(message)
        if not captured_phone:
            return "⚠️ Please enter a valid *10-digit mobile number*.\nExample: +91 98765 43210"

        # Save phone in notes field (can add a real column later)
        updates["notes"] = captured_phone
        updates["stage"] = "hot"
        upsert_lead(phone, **updates)
        conversation_state[phone] = None

        fresh_lead = get_lead(phone)
        if state == "waiting_phone":
            return enrollment_complete_msg(fresh_lead)
        else:
            return demo_complete_msg(fresh_lead)

    # ─────────────────────────────────────────────────────────────────────────
    # FRESH INTENT: not mid-flow
    # ─────────────────────────────────────────────────────────────────────────
    if course:
        add_interest(phone, course)

    if intent == "enroll":
        updates["stage"] = "hot"
        upsert_lead(phone, **updates)
        # Check what we already have
        fresh = get_lead(phone)
        if not fresh.get("name"):
            conversation_state[phone] = "waiting_name"
            return "🎉 *Great choice! Let's get you enrolled.*\n\nFirst, what is your *full name*? 👤"
        elif not fresh.get("email"):
            conversation_state[phone] = "waiting_email"
            return f"📧 Hi *{fresh['name']}*! Please share your *email address*:"
        elif not fresh.get("notes"):
            conversation_state[phone] = "waiting_phone"
            return f"📱 Almost done! Please share your *mobile number*:"
        else:
            conversation_state[phone] = None
            return enrollment_complete_msg(fresh)

    elif intent == "demo":
        upsert_lead(phone, **updates)
        fresh = get_lead(phone)
        if not fresh.get("name"):
            conversation_state[phone] = "demo_waiting_name"
            return "🆓 *Free Demo Class – Let's book your slot!*\n\nWhat is your *full name*? 👤"
        elif not fresh.get("email"):
            conversation_state[phone] = "demo_waiting_email"
            return f"📧 Hi *{fresh['name']}*! Share your *email address* for the demo invite:"
        elif not fresh.get("notes"):
            conversation_state[phone] = "demo_waiting_phone"
            return f"📱 And your *mobile number* so we can confirm your slot:"
        else:
            conversation_state[phone] = None
            return demo_complete_msg(fresh)

    else:
        # Normal flow — all other intents
        if intent in ("greeting", "course_list", "help"):
            updates["stage"] = "engaged"
        upsert_lead(phone, **updates)
        return build_response(intent, course, lead, message)


# ── Routes ────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/chat", methods=["POST"])
def chat():
    data    = request.get_json()
    message = data.get("message", "").strip()
    phone   = data.get("phone", "web:anonymous")

    # Ensure lead exists
    upsert_lead(phone)
    log_message(phone, "inbound", message)

    # Detect intent & entities
    analysis = detect_intent(message)

    # Get current lead
    lead = get_lead(phone)

    # Smart state-aware reply
    reply = smart_reply(phone, message, lead, analysis)

    # Reload lead after all updates
    lead = get_lead(phone)
    log_message(phone, "outbound", reply)

    return jsonify({"reply": reply, "lead": lead})


@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "EduPath Web Chat"})


if __name__ == "__main__":
    print("\n🚀  EduPath Web Chat starting…")
    print("🌐  Open your browser → http://127.0.0.1:5000\n")
    app.run(debug=True, port=5000)