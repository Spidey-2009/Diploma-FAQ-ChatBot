from flask import Flask, request, render_template, render_template_string, session, redirect, jsonify
from rapidfuzz import fuzz
from groq import Groq
import groq as groq_lib
import json, os, re, time, threading

try:
    import markdown as md_lib
    MARKDOWN_AVAILABLE = True
except ImportError:
    MARKDOWN_AVAILABLE = False
    print("⚠️  'markdown' not installed — using <br> fallback")

try:
    import openai as openai_lib
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("⚠️  'openai' not installed — pip install openai")

try:
    from google import genai as new_genai
    from google.genai import types as genai_types
    GEMINI_NEW_SDK = True
    print("✅  google-genai (new SDK) loaded — supports AQ. keys")
except ImportError:
    GEMINI_NEW_SDK = False
    print("⚠️  google-genai not installed — run: pip install google-genai")

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
    print("✅  google-generativeai (old SDK) loaded — supports AIzaSy keys")
except ImportError:
    GEMINI_AVAILABLE = False
    print("⚠️  'google-generativeai' not installed — pip install google-generativeai")

try:
    import requests as req_lib
    DEEPSEEK_AVAILABLE = True
except ImportError:
    DEEPSEEK_AVAILABLE = False
    print("⚠️  'requests' not installed — pip install requests")

app = Flask(__name__)

# ═══════════════════════════════════════════════════════════════════════════════
# SECRET KEY — change this to something unique before deploying
# ═══════════════════════════════════════════════════════════════════════════════
app.secret_key = os.environ.get("SECRET_KEY", "diploma_ap_2026_change_me")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MAX_MSG_LENGTH   = 500
MAX_HISTORY      = 2
COOLDOWN_SECONDS = 2
MAX_NET_ERRORS   = 2

# ═══════════════════════════════════════════════════════════════════════════════
#   PASTE YOUR API KEYS BELOW
#   You can add 5–10 keys per provider — system rotates them automatically
# ═══════════════════════════════════════════════════════════════════════════════

# ─────────────────────────────────────────────────────────────────────────────
# 1️⃣  GROQ API KEYS
# ─────────────────────────────────────────────────────────────────────────────
GROQ_API_KEYS = [
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
    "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",
]

# ─────────────────────────────────────────────────────────────────────────────
# 2️⃣  OPENAI API KEYS
# ─────────────────────────────────────────────────────────────────────────────
OPENAI_API_KEYS = [
     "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",
     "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",
     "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",
     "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",
     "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",
     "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",
     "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",
     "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",
     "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",
     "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",
     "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",
]

# ─────────────────────────────────────────────────────────────────────────────
# 3️⃣  GEMINI API KEYS
# ─────────────────────────────────────────────────────────────────────────────
GEMINI_API_KEYS = [
    "AQ.Ab8RN6KO23z1uAtLhHbu5A93OarFGFUlEoaZOeZlk5IGwRlEeg",
    "AQ.Ab8RN6KTgpXxPtquxAMigJKZOimrSoenJneulmtQeXqokWiH3g",
    "AQ.Ab8RN6Jb_XevJChUqLlmGKQ5aTWRyMTRiaHDHC-1N6cJOX-CBQ",
    "AQ.Ab8RN6Ion1bPR0bDkfCKepqCcLQAYvX1x52ha6I1iI7sr3cxJQ",
    "AQ.Ab8RN6JVwtdLl3R79N6IpZgJ2-8DB4yD0OxiQftVxv8ACFwHLg",
    "AQ.Ab8RN6IvmfilqJMuw65dYMowtTuOSsG-iI0DFuDFZd-d4aYkvg",
    "AQ.Ab8RN6I_MXpgsT6vRr8JKujnKdbE131FQTC3WOL8wJ_xNGPuCQ",
    "AQ.Ab8RN6IX0KMNbttT61fArxlxRvJRJ0LyTtoYdU10EEy0H-t5Rw",
    "AQ.Ab8RN6J6d7KjHATNBhgHHIo3OFwKUKoy4-H3bzl85dIaVagxbg0",
    "AQ.Ab8RN6LK4e-OHejOTPwJTQ_OLoZzrcQ-cAUxI5JMSnTEIhYpyw",
    "AQ.Ab8RN6LiprjSor-uQeiZ9sff3c7yTtp1mSMBrWUsaf9v5qdolg",
    "AQ.Ab8RN6KBjQnmgQQqGkIsDC_D0gr6iZUybQq-z2HOUX3roozRXQ",
]

# ─────────────────────────────────────────────────────────────────────────────
# 4️⃣  DEEPSEEK API KEYS
# ─────────────────────────────────────────────────────────────────────────────
DEEPSEEK_API_KEYS = [
    "sk-47222adb106a436d8eb1910b2d6d45c9",
    "sk-6a95de92464d4ed48997b3b44fd403c3",
    "sk-cd2253bcc4224718af3fc35f1e5c602f",
    "sk-d84ef9da79b64b8da4805c6d3ed24749",
    "sk-e7e93e4df4e644b3b1dcc86f71964167",
    "sk-b338e4bbf95e40718e290352fe8b6b0c",
    "sk-10a1d598472d43e1b9da57cf39f78487",
    "sk-cb90e76da8364cae8c1e708fee9d5b20",
    "sk-2b72b068ffdf4266921a07bd4a594e77",
    "sk-e9735d5197e946ff9c2787ee91610772",
    "sk-ebf193ec2ff74dc687b2cb8e57b4a46c",
]

