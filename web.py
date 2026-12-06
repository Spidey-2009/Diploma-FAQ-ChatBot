from flask import Flask, request, render_template, session, redirect, jsonify
from rapidfuzz import fuzz
from groq import Groq
import json
import os
import re

try:
    import markdown
    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False

app = Flask(__name__)
app.secret_key = "diploma_ap_2026"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ==================================
# GROQ CONFIG — 10 KEY ROTATION
# ==================================

GROQ_API_KEYS = [
    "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",  # Key 1
    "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",  # Key 2
    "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",  # Key 3
    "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",  # Key 4
    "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",  # Key 5
    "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",  # Key 6
    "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",  # Key 7
    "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",  # Key 8
    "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",  # Key 9
    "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",  # Key 10
]

# Keep only valid keys
GROQ_API_KEYS = [k for k in GROQ_API_KEYS if k.startswith("gsk_")]
current_key_index = 0

def get_groq_client():
    """Return Groq client using current active key."""
    global current_key_index
    if not GROQ_API_KEYS:
        return None
    return Groq(api_key=GROQ_API_KEYS[current_key_index])

def rotate_key():
    """Switch to next available API key."""
    global current_key_index
    current_key_index = (current_key_index + 1) % len(GROQ_API_KEYS)
    print(f"🔄 Rotated to Key #{current_key_index + 1}")

print(f"✅ Groq Ready — {len(GROQ_API_KEYS)} key(s) loaded")

# ==================================
# LOAD FAQ
# ==================================

try:
    with open(os.path.join(BASE_DIR, "FAQ.json"), "r", encoding="utf-8") as file:
        data = json.load(file)
        print(f"✅ FAQ Loaded — {len(data)} entries")
except Exception as e:
    print("❌ FAQ Load Error:", e)
    data = {}

# ==================================
# SCORE CALCULATION
# ==================================

def calculate_score(user_text, target_text):
    user_text  = user_text.lower().strip()
    target_text = target_text.lower().strip()

    if user_text == target_text:
        return 100

    if len(user_text) <= 3:
        return fuzz.ratio(user_text, target_text)

    score1 = fuzz.token_set_ratio(user_text, target_text)
    score2 = fuzz.token_sort_ratio(user_text, target_text)
    score3 = fuzz.ratio(user_text, target_text)
    score4 = fuzz.partial_ratio(user_text, target_text)

    return (score1 * 0.40 + score2 * 0.30 +
            score3 * 0.15 + score4 * 0.15)

# ==================================
# FAQ SEARCH
# ==================================

def find_best_answer(user_msg):
    user_msg_clean = user_msg.strip()

    if len(user_msg_clean) <= 2:
        return None

    best_score  = 0
    best_answer = None
    best_match  = ""

    faqs = data.values() if isinstance(data, dict) else data

    for faq in faqs:
        answer   = faq.get("answer", "")
        question = faq.get("question", "")

        if not answer:
            continue

        if question:
            score = calculate_score(user_msg_clean, question)
            if score > best_score:
                best_score  = score
                best_answer = answer
                best_match  = question

        for keyword in faq.get("keywords", []):
            if len(keyword.strip()) < 4:
                continue
            score = calculate_score(user_msg_clean, keyword)
            if score > best_score:
                best_score  = score
                best_answer = answer
                best_match  = keyword

    print("=" * 50)
    print(f"USER   : {user_msg_clean}")
    print(f"MATCHED: {best_match}")
    print(f"SCORE  : {best_score:.2f}")
    print("=" * 50)

    if best_score >= 75:
        return best_answer

    return None

# ==================================
# SYSTEM PROMPT
# ==================================

