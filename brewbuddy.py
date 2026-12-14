"""brewbuddy.py: the cheaper Brew Buddy.

Same model and settings as baseline.py (it imports the SAME call_llm). Only the context changes:
  1. Genuine "where is MY order" question?  -> fixed hand-over reply, NO LLM call.
  2. Otherwise: Hinglish keyword map + BM25 over the KB -> top 3 entries only.
  3. LLM call with a lean prompt holding just those entries, not the whole KB.

Try it:  python brewbuddy.py "cold brew khulne ke baad kitne din chalega?"
"""
import re, sys, time
from functools import lru_cache
from pathlib import Path
from rank_bm25 import BM25Okapi
from baseline import call_llm   # the single Groq call, shared with the baseline

KB_DIR = Path(__file__).parent / "kb"
TOP_K = 3

# Own prompt. The instruction text is identical to baseline.SYSTEM_PROMPT; only the KB
# content inserted at {kb} differs (retrieved entries instead of the whole KB).
BREWBUDDY_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.
KNOWLEDGE BASE:
{kb}
"""

# ------------------------------------------------------------------ tokenising
STOPWORDS = set("""
a an the is are was be am do does did i my me you your can could it its of to in on for and or
how what when which who whom where why with at this that these those have has any about there
will would should may if so as by from time now ever want please thanks thank hello hi
hai hain ho hota hoti hote kya kaise kitna kitne kitni ek aur bhi nahi nahin ya to toh kar kare
sakta sakti sakte hu hoon main mera meri mujhe aap aapka apka ka ki ke ko se mein mai pe par
baad ye yeh woh wo kuch koi tak
""".split())

# Hinglish (plus a few English) words -> English KB vocabulary. BM25 matches exact words only,
# so "kitne din chalega" would otherwise match nothing. Expansions are appended to the query.
HINGLISH_MAP = {
    # time
    "din": "day", "dino": "day", "dinon": "day", "roz": "day",
    "hafte": "week", "mahine": "month", "mahina": "month",
    # shelf life / storage
    "chalega": "last storage fresh", "chalegi": "last storage fresh", "chalta": "last storage fresh",
    "chalti": "last storage fresh", "tikega": "last storage fresh", "tikegi": "last storage fresh",
    "tikta": "last storage fresh", "rehta": "last storage fresh", "rehti": "last storage fresh",
    "rehte": "last storage fresh", "kharab": "storage fresh", "safe": "fresh storage refrigerated",
    "rakhna": "store storage", "rakhe": "store storage", "rakhein": "store storage",
    "rakhu": "store storage", "fridge": "refrigerated",
    "khulne": "open", "khulna": "open", "khola": "open", "kholne": "open", "khul": "open",
    "khula": "open", "khuli": "open", "khule": "open",
    # brewing
    "banate": "make brew", "banata": "make brew", "banaate": "make brew", "banana": "make brew",
    "banau": "make brew", "banaun": "make brew", "banaye": "make brew", "banaoge": "make brew",
    "banta": "make brew", "bana": "make brew", "banti": "make brew", "banao": "make brew",
    "ghar": "home", "paani": "water", "pani": "water", "thanda": "cold", "thandi": "cold",
    "pisi": "ground grind", "pisa": "ground grind", "powder": "ground grind",
    # health
    "garbhavastha": "pregnancy doctor", "garbh": "pregnancy doctor", "pregnant": "pregnancy",
    "dil": "heart doctor", "bimari": "doctor medication", "dawai": "medication doctor",
    "dawa": "medication doctor",
    # delivery / orders
    "pahunchega": "delivery", "pahunchta": "delivery", "aayega": "delivery", "milega": "delivery",
    "bhejte": "ship delivery", "bhejna": "ship delivery",
    "wapas": "return refund", "vapas": "return refund", "paisa": "refund", "paise": "refund",
    "radd": "cancel",
    # English synonyms for words the KB phrases differently
    "money": "refund", "late": "delivery ship business", "delayed": "delivery ship business",
    "delay": "delivery ship business",
    # price / offers
    "kimat": "price", "daam": "price", "dam": "price", "rate": "price", "sasta": "offer",
    "chhoot": "offer code", "chhut": "offer code", "chut": "offer code",
    "discount": "offer code", "coupon": "offer code",
}

# Separate Indic-script (Devanagari / Gujarati) keyword map so HINGLISH_MAP stays ASCII-only.
INDIC_MAP = {
    # Hindi (Devanagari)
    "कोल्ड": "cold", "ब्रू": "brew", "कॉफी": "coffee", "कॉफ़ी": "coffee",
    "घर": "home", "बनाते": "make brew", "बनाएं": "make brew", "बनाने": "make brew", "कैसे": "make",
    "दिन": "day", "दिनों": "day", "खुलने": "open", "फ्रिज": "refrigerated", "स्टोर": "store storage",
    "कैफीन": "caffeine", "ऑर्डर": "order", "डिलीवरी": "delivery", "डिस्काउंट": "offer code", "कूपन": "offer code",
    "कीमत": "price", "दाम": "price", "गर्भावस्था": "pregnancy doctor", "दिल": "heart doctor",
    # Gujarati
    "કોલ્ડ": "cold", "બ્રુ": "brew", "બ્રૂ": "brew", "કોફી": "coffee",
    "ઘરે": "home", "બનાવવું": "make brew", "બનાવવી": "make brew", "બનાવાય": "make brew",
    "દિવસ": "day", "ખોલ્યા": "open", "ફ્રિજ": "refrigerated", "સ્ટોર": "store storage",
    "કેફીન": "caffeine", "ઓર્ડર": "order", "ડિલિવરી": "delivery", "ડિસ્કાઉન્ટ": "offer code", "કુપન": "offer code",
    "કિંમત": "price", "ભાવ": "price", "ગર્ભાવસ્થા": "pregnancy doctor", "હૃદય": "heart doctor",
}

# If the question touches health, always put the health-safety entry in front of the model,
# even when BM25 would not rank it, so the "consult your doctor" rule is never missing.
MEDICAL_TERMS = re.compile(
    r"pregnan|garbh|heart|\bdil\b|blood\s+pressure|\bbp\b|diabet|medicin|medicat|dawai|dawa\b|"
    r"tablet|doctor|asthma|ulcer|breastfeed", re.I)

def stem(t):
    """Very small stemmer so day/days, open/opened/opening, make/making all match."""
    if len(t) > 4 and t.endswith("ing"):
        t = t[:-3]
    elif len(t) > 4 and t.endswith("ed"):
        t = t[:-2]
    elif len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
        t = t[:-1]
    if len(t) > 3 and t.endswith("e"):
        t = t[:-1]
    return t

def tokenize(text):
    return [stem(w) for w in re.findall(r"\w+", text.lower()) if w not in STOPWORDS]

def expand_query(question):
    """Tokenise a question and append English expansions for Hinglish and Indic words."""
    words = re.findall(r"\w+", question.lower())
    tokens = [stem(w) for w in words if w not in STOPWORDS]
    for w in words:
        for extra in HINGLISH_MAP.get(w, "").split():
            tokens.append(stem(extra))
    # Combining marks in Devanagari/Gujarati split on \w+, so look up full space-separated words too.
    for raw_w in re.findall(r"[^\s.,!?;:\"'()?!।]+", question.lower()):
        for extra in INDIC_MAP.get(raw_w, "").split():
            tokens.append(stem(extra))
    return tokens

# ------------------------------------------------------------------ knowledge base
def load_entries():
    """Parse kb/*.md ('id:', 'topic:', 'text:' lines). 'raw' keeps the original file text."""
    entries = []
    for path in sorted(KB_DIR.glob("*")):
        raw = path.read_text(encoding="utf-8").strip()
        fields, current = {}, None
        for line in raw.splitlines():
            m = re.match(r"^(id|topic|text):\s*(.*)$", line)
            if m:
                current = m.group(1)
                fields[current] = m.group(2)
            elif current:
                fields[current] += " " + line.strip()
        entries.append({"id": fields["id"], "topic": fields["topic"],
                        "text": fields["text"], "raw": raw})
    return entries

@lru_cache(maxsize=1)
def _index():
    entries = load_entries()
    bm25 = BM25Okapi([tokenize(e["topic"] + " " + e["text"]) for e in entries])
    return entries, bm25

def retrieve(question, k=TOP_K):
    """Top-k KB entries by BM25 score (score 0 dropped, so off-topic -> empty list).
    Health questions always include the health-safety entry first."""
    entries, bm25 = _index()
    scores = bm25.get_scores(expand_query(question))
    ranked = sorted(zip(scores, entries), key=lambda p: -p[0])
    hits = [e for s, e in ranked[:k] if s > 0]
    if MEDICAL_TERMS.search(question):
        safety = next((e for e in entries if e["topic"] == "health-safety"), None)
        if safety and safety not in hits:
            hits = [safety] + hits[:k - 1]
    return hits

# ------------------------------------------------------------------ order-status shortcut
# Fires ONLY when the customer asks about THEIR OWN existing order (where is it / not arrived /
# track it / an order ID). General questions ("how long does delivery take?", "how does tracking
# work?", "can I cancel an order?") must go through retrieval and the LLM.
ORDER_ID = re.compile(r"\bdb\d{4,6}\b", re.I)
TRACKING_WORDS = re.compile(
    r"status|where|track|arriv|deliver|reach|receiv|shipped|kahan|kab|late|update|nahi|mila|aaya|pahunch",
    re.I)
THING = r"(?:order|parcel|package|delivery|shipment)"
ORDER_STATUS_PATTERNS = [re.compile(p, re.I) for p in [
    rf"\bwhere(?:'s|\s+is|\s+are)?\s+my\s+(?:{THING}|coffee)\b",
    rf"\b(?:my|the)\s+order\s+status\b",
    rf"\bstatus\s+of\s+my\s+{THING}\b",
    rf"\btrack\s+my\s+{THING}\b",
    r"\bawb\b.{0,12}\b[a-z]{0,3}\d{5,}\b",
    rf"\b(?:my|the)\s+{THING}\b.{{0,40}}\b(?:not|hasn'?t|haven'?t|never|yet\s+to)\b.{{0,20}}"
    r"\b(?:arrive[d]?|reach(?:ed)?|receive[d]?|deliver(?:ed)?|come|came)\b",
    rf"\b(?:haven'?t|have\s+not|not|never|didn'?t|did\s+not)\s+(?:receive[d]?|got|get|gotten)\s+my\s+(?:{THING}|coffee)\b",
    # Hinglish
    r"\b(?:mera|meri|mere)\s+(?:order|parcel|package)\s+(?:kahan|kab|nahi)\b",
    r"\border\s+kahan\b",
    r"\border\b.{0,30}\bnahi\s+(?:aaya|mila|pahuncha)\b",
]]

ORDER_STATUS_REPLY = ("Sorry for the wait! I can't see live order details here, so I'll hand this over "
                      "to our support team. Please share your order number and they will check the "
                      "status for you.")

def is_order_status(question):
    q = question.replace("’", "'").strip()
    if ORDER_ID.search(q):
        leftover = ORDER_ID.sub("", q)
        if not re.search(r"\w", leftover) or TRACKING_WORDS.search(leftover):
            return True
    return any(p.search(q) for p in ORDER_STATUS_PATTERNS)

# ------------------------------------------------------------------ greeting shortcut
GREETING_PATTERN = re.compile(
    r"^\s*(?:"
    r"hi+|hello+|hey+|hlo|helo|"
    r"good\s+(?:morning|afternoon|evening)|"
    r"namaste|namaskar|kaise\s+ho(?:\s+aap)?|"
    r"(?:hi+|hello+|hey+|namaste)\s+(?:brew\s*buddy|there|daily\s*brew)"
    r")(?:\s*[!.,?]+\s*|\s*)$",
    re.I,
)

GREETING_REPLY = (
    "Hello! I'm **Brew Buddy**, your Daily Brew coffee assistant. "
    "Ask me anything about brewing cold brew, storage, caffeine, discounts, or checking your order "
    "(in English or Hinglish)!"
)


def is_greeting(question):
    return bool(GREETING_PATTERN.match(question.strip()))


# ------------------------------------------------------------------ main entry point
def build_prompt(hits):
    if hits:
        kb = "\n\n".join(e["raw"] for e in hits)
    else:
        kb = (
            "(no relevant entries found) This question appears outside Daily Brew's coffee knowledge base. "
            "Politely clarify that you can help with Daily Brew products, brewing, storage, offers, or orders, "
            "and ask how you can help with Daily Brew instead of escalating unrelated topics to support."
        )
    return BREWBUDDY_PROMPT.format(kb=kb)


def answer(question):
    start = time.time()
    if is_greeting(question):
        return {"question": question, "answer": GREETING_REPLY,
                "input_tokens": 0, "output_tokens": 0,
                "latency_s": round(time.time() - start, 2),
                "route": "greeting-shortcut", "retrieved": []}
    if is_order_status(question):
        return {"question": question, "answer": ORDER_STATUS_REPLY,
                "input_tokens": 0, "output_tokens": 0,
                "latency_s": round(time.time() - start, 2),
                "route": "order-status-shortcut", "retrieved": []}
    hits = retrieve(question)
    text, tok_in, tok_out = call_llm(build_prompt(hits), question)
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2),   # includes retrieval time
            "route": "retrieval", "retrieved": [e["id"] for e in hits]}

if __name__ == "__main__":
    r = answer(" ".join(sys.argv[1:]) or "How do I make cold brew at home?")
    print(f"[{r['route']}] retrieved={r['retrieved']} tokens={r['input_tokens']}/{r['output_tokens']}")
    print(r["answer"])