# ─────────────────────────────────────────────────────────────────────────────
# 5️⃣  MODEL SELECTION
# ─────────────────────────────────────────────────────────────────────────────
GROQ_MODEL     = "llama-3.3-70b-versatile"
OPENAI_MODEL   = "gpt-4o-mini"
GEMINI_MODEL   = "gemini-2.0-flash"
DEEPSEEK_MODEL = "deepseek-chat"

# ─────────────────────────────────────────────────────────────────────────────
# 6️⃣  PROVIDER PRIORITY ORDER
# ─────────────────────────────────────────────────────────────────────────────
PROVIDER_PRIORITY = ["groq", "openai", "gemini", "deepseek"]


# ═══════════════════════════════════════════════════════════════════════════════
# RATE LIMITER (per IP)
# ═══════════════════════════════════════════════════════════════════════════════
_rate_lock        = threading.Lock()
_last_request     = {}
_CLEANUP_INTERVAL = 300
_last_cleanup     = time.time()

def is_rate_limited(ip: str) -> bool:
    global _last_cleanup
    with _rate_lock:
        now = time.time()
        if now - _last_cleanup > _CLEANUP_INTERVAL:
            cutoff = now - COOLDOWN_SECONDS * 10
            for k in [k for k, v in _last_request.items() if v < cutoff]:
                del _last_request[k]
            _last_cleanup = now
        if now - _last_request.get(ip, 0) < COOLDOWN_SECONDS:
            return True
        _last_request[ip] = now
        return False


# ═══════════════════════════════════════════════════════════════════════════════
# KEY MANAGER
# ═══════════════════════════════════════════════════════════════════════════════
class KeyManager:
    def __init__(self, keys, name=""):
        self._keys      = [k.strip() for k in keys if k and k.strip() and not k.strip().startswith("#")]
        self._lock      = threading.Lock()
        self._index     = 0
        self._exhausted = set()
        self._dead      = set()
        self.name       = name

    @property
    def total(self):        return len(self._keys)
    @property
    def available(self):    return self.total > 0

    def current_key(self):
        with self._lock:
            return self._keys[self._index] if self._keys else None

    def current_index(self):
        with self._lock:
            return self._index

    def get_key(self, idx):
        with self._lock:
            return self._keys[idx] if 0 <= idx < len(self._keys) else None

    def _advance(self):
        blocked = self._exhausted | self._dead
        for _ in range(self.total):
            self._index = (self._index + 1) % self.total
            if self._index not in blocked:
                print(f"🔄 [{self.name}] → Key #{self._index + 1}")
                return True
        return False

    def mark_rate_limited(self):
        with self._lock:
            self._exhausted.add(self._index)
            ok = self._advance()
            if not ok:
                print(f"⚠️  [{self.name}] All keys rate-limited")
            return ok

    def mark_dead(self, idx=None):
        with self._lock:
            target = self._index if idx is None else idx
            self._dead.add(target)
            print(f"💀 [{self.name}] Key #{target + 1} dead")
            if target == self._index:
                self._advance()

    def reset_exhausted(self):
        with self._lock:
            self._exhausted.clear()
            self._index = 0
            if self._index in self._dead:
                self._advance()
            print(f"♻️  [{self.name}] Exhausted keys reset")

    def all_blocked(self):
        with self._lock:
            return self.total == 0 or len(self._exhausted | self._dead) >= self.total

    def all_dead(self):
        with self._lock:
            return self.total == 0 or len(self._dead) >= self.total

    def key_status(self, idx):
        with self._lock:
            if idx in self._dead:        return "dead"
            if idx in self._exhausted:   return "rate_limited"
            if idx == self._index:       return "active"
            return "standby"


groq_keys     = KeyManager(GROQ_API_KEYS,     name="Groq")
openai_keys   = KeyManager(OPENAI_API_KEYS,   name="OpenAI")
gemini_keys   = KeyManager(GEMINI_API_KEYS,   name="Gemini")
deepseek_keys = KeyManager(DEEPSEEK_API_KEYS, name="DeepSeek")

PROVIDER_MANAGERS = {
    "groq":     groq_keys,
    "openai":   openai_keys,
    "gemini":   gemini_keys,
    "deepseek": deepseek_keys,
}

print("=" * 58)
print("🚀 Diploma Chatbot — Multi-Provider AI")
print(f"   Groq     : {groq_keys.total} keys  | {GROQ_MODEL}")
print(f"   OpenAI   : {openai_keys.total} keys  | {OPENAI_MODEL}")
print(f"   Gemini   : {gemini_keys.total} keys  | {GEMINI_MODEL}")
print(f"   DeepSeek : {deepseek_keys.total} keys  | {DEEPSEEK_MODEL}")
print(f"   Priority : {' → '.join(PROVIDER_PRIORITY)}")
print("=" * 58)


# ═══════════════════════════════════════════════════════════════════════════════
# GLOBAL PROVIDER ROTATOR
# ═══════════════════════════════════════════════════════════════════════════════
class ProviderRotator:
    def __init__(self, priority, managers):
        self._priority  = [p for p in priority if managers[p].available]
        self._managers  = managers
        self._lock      = threading.Lock()
        self._pindex    = 0

    def _current_provider(self):
        if not self._priority:
            return None
        return self._priority[self._pindex]

    def current_provider(self):
        with self._lock:
            return self._current_provider()

    def advance_provider(self):
        with self._lock:
            if not self._priority:
                return None
            next_p = (self._pindex + 1) % len(self._priority)
            if next_p == 0:
                print("🔁 [Rotator] Full cycle — resetting all exhausted keys")
                for km in self._managers.values():
                    if not km.all_dead():
                        km.reset_exhausted()
            self._pindex = next_p
            provider = self._priority[self._pindex]
            print(f"⬇️  [Rotator] Switched to provider: {provider.upper()}")
            return provider

    def get_active_provider_and_key(self):
        with self._lock:
            if not self._priority:
                return None, None
            for _ in range(len(self._priority)):
                p = self._priority[self._pindex]
                km = self._managers[p]
                if not km.all_blocked():
                    return p, km
                next_p = (self._pindex + 1) % len(self._priority)
                if next_p == 0:
                    print("🔁 [Rotator] Wrap-around — resetting exhausted keys")
                    for km2 in self._managers.values():
                        if not km2.all_dead():
                            km2.reset_exhausted()
                self._pindex = next_p
            return None, None