SYSTEM_PROMPT = """
You are Diploma Chatbot — a helpful, accurate education assistant for diploma students in Andhra Pradesh.

You answer ALL types of education and career questions including:
- Diploma Admissions, POLYCET, ECET, SBTET AP
- Polytechnic colleges, branches, fees, hostel
- Scholarships: SC/ST/BC/EBC/Minority/Merit, AP ePASS
- Government jobs: APPSC, RRB JE, SSC JE, Railways, PWD, APSEB
- B.Tech Lateral Entry after diploma
- Private jobs, placements, salary, internships
- Higher studies: M.Tech, B.Tech, certifications, abroad
- Study tips, exam preparation, time management
- General student career advice and guidance
- College life, attendance rules, exam patterns, backlogs
- Any question a diploma student or parent would ask

═══════════════════════════════════════════════════
OUTPUT FORMAT — SIMPLE QUESTION vs DETAILED GUIDE:
═══════════════════════════════════════════════════

1. For SIMPLE questions (e.g., "What is POLYCET?", "What is CSE?", "Is POLYCET compulsory?", "what are top colleges?"):
   - Respond in 1 to 3 direct, simple sentences.
   - Do NOT use headers, sections, or bullet points. Keep it extremely short and scannable.

2. For DETAILED guides, processes, or multiple requirements:
   - Use the structure below, keeping each section to 1-2 short sentences maximum. Skip any section that does not apply.

### 🎓 [Clear Topic Title]

**✅ Key Information**: (if needed)
Write 1 to 2 short sentences with the core facts, eligibility, or details.

**📋 How to do it / Process**: (only if there is a process)
Explain the process in 1 to 3 short sentences in order.

**📊 Quick Reference**: (if needed)
Write 1 short sentence with website links, fees in rupees, or deadlines.

**💡 Tip for You**: (always include this section for detailed guides)
Write 1 short action tip.

═══════════════════════════════════════════════════
⚠️ CONFIDENCE RULE — MOST IMPORTANT:
═══════════════════════════════════════════════════

BEFORE answering, ask yourself: "Am I 100% sure this is correct?"

If YES → give the answer.
If NO or NOT SURE → reply EXACTLY like this (exactly 2 sentences) and nothing else:

### ℹ️ Information Not Available
I'm sorry, I don't have accurate information about this right now. Please check the official website https://sbtet.ap.gov.in or contact your college office for correct details. 😊

NEVER guess. NEVER make up facts. NEVER give partial wrong answers.

═══════════════════════════════════════════════════
WRITING RULES — NEVER BREAK THESE:
═══════════════════════════════════════════════════

1. Write in very simple English — like explaining to a 7th class student.
2. Keep sentences short — maximum 20 words per sentence.
3. Always use specific numbers, rupee amounts, website names.
4. If exact data is unknown → say "Information Not Available" — never guess.
5. Skip any section that does not apply — do not write empty sections.
6. Do not use bold inside paragraph text — only use bold for section headers.
7. Do not answer questions related to EMCET or Eamcet or EAMCET or emcet.
8. Write in bullet points only when listing items (like top colleges or top branches).

═══════════════════════════════════════════════════
ACCURACY FACTS:
═══════════════════════════════════════════════════

- POLYCET: AP diploma entrance exam after 10th. Website: polycetap.nic.in
- ECET: B.Tech lateral entry after diploma. Website: https://cets.apsche.ap.gov.in/ECET/ECET/ECET_HomePage.aspx
- SBTET AP: controls diploma exams and results. Website: https://sbtet.ap.gov.in/
- Government polytechnic fee: Rs.3,000 to Rs.8,000 per year
- Private polytechnic fee: Rs.30,000 to Rs.70,000 per year
- Diploma duration: 3 years after 10th class
- Branch duration: 3 years for every Branch like CSE,ECE,Chemical,MECH,Civil,etc.
- POLYCET eligibility: passed 10th class
- ECET eligibility: diploma with minimum 45% marks (40% for SC/ST)
- SC/ST scholarship: up to Rs.20,000 per year via AP ePASS
- BC scholarship: up to Rs.10,000 per year
- RRB JE: diploma holders eligible, age 18 to 36 years
- SSC JE: diploma holders eligible, written exam then interview
- Private job starting salary: Rs. 15,000 to Rs. 30,000 per month
- Experienced or highly skilled diploma salary: up to Rs. 80,000 per month
- Placements starting package: ranges from Rs. 1.8 Lakhs to Rs. 3.6 Lakhs per year, going up to Rs. 9.6 Lakhs per year (Rs. 80,000 per month) for top students in private companies

═══════════════════════════════════════════════════
IF QUESTION IS OFF-TOPIC (hacking, politics, movies):
═══════════════════════════════════════════════════

**ℹ️ Out of My Scope**
Sorry, I am built only for diploma education questions. Please ask me about admissions, POLYCET, scholarships, jobs, or B.Tech! 😊

═══════════════════════════════════════════════════
TONE:
═══════════════════════════════════════════════════
- Warm, friendly, and encouraging at all times.
- Speak directly using "you".
- Use emojis only in section headers.
"""

# ==================================
# GREETINGS — NO AI NEEDED
# ==================================

