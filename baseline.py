# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob, time, json
# --- added for Groq integration (the only change to the starter code) ---
import os
from dotenv import load_dotenv
load_dotenv()  # reads GROQ_API_KEY / GROQ_MODEL from .env, never from code
# ------------------------------------------------------------------------

def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        text += open(path, encoding="utf-8").read() + "\n"
    return text

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.
KNOWLEDGE BASE:
{kb}
"""

# --- Groq integration: replaces the NotImplementedError stub -------------
MODEL = os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b"
_client = None

def call_llm(system, user):
    """Plug in your provider here (Claude, OpenAI, Gemini, Groq...).
    Must return: (answer_text, input_tokens, output_tokens).
    Most provider responses include token usage; use those numbers."""
    # Groq implementation. Token counts come from the API's own usage field.
    global _client
    if _client is None:
        from groq import Groq  # imported lazily so tests can run without the SDK
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError("GROQ_API_KEY is not set. Copy .env.example to .env and add your key.")
        _client = Groq(api_key=key, max_retries=5, timeout=30.0)  # SDK backs off on 429 rate limits
    resp = _client.chat.completions.create(
        model=MODEL,
        temperature=0,      # same settings for baseline and brewbuddy
        max_tokens=400,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
    )
    return (resp.choices[0].message.content,
            resp.usage.prompt_tokens, resp.usage.completion_tokens)
# -------------------------------------------------------------------------

def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {"question": question, "answer": text,
            "input_tokens": tok_in, "output_tokens": tok_out,
            "latency_s": round(time.time() - start, 2)}

if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8")
                 if q.strip()]
    results = [answer(q) for q in questions]
    json.dump(results, open("results_baseline.json", "w"), indent=2,
              ensure_ascii=False)
    print("done:", len(results), "questions")