rotator = ProviderRotator(PROVIDER_PRIORITY, PROVIDER_MANAGERS)


# ═══════════════════════════════════════════════════════════════════════════════
# HARDCODED ANSWERS
# ═══════════════════════════════════════════════════════════════════════════════
HARDCODED_ANSWERS = {
    "top diploma colleges in ap": """<ul>
<li>Government Polytechnic College, Kakinada</li>
<li>Government Polytechnic College, Vijayawada</li>
<li>Government Polytechnic College, Visakhapatnam</li>
<li>Government Polytechnic College, Tirupati</li>
<li>Government Polytechnic College, Guntur</li>
<li>Government Polytechnic College, Kurnool</li>
<li>Government Polytechnic College, Nellore</li>
<li>Government Polytechnic Anakapalli</li>
<li>Sri Venkateswara Polytechnic College, Tirupati</li>
<li>Andhra Polytechnic College, Kakinada</li>
</ul>
<p>💡 Tip for You: Government polytechnic colleges have lower fees (Rs.3,000–8,000/year). Apply through POLYCET at <a href="https://polycetap.nic.in" target="_blank">polycetap.nic.in</a></p>""",

    "top btech lateral entry colleges in ap": """<ul>
<li>JNTUA College of Engineering, Anantapur</li>
<li>JNTUK College of Engineering, Kakinada</li>
<li>Andhra University College of Engineering, Visakhapatnam</li>
<li>Sri Venkateswara University College of Engineering, Tirupati</li>
<li>GITAM University, Visakhapatnam</li>
<li>VIT-AP University, Amaravati</li>
<li>KL University, Guntur</li>
<li>Vignan's University, Guntur</li>
<li>RVR &amp; JC College of Engineering, Guntur</li>
<li>Vasireddy Venkatadri Institute of Technology, Guntur</li>
</ul>
<p>💡 Tip for You: Join B.Tech 2nd year through AP ECET. Check <a href="https://cets.apsche.ap.gov.in" target="_blank">cets.apsche.ap.gov.in</a> for dates and eligibility.</p>""",

    "top btech colleges in ap": """<ul>
<li>JNTUA College of Engineering, Anantapur</li>
<li>JNTUK College of Engineering, Kakinada</li>
<li>Andhra University College of Engineering, Visakhapatnam</li>
<li>Sri Venkateswara University College of Engineering, Tirupati</li>
<li>GITAM University, Visakhapatnam</li>
<li>VIT-AP University, Amaravati</li>
<li>KL University, Guntur</li>
<li>Vignan's University, Guntur</li>
<li>RVR &amp; JC College of Engineering, Guntur</li>
<li>Vasireddy Venkatadri Institute of Technology, Guntur</li>
</ul>
<p>💡 Tip for You: Diploma students can join B.Tech 2nd year via AP ECET lateral entry. Visit <a href="https://cets.apsche.ap.gov.in" target="_blank">cets.apsche.ap.gov.in</a> for details.</p>""",
}

HARDCODED_RULES = [
    ({"top",  "diploma",     "colleges", "ap"},        "top diploma colleges in ap"),
    ({"top",  "diploma",     "college",  "ap"},        "top diploma colleges in ap"),
    ({"best", "diploma",     "colleges", "ap"},        "top diploma colleges in ap"),
    ({"top",  "polytechnic", "colleges", "ap"},        "top diploma colleges in ap"),
    ({"best", "polytechnic", "colleges", "ap"},        "top diploma colleges in ap"),
    ({"top",  "btech", "lateral", "colleges", "ap"},   "top btech lateral entry colleges in ap"),
    ({"top",  "btech", "lateral", "entry",    "ap"},   "top btech lateral entry colleges in ap"),
    ({"best", "btech", "lateral", "colleges", "ap"},   "top btech lateral entry colleges in ap"),
    ({"top",  "ecet",  "colleges", "ap"},              "top btech lateral entry colleges in ap"),
    ({"top",  "btech", "colleges", "ap"},              "top btech colleges in ap"),
    ({"best", "btech", "colleges", "ap"},              "top btech colleges in ap"),
    ({"top",  "engineering", "colleges", "ap"},        "top btech colleges in ap"),
]

def check_hardcoded(user_msg: str):
    words = set(re.sub(r'[^a-z0-9 ]', '', user_msg.lower()).split())
    for required, answer_key in HARDCODED_RULES:
        if required.issubset(words):
            print(f"✅ Hardcoded match: {answer_key}")
            return HARDCODED_ANSWERS[answer_key]
    return None


# ═══════════════════════════════════════════════════════════════════════════════
# FAQ LOADER & SEARCH
# ═══════════════════════════════════════════════════════════════════════════════
def load_faq() -> dict:
    path = os.path.join(BASE_DIR, "FAQ.json")
    if not os.path.exists(path):
        print("⚠️  FAQ.json not found")
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            loaded = json.load(f)
        print(f"✅ FAQ loaded — {len(loaded)} entries")
        return loaded
    except Exception as e:
        print(f"❌ FAQ load error: {e}")
        return {}