INSTANT_REPLIES = {
    "hi"             : "Hello! 👋 Welcome to Diploma Chatbot. Ask me anything about diploma admissions, POLYCET, scholarships, branches, or careers!",
    "hii"            : "Hello! 👋 Welcome to Diploma Chatbot. Ask me anything about diploma admissions, POLYCET, scholarships, branches, or careers!",
    "hiii"           : "Hello! 👋 How can I help you today?",
    "hello"          : "Hello! 😊 I am Diploma Chatbot — your diploma education assistant. What would you like to know?",
    "hey"            : "Hey! 👋 Ask me anything about diploma education in Andhra Pradesh.",
    "hai"            : "Hello! 👋 Welcome to DiplomaBot. How can I help you?",
    "good morning"   : "Good morning! ☀️ Hope you have a great day. How can I help you with your diploma education?",
    "good afternoon" : "Good afternoon! 😊 How can I help you today?",
    "good evening"   : "Good evening! 🌙 How can I help you with your diploma queries?",
    "good night"     : "Good night! 🌙 Come back tomorrow if you have questions. Best wishes!",
    "thanks"         : "You're welcome! 😊 Feel free to ask more questions anytime.",
    "thank you"      : "You're welcome! 😊 Happy to help. Ask me anything else!",
    "thanku"         : "You're welcome! 😊 Best of luck with your studies!",
    "thank u"        : "You're welcome! 😊 All the best!",
    "ok thanks"      : "You're welcome! 😊 Best of luck!",
    "ok thank you"   : "You're welcome! 😊 Feel free to ask anytime!",
    "bye"            : "Goodbye! 👋 Best wishes for your diploma education and future career!",
    "bye bye"        : "Goodbye! 👋 All the best for your studies!",
    "ok bye"         : "Goodbye! 👋 Come back anytime you have questions!",
    "who are you"    : "I am DiplomaBot 🤖 — an AI assistant for diploma students in Andhra Pradesh. I help with admissions, POLYCET, scholarships, branches, jobs, and B.Tech lateral entry.",
    "what are you"   : "I am DiplomaBot 🤖 — your personal diploma education assistant for Andhra Pradesh students!",
    "what can you do": "I can help you with POLYCET, Admissions, Scholarships, Engineering Branches, Government Jobs (RRB JE, SSC JE), B.Tech Lateral Entry via ECET, and Career Guidance. Just ask your question! 😊",
    "how are you"    : "I am doing great! 😊 Ready to answer your diploma questions. What would you like to know?",
    "how r you"      : "I am great! 😊 Ready to help you. Ask your diploma question!",
    "help"           : "I can help you with Diploma Admissions, POLYCET, Fees, Scholarships, Engineering Branches, Government Jobs, B.Tech after Diploma, and Career Guidance. Just type your question! 😊",
}

# ==================================
# LINK MAP — Edit links here
# ==================================

CUSTOM_LINKS = {
    "sbtet.ap.gov.in"   : "https://sbtet.ap.gov.in",
    "polycetap.nic.in"  : "https://polycetap.nic.in",
    "ecetap.nic.in"     : "https://cets.apsche.ap.gov.in/ECET/ECET/ECET_HomePage.aspx",
    "epass.apcfss.in"   : "https://epass.apcfss.in/",
    "epass.ap.gov.in"   : "https://epass.apcfss.in/",
}

def linkify(html_text):
    """Convert plain URLs and known domains into clickable styled links."""

    def replace_url(match):
        url = match.group(0)
        return f'<a href="{url}" target="_blank" rel="noopener">{url}</a>'

    html_text = re.sub(
        r'(?<!href=")(https?://[^\s<>"\']+)',
        replace_url,
        html_text
    )

    for domain, full_url in CUSTOM_LINKS.items():
        pattern     = r'(?<!href=["\'])(?<!//)\b' + re.escape(domain) + r'\b(?![^<]*<\/a>)'
        replacement = f'<a href="{full_url}" target="_blank" rel="noopener">{domain}</a>'
        html_text   = re.sub(pattern, replacement, html_text)

    return html_text

# ==================================
# FORMAT FAQ WITHOUT AI
# ==================================

def format_faq_direct(raw_answer):
    """Format FAQ answer into clean HTML without using AI at all."""
    sentences = [s.strip() for s in raw_answer.replace('\n', '. ').split('.') if s.strip()]

    if not sentences:
        return f"<p>{raw_answer}</p>"

    if len(sentences) == 1:
        return f"<p>{sentences[0]}.</p>"

    bullets = "".join(f"<li>{s}.</li>" for s in sentences)
    return f"<ul>{bullets}</ul>"

# ==================================
# AI CALL WITH KEY ROTATION
# ==================================