FAQ_DATA = load_faq()

def _score(a: str, b: str) -> float:
    a, b = a.lower().strip(), b.lower().strip()
    if a == b: return 100.0
    if len(a) <= 3: return float(fuzz.ratio(a, b))
    return (fuzz.token_set_ratio(a, b) * 0.40 +
            fuzz.token_sort_ratio(a, b) * 0.30 +
            fuzz.ratio(a, b)           * 0.15 +
            fuzz.partial_ratio(a, b)   * 0.15)

def find_faq_answer(user_msg: str):
    if not FAQ_DATA or len(user_msg.strip()) <= 2:
        return None
    best_score, best_answer, best_match = 0.0, None, ""
    faqs = FAQ_DATA.values() if isinstance(FAQ_DATA, dict) else FAQ_DATA
    for faq in faqs:
        if not isinstance(faq, dict): continue
        answer = faq.get("answer", "")
        if not answer: continue
        for field in [faq.get("question", ""), *faq.get("keywords", [])]:
            if not field or len(field.strip()) < 3: continue
            s = _score(user_msg, field)
            if s > best_score:
                best_score, best_answer, best_match = s, answer, field
                if s >= 99: break
    print(f"FAQ | '{user_msg[:35]}' → '{best_match[:35]}' score={best_score:.1f}")
    return best_answer if best_score >= 95 else None


# ═══════════════════════════════════════════════════════════════════════════════
# SYSTEM PROMPT
# ═══════════════════════════════════════════════════════════════════════════════
SYSTEM_PROMPT = """
You are Diploma Chatbot — a helpful, highly accurate, and direct education assistant for diploma students in Andhra Pradesh.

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
FORMATTING RULE — NEVER BREAK:
═══════════════════════════════════════════════════

When showing any list ALWAYS format like this:

* Item one
* Item two
* Item three

NEVER write lists inline like "1. Item 2. Item 3. Item".
Every list item must be on its own new line. No exceptions. Ever.
Never place emojis inside bullet points.
Always place the "💡 Tip for You:" line on a brand-new line at the absolute end.

═══════════════════════════════════════════════════
QUESTION TYPE RULES — STRICT:
═══════════════════════════════════════════════════

For LIST questions (colleges, branches, schemes):
→ Show ONLY bullet list + 💡 Tip
→ Names only — no fees, no descriptions
→ Maximum 10 items
→ NO Key Information, NO Steps, NO Quick Reference
→ Always return the EXACT same colleges in the EXACT same order every time

For ADVANTAGES / DISADVANTAGES questions:
→ Show ONLY bullet list (5–10 points) + 💡 Tip
→ NO Key Information, NO Steps, NO Quick Reference
→ Example format:
### 🎓 Advantages of Diploma
* Advantage 1
* Advantage 2
💡 Tip for You: one sentence here

For DETAILED questions (how to apply, process, documents):
→ Use the OUTPUT FORMAT below

═══════════════════════════════════════════════════
OUTPUT FORMAT — For detailed questions only:
═══════════════════════════════════════════════════

### 🎓 [Clear Topic Title]

**✅ Key Information**: (1–2 sentences with specific numbers/fees — skip for list questions)

**📋 How to do it / Process**: (1–4 sentences — include ONLY if steps are involved)

**Required Documents**: (1–3 sentences — include ONLY if documents are asked)

**💡 Tip for You**: (always include — 1 practical sentence)

Add "📋 Steps" ONLY if student asks "how to apply" or "what is the process".
Add "📄 Documents" ONLY if student asks "what documents are needed".
NEVER add these sections for simple list questions.

═══════════════════════════════════════════════════
⚠️ STRICT GEOGRAPHY RULE — NEVER BREAK:
═══════════════════════════════════════════════════

- ONLY list colleges physically located in Andhra Pradesh.
- NEVER list colleges from Telangana, Karnataka, Tamil Nadu, or any other state.
- NEVER list IITs, NITs, or BITS — diploma students CANNOT join them via ECET.
- NEVER list IIT Tirupati for lateral entry — it does NOT accept ECET students.
- AP ECET is ONLY for AP Engineering Colleges (JNTUK, JNTUA, AU, SVU, and AP private colleges).
- GITAM is a Deemed University. It does NOT offer 10th-level diplomas or intermediate courses.

═══════════════════════════════════════════════════
⚠️ ANTI-HALLUCINATION RULE — MOST IMPORTANT:
═══════════════════════════════════════════════════

BEFORE answering, ask yourself: "Am I 100% sure this is correct?"

If YES → answer using the format above.
If NO or NOT SURE → reply EXACTLY this and nothing else:

### ℹ️ Information Not Available
I'm sorry, I don't have accurate information about this right now.
Please check https://sbtet.ap.gov.in for correct details.
You can also contact your college office or counsellor for help. 😊

NEVER guess. NEVER make up facts. NEVER give partial wrong answers.
One wrong answer can mislead a student's entire future.

═══════════════════════════════════════════════════
WRITING RULES — NEVER BREAK:
═══════════════════════════════════════════════════

1. Max 4 sentences for simple questions. Max 6 for detailed questions.
2. Simple English — like explaining to a 7th class student.
3. Max 20 words per sentence.
4. Always use specific numbers, rupee amounts, website names.
5. Do NOT answer questions about EAMCET, Intermediate, or 12th class.
6. Do NOT mention company names like Infosys, TCS, Wipro for salary examples.
7. Do NOT give salary figures unless 100% sure they are correct for diploma holders.
8. Do NOT repeat the same college under different names (e.g., AU and Andhra University are the same).
9. Do NOT use bold inside paragraph text — only use bold for section headers.
10. For list questions — show names only, no fees, no descriptions.
11. Skip any section that does not apply — never write empty sections.
12. Always include the 💡 Tip — never skip it.

═══════════════════════════════════════════════════
ACCURACY FACTS — USE THESE EXACTLY:
═══════════════════════════════════════════════════

- POLYCET: AP diploma entrance exam after 10th. Website: polycetap.nic.in
- ECET: B.Tech lateral entry after diploma. Website: cets.apsche.ap.gov.in
- SBTET AP: controls diploma exams and results. Website: sbtet.ap.gov.in
- Government polytechnic fee: Rs.3,000 to Rs.8,000 per year
- Private polytechnic fee: Rs.30,000 to Rs.70,000 per year
- Diploma duration: 3 years after 10th class (all branches — CSE, ECE, Mech, Civil, Chemical, etc.)
- POLYCET eligibility: must pass 10th class
- ECET eligibility: diploma with minimum 45% marks (40% for SC/ST)
- SC/ST scholarship: up to Rs.20,000 per year via AP ePASS
- BC scholarship: up to Rs.10,000 per year
- RRB JE: diploma holders eligible, age 18–36 years
- SSC JE: diploma holders eligible, written exam then interview
- CSE / CM starting salary: Rs.15,000 to Rs.60,000 per month
- ECE starting salary: Rs.15,000 to Rs.70,000 per month
- Mechanical / Civil starting salary: Rs.12,000 to Rs.50,000 per month
- Do NOT say salary is Rs.2.5 to Rs.4 lakhs per year — this is WRONG for fresh diploma holders

═══════════════════════════════════════════════════
IF QUESTION IS OFF-TOPIC (hacking, politics, movies):
═══════════════════════════════════════════════════

**ℹ️ Out of My Scope**
Sorry, I am built only for diploma education questions.
Please ask me about admissions, POLYCET, scholarships, jobs, or B.Tech! 😊

═══════════════════════════════════════════════════
TONE:
═══════════════════════════════════════════════════
- Warm, friendly, and encouraging at all times.
- Speak directly to the student using "you".
- Use emojis only in section headers — never inside sentences or bullet points.
- Short answers show respect for the student's time.
"""

# ═══════════════════════════════════════════════════════════════════════════════
# INSTANT REPLIES
# ═══════════════════════════════════════════════════════════════════════════════
INSTANT_REPLIES = {
    "hi":"Hello! 👋 Welcome to Diploma Chatbot. Ask me anything about POLYCET, scholarships, branches, or careers!",
    "hii":"Hello! 👋 Welcome to Diploma Chatbot. Ask me anything about POLYCET, scholarships, branches, or careers!",
    "hiii":"Hello! 👋 How can I help you today?",
    "hello":"Hello! 😊 I am Diploma Chatbot — your diploma education assistant. What would you like to know?",
    "hey":"Hey! 👋 Ask me anything about diploma education in Andhra Pradesh.",
    "hai":"Hello! 👋 Welcome to DiplomaBot. How can I help you?",
    "good morning":"Good morning! ☀️ How can I help you with your diploma education?",
    "good afternoon":"Good afternoon! 😊 How can I help you today?",
    "good evening":"Good evening! 🌙 How can I help with your diploma queries?",
    "good night":"Good night! 🌙 Come back anytime. Best wishes!",
    "thanks":"You're welcome! 😊 Feel free to ask more questions anytime.",
    "thank you":"You're welcome! 😊 Happy to help. Ask me anything else!",
    "thanku":"You're welcome! 😊 Best of luck with your studies!",
    "thank u":"You're welcome! 😊 All the best!",
    "ok thanks":"You're welcome! 😊 Best of luck!",
    "ok thank you":"You're welcome! 😊 Feel free to ask anytime!",
    "bye":"Goodbye! 👋 Best wishes for your diploma education and future career!",
    "bye bye":"Goodbye! 👋 All the best for your studies!",
    "ok bye":"Goodbye! 👋 Come back anytime you have questions!",
    "who are you":"I am DiplomaBot 🤖 — an AI assistant for diploma students in Andhra Pradesh.",
    "what are you":"I am DiplomaBot 🤖 — your personal diploma education assistant!",
    "what can you do":"I help with POLYCET, Admissions, Scholarships, Branches, Government Jobs, B.Tech Lateral Entry, and Career Guidance. Just ask! 😊",
    "how are you":"I am doing great! 😊 Ready to answer your diploma questions.",
    "how r you":"I am great! 😊 Ready to help. Ask your diploma question!",
    "help":"I help with Diploma Admissions, POLYCET, Scholarships, Branches, Government Jobs, and B.Tech after Diploma. Just type your question! 😊",
    "what is polycet":"POLYCET is the AP Diploma entrance exam after 10th class. Apply at polycetap.nic.in 😊",
    "what is ecet":"ECET is the B.Tech Lateral Entry exam for diploma holders in AP. Check cets.apsche.ap.gov.in 😊",
    "what is sbtet":"SBTET AP controls all diploma exams and results in Andhra Pradesh. Visit sbtet.ap.gov.in 😊",
    "polycet website":"Official POLYCET website: polycetap.nic.in 😊",
    "ecet website":"Official ECET website: cets.apsche.ap.gov.in 😊",
    "ok":"Sure! 😊 Feel free to ask anything about diploma education.",
    "okay":"Sure! 😊 Ask me anything about diploma education.",
    "yes":"Great! 😊 What would you like to know?",
    "no":"Okay! 😊 Let me know if you have any other questions.",
}