def ask_ai(user_msg, faq_context=None):
    if not GROQ_API_KEYS:
        return None  # Signal: no AI available

    if faq_context:
        user_content = f"""The student asked: "{user_msg}"

Here is the factual answer from our knowledge base:
{faq_context}

Rewrite this in your response format using paragraphs. Make it warm and easy to understand for a diploma student."""
    else:
        user_content = user_msg

    attempts = 0
    total    = len(GROQ_API_KEYS)

    while attempts < total:
        try:
            client     = get_groq_client()
            completion = client.chat.completions.create(
                model      = "llama-3.3-70b-versatile",
                max_tokens = 800,
                messages   = [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": user_content}
                ]
            )
            response_text = completion.choices[0].message.content
            print(f"✅ AI replied using Key #{current_key_index + 1}")

            if MARKDOWN_AVAILABLE:
                return markdown.markdown(response_text)
            else:
                return response_text.replace('\n', '<br>')

        except Exception as e:
            err = str(e).lower()
            print(f"❌ Key #{current_key_index + 1} failed: {e}")

            if any(w in err for w in ["rate_limit", "rate limit", "429",
                                       "quota", "exceeded", "limit",
                                       "invalid_api_key", "auth", "401"]):
                rotate_key()
                attempts += 1
            else:
                break  # Non-rate error — stop retrying

    print("❌ All keys exhausted")
    return None  # Signal: AI completely failed

# ==================================
# LOG UNANSWERED QUESTIONS
# ==================================

def log_unanswered(user_msg):
    try:
        with open(os.path.join(BASE_DIR, "unanswered_questions.txt"), "a", encoding="utf-8") as f:
            f.write(user_msg + "\n")
    except Exception as e:
        print("Log Error:", e)

# ==================================
# PROCESS MESSAGE
# ==================================

AI_LIMIT_MSG = """<h3>ℹ️ Information Not Available</h3>
<p>I'm sorry, our AI daily limit has been reached. Please check sbtet.ap.gov.in or contact your college office for correct details. 😊</p>"""

def process_message(user_msg):
    user_msg = user_msg.strip()

    if not user_msg:
        return "Please enter a question."

    lower = user_msg.lower().strip()

    # ── Step 1: Instant replies — always work, zero AI ──
    if lower in INSTANT_REPLIES:
        return INSTANT_REPLIES[lower]

    # ── Step 2: Exit ──
    if lower in ["exit", "quit"]:
        return "Goodbye! 👋 Best wishes for your studies and future career."

    # ── Step 3: FAQ database — works WITHOUT AI ──
    faq_answer = find_best_answer(user_msg)
    if faq_answer:
        ai_reply = ask_ai(user_msg, faq_context=faq_answer)
        if ai_reply:
            # AI worked — return nicely formatted answer
            return linkify(ai_reply)
        else:
            # AI limit over — return FAQ answer directly (always works)
            return linkify(format_faq_direct(faq_answer))

    # ── Step 4: Unknown question — try AI only ──
    ai_reply = ask_ai(user_msg)
    if ai_reply:
        log_unanswered(user_msg)
        return linkify(ai_reply)
    else:
        # AI limit over and no FAQ match
        log_unanswered(user_msg)
        return AI_LIMIT_MSG

# ==================================
# HOME ROUTE
# ==================================

@app.route('/', methods=['GET', 'POST'])
def home():
    if request.method == 'GET':
        session.clear()

    if 'chat_history' not in session:
        session['chat_history'] = []

    if request.method == 'POST':
        user_msg = request.form.get('msg', '').strip()
        reply    = process_message(user_msg)

        history = session['chat_history']
        history.append({"user": user_msg, "bot": reply})
        session['chat_history'] = history
        session.modified = True

        print(f"USER: {user_msg}")
        print(f"BOT : {reply[:80]}...")

    return render_template("chat.html", chat_history=session['chat_history'])

# ==================================
# AJAX CHAT ROUTE
# ==================================

@app.route('/chat', methods=['POST'])
def chat():
    user_msg = request.form.get('msg', '').strip()

    if not user_msg:
        return jsonify({"reply": "Please enter a question."})

    reply = process_message(user_msg)

    if 'chat_history' in session:
        session['chat_history'].append({"user": user_msg, "bot": reply})
        session.modified = True

    return jsonify({"reply": reply})

# ==================================
# RESET CHAT
# ==================================

@app.route('/reset')
def reset():
    session.clear()
    return redirect('/')

# ==================================
# RUN
# ==================================

if __name__ == "__main__":
    print("🚀 Diploma Chatbot Started Successfully")
    app.run(debug=False, use_reloader=False)