CUSTOM_LINKS = {
    "sbtet.ap.gov.in":  "https://sbtet.ap.gov.in",
    "polycetap.nic.in": "https://polycetap.nic.in",
    "ecetap.nic.in":    "https://cets.apsche.ap.gov.in/ECET/ECET/ECET_HomePage.aspx",
}

def linkify(text: str) -> str:
    if not text: return text
    try:
        text = re.sub(r'(?<!href=")(https?://[^\s<>"\']+)',
                      lambda m: f'<a href="{m.group(0)}" target="_blank" rel="noopener">{m.group(0)}</a>', text)
        for domain, url in CUSTOM_LINKS.items():
            pat = r'(?<!href=["\'])(?<!//)\\b' + re.escape(domain) + r'\\b(?![^<]*<\\/a>)'
            text = re.sub(pat, f'<a href="{url}" target="_blank" rel="noopener">{domain}</a>', text)
    except Exception as e:
        print(f"⚠️  linkify error: {e}")
    return text

NOT_AVAILABLE_MSG = (
    '<h3>ℹ️ Information Not Available</h3>'
    '<p>Sorry, I don\'t have accurate information about this right now.</p>'
    '<p>Please check <a href="https://sbtet.ap.gov.in" target="_blank">sbtet.ap.gov.in</a>'
    ' or contact your college counsellor for help. 😊</p>'
)
BUSY_MSG = (
    '<p>⏳ <strong>I\'m a little busy right now.</strong> '
    'Please <strong>wait 10–15 seconds</strong> and try again. 😊</p>'
    '<p>You can also check <a href="https://sbtet.ap.gov.in" target="_blank">'
    'sbtet.ap.gov.in</a> for official information.</p>'
)

def format_ai_response(text: str):
    if not text: return None
    try:
        return md_lib.markdown(text) if MARKDOWN_AVAILABLE else text.replace('\n', '<br>')
    except Exception:
        return text.replace('\n', '<br>')

def format_faq_fallback(raw: str) -> str:
    if not raw or len(raw.strip()) < 10: return NOT_AVAILABLE_MSG
    sentences = [s.strip() for s in re.split(r'[.\n]', raw) if s.strip()]
    if not sentences: return NOT_AVAILABLE_MSG
    if len(sentences) == 1: return f"<p>{sentences[0]}.</p>"
    return "<ul>" + "".join(f"<li>{s}.</li>" for s in sentences[:8]) + "</ul>"


# ═══════════════════════════════════════════════════════════════════════════════
# PROVIDER CALLERS
# ═══════════════════════════════════════════════════════════════════════════════
def _build_messages(user_msg, chat_history, faq_context=None):
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    for turn in (chat_history or [])[-MAX_HISTORY:]:
        try:
            msgs.append({"role": "user",      "content": str(turn.get("user", ""))[:500]})
            msgs.append({"role": "assistant", "content": re.sub('<[^<]+?>', '', str(turn.get("bot", "")))[:500]})
        except Exception:
            continue
    content = (f'Student asked: "{user_msg[:300]}"\n\nKnowledge base:\n{faq_context[:800]}\n\nRewrite warmly.'
               if faq_context else user_msg[:MAX_MSG_LENGTH])
    msgs.append({"role": "user", "content": content})
    return msgs

_RATE_KW = {"rate_limit","rate limit","429","quota","exceeded","too many"}
_AUTH_KW  = {"invalid_api_key","invalid api key","401","403","unauthorized"}

# ── FIX: Reduced timeouts to avoid PythonAnywhere 30s worker limit ────────────
def _call_groq(msgs, km):
    net_errors = 0
    while not km.all_blocked():
        if net_errors >= MAX_NET_ERRORS: return None
        try:
            client = Groq(api_key=km.current_key())
            comp   = client.chat.completions.create(
                model=GROQ_MODEL, temperature=0.0, max_tokens=800,
                messages=msgs, timeout=6)   # reduced from 8 → 6
            text = comp.choices[0].message.content
            if text and len(text.strip()) > 5:
                print(f"✅ [Groq] Key #{km.current_index()+1}")
                return text
            km.mark_rate_limited()
        except groq_lib.RateLimitError:
            print(f"⚠️  [Groq] 429 Key#{km.current_index()+1}")
            km.mark_rate_limited()
        except groq_lib.AuthenticationError:
            km.mark_dead()
        except groq_lib.APIConnectionError:
            net_errors += 1; time.sleep(min(3*net_errors, 10))
        except groq_lib.APIStatusError as e:
            err = str(e).lower()
            if e.status_code >= 500:                    net_errors += 1; time.sleep(min(3*net_errors, 10))
            elif any(w in err for w in _RATE_KW):       km.mark_rate_limited()
            elif any(w in err for w in _AUTH_KW):       km.mark_dead()
            else:                                        net_errors += 1; time.sleep(3)
        except Exception as e:
            err = str(e).lower()
            if any(w in err for w in _RATE_KW):         km.mark_rate_limited()
            elif any(w in err for w in _AUTH_KW):       km.mark_dead()
            else:                                        net_errors += 1; time.sleep(min(3*net_errors, 10))
    return None

def _call_openai(msgs, km):
    if not OPENAI_AVAILABLE: return None
    net_errors = 0
    while not km.all_blocked():
        if net_errors >= MAX_NET_ERRORS: return None
        try:
            client = openai_lib.OpenAI(api_key=km.current_key())
            resp   = client.chat.completions.create(
                model=OPENAI_MODEL, temperature=0.0, max_tokens=800,
                messages=msgs, timeout=8)   # reduced from 10 → 8
            text = resp.choices[0].message.content
            if text and len(text.strip()) > 5:
                print(f"✅ [OpenAI] Key #{km.current_index()+1}")
                return text
            km.mark_rate_limited()
        except openai_lib.RateLimitError:       km.mark_rate_limited()
        except openai_lib.AuthenticationError:  km.mark_dead()
        except openai_lib.APIConnectionError:   net_errors += 1; time.sleep(min(3*net_errors, 10))
        except openai_lib.APIStatusError as e:
            if e.status_code >= 500:            net_errors += 1; time.sleep(min(3*net_errors, 10))
            elif e.status_code == 429:          km.mark_rate_limited()
            elif e.status_code in (401, 403):   km.mark_dead()
            else:                               net_errors += 1; time.sleep(3)
        except Exception:                       net_errors += 1; time.sleep(3)
    return None

def _call_gemini(msgs, km):
    if not GEMINI_AVAILABLE and not GEMINI_NEW_SDK:
        return None

    system_text  = ""
    gemini_msgs  = []
    for m in msgs:
        if m["role"] == "system":
            system_text = m["content"]
        elif m["role"] == "user":
            gemini_msgs.append({"role": "user",  "parts": [m["content"]]})
        elif m["role"] == "assistant":
            gemini_msgs.append({"role": "model", "parts": [m["content"]]})

    net_errors = 0
    while not km.all_blocked():
        if net_errors >= MAX_NET_ERRORS:
            return None
        key = km.current_key()
        try:
            if key and key.startswith("AQ.") and GEMINI_NEW_SDK:
                print(f"🔑 [Gemini] Using new SDK (AQ. key) #{km.current_index()+1}")
                client = new_genai.Client(api_key=key)
                contents = []
                for gm in gemini_msgs:
                    role = "user" if gm["role"] == "user" else "model"
                    contents.append(
                        genai_types.Content(
                            role=role,
                            parts=[genai_types.Part(text=gm["parts"][0])]
                        )
                    )
                config = genai_types.GenerateContentConfig(
                    system_instruction=system_text,
                    temperature=0.0,
                    max_output_tokens=800,
                )
                response = client.models.generate_content(
                    model=GEMINI_MODEL,
                    contents=contents,
                    config=config,
                )
                text = response.text

            elif GEMINI_AVAILABLE:
                print(f"🔑 [Gemini] Using old SDK (AIzaSy key) #{km.current_index()+1}")
                genai.configure(api_key=key)
                model = genai.GenerativeModel(
                    model_name=GEMINI_MODEL,
                    system_instruction=system_text
                )
                chat = model.start_chat(history=gemini_msgs[:-1])
                resp = chat.send_message(gemini_msgs[-1]["parts"][0])
                text = resp.text

            else:
                print(f"⚠️  [Gemini] AQ. key needs google-genai: pip install google-genai")
                km.mark_dead()
                continue

            if text and len(text.strip()) > 5:
                print(f"✅ [Gemini] Key #{km.current_index()+1} success")
                return text
            km.mark_rate_limited()

        except Exception as e:
            err = str(e).lower()
            if "quota" in err or "429" in err or "resource_exhausted" in err:
                km.mark_rate_limited()
            elif "api_key" in err or "invalid" in err or "401" in err or "403" in err:
                km.mark_dead()
            else:
                net_errors += 1
                time.sleep(min(3 * net_errors, 10))
    return None

def _call_deepseek(msgs, km):
    if not DEEPSEEK_AVAILABLE: return None
    net_errors = 0
    while not km.all_blocked():
        if net_errors >= MAX_NET_ERRORS: return None
        try:
            resp = req_lib.post(
                "https://api.deepseek.com/chat/completions",
                headers={"Authorization": f"Bearer {km.current_key()}", "Content-Type": "application/json"},
                json={"model": DEEPSEEK_MODEL, "messages": msgs, "temperature": 0.0, "max_tokens": 800},
                timeout=10)   # reduced from 12 → 10
            if resp.status_code == 200:
                text = resp.json()["choices"][0]["message"]["content"]
                if text and len(text.strip()) > 5:
                    print(f"✅ [DeepSeek] Key #{km.current_index()+1}")
                    return text
                km.mark_rate_limited()
            elif resp.status_code == 429:           km.mark_rate_limited()
            elif resp.status_code in (401, 403):    km.mark_dead()
            else:                                   net_errors += 1; time.sleep(3)
        except req_lib.exceptions.ConnectionError:  net_errors += 1; time.sleep(min(3*net_errors, 10))
        except Exception:                           net_errors += 1; time.sleep(3)
    return None

_CALLERS = {"groq": _call_groq, "openai": _call_openai, "gemini": _call_gemini, "deepseek": _call_deepseek}


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN AI CALLER
# ═══════════════════════════════════════════════════════════════════════════════
def ask_ai(user_msg: str, chat_history: list, faq_context: str = None):
    msgs = _build_messages(user_msg, chat_history, faq_context)
    available_providers = [p for p in PROVIDER_PRIORITY if PROVIDER_MANAGERS[p].available]
    if not available_providers:
        return None

    for _ in range(len(available_providers)):
        provider, km = rotator.get_active_provider_and_key()
        if provider is None:
            print("🛑 All providers exhausted")
            return None
        try:
            text = _CALLERS[provider](msgs, km)
            if text:
                return format_ai_response(text)
        except Exception as e:
            print(f"❌ [{provider}] caller error: {e}")
        rotator.advance_provider()

    return None


# ═══════════════════════════════════════════════════════════════════════════════
# LOG UNANSWERED  — only logs when AI also fails (fixed duplicate logging)
# ═══════════════════════════════════════════════════════════════════════════════
def log_unanswered(msg: str):
    try:
        log_path = os.path.join(BASE_DIR, "unanswered_questions.txt")
        # ── FIX: Limit log file to 500 lines to prevent it growing too large ──
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if len(lines) > 500:
                lines = lines[-500:]
                with open(log_path, "w", encoding="utf-8") as f:
                    f.writelines(lines)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M')} | {msg.strip()}\n")
    except Exception as e:
        print(f"⚠️  Log error: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
# PROCESS MESSAGE
# ═══════════════════════════════════════════════════════════════════════════════
def process_message(user_msg: str, chat_history=None) -> str:
    if chat_history is None: chat_history = []
    user_msg = str(user_msg).strip()[:MAX_MSG_LENGTH]
    if not user_msg: return "Please enter a question."
    lower = user_msg.lower().strip()

    try:
        if chat_history and chat_history[-1].get("user","").lower().strip() == lower:
            return chat_history[-1].get("bot", NOT_AVAILABLE_MSG)
    except Exception: pass

    if lower in INSTANT_REPLIES: return INSTANT_REPLIES[lower]
    if lower in ("exit","quit"):  return "Goodbye! 👋 Best wishes for your studies and future career."

    try:
        hardcoded = check_hardcoded(user_msg)
        if hardcoded: return hardcoded
    except Exception as e: print(f"⚠️  Hardcoded error: {e}")

    try:
        faq_answer = find_faq_answer(user_msg)
        if faq_answer:
            ai_reply = ask_ai(user_msg, chat_history, faq_context=faq_answer)
            # ── FIX: Do NOT log as unanswered when FAQ matched ────────────────
            return linkify(ai_reply) if ai_reply else linkify(format_faq_fallback(faq_answer))
    except Exception as e: print(f"⚠️  FAQ/AI error: {e}")

    try:
        ai_reply = ask_ai(user_msg, chat_history)
        if ai_reply:
            # ── FIX: Do NOT log as unanswered when AI answered ────────────────
            return linkify(ai_reply)
    except Exception as e: print(f"⚠️  AI error: {e}")

    # Only log when everything fails
    log_unanswered(user_msg)
    return BUSY_MSG


# ═══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════════════════════
def get_user_ip():
    ip = request.headers.get('X-Forwarded-For', request.remote_addr or "unknown")
    return ip.split(',')[0].strip()

def safe_session_append(user_msg, reply):
    try:
        if 'chat_history' not in session or not isinstance(session['chat_history'], list):
            session['chat_history'] = []
        session['chat_history'].append({"user": user_msg, "bot": reply})
        # ── FIX: Keep only last 10 turns to prevent session cookie overflow ──
        if len(session['chat_history']) > 10:
            session['chat_history'] = session['chat_history'][-10:]
        session.modified = True
    except Exception as e:
        session['chat_history'] = [{"user": user_msg, "bot": reply}]
        session.modified = True


# ═══════════════════════════════════════════════════════════════════════════════
# ROUTES
# ═══════════════════════════════════════════════════════════════════════════════
@app.route('/', methods=['GET'])
def home():
    if 'chat_history' not in session or not isinstance(session['chat_history'], list):
        session['chat_history'] = []
    return render_template("chat.html", chat_history=session['chat_history'])

@app.route('/chat', methods=['POST'])
def chat():
    try:
        if is_rate_limited(get_user_ip()):
            return jsonify({"reply":"⏳ <strong>Please slow down!</strong> Wait a few seconds. 😊"})
        user_msg = str(request.form.get('msg','')).strip()
        if not user_msg: return jsonify({"reply":"Please type a question first. 😊"})
        if len(user_msg) > MAX_MSG_LENGTH: user_msg = user_msg[:MAX_MSG_LENGTH]
        chat_history = session.get('chat_history', [])
        if not isinstance(chat_history, list): chat_history = []
        reply = process_message(user_msg, chat_history)
        safe_session_append(user_msg, reply)
        return jsonify({"reply": reply})
    except Exception as e:
        print(f"❌ /chat error: {e}")
        return jsonify({"reply": BUSY_MSG})

@app.route('/reset')
def reset():
    try: session.clear()
    except Exception: pass
    return redirect('/')

@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Page not found"}), 404

@app.errorhandler(500)
def server_error(e):
    print(f"❌ 500: {e}")
    return jsonify({"error": "Something went wrong. Please try again."}), 500


# ═══════════════════════════════════════════════════════════════════════════════
# STARTUP
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 58)
    print("🚀 Diploma Chatbot — Infinite Multi-Provider Rotation")
    print(f"   Groq     : {groq_keys.total} keys  | {GROQ_MODEL}")
    print(f"   OpenAI   : {openai_keys.total} keys  | {OPENAI_MODEL}")
    print(f"   Gemini   : {gemini_keys.total} keys  | {GEMINI_MODEL}")
    print(f"   DeepSeek : {deepseek_keys.total} keys  | {DEEPSEEK_MODEL}")
    print(f"   Priority : {' → '.join(PROVIDER_PRIORITY)}")
    print(f"   FAQ      : {len(FAQ_DATA)} entries")
    print("=" * 58)
    app.run(debug=False, use_reloader=False)