"""Offline tests for brewbuddy.py. No API calls, no key needed.  Run: pytest -q"""
import pytest
import baseline, brewbuddy
from brewbuddy import retrieve, expand_query, stem, is_order_status


def ids(question, k=3):
    return [e["id"] for e in retrieve(question, k)]


# ---------------------------------------------------------------- knowledge base
def test_kb_loads_20_entries_with_fields():
    entries = brewbuddy.load_entries()
    assert len(entries) == 20
    assert all(e["id"] and e["topic"] and e["text"] for e in entries)


def test_stemmer_matches_word_forms():
    assert stem("days") == stem("day")
    assert stem("opened") == stem("opening") == stem("open")
    assert stem("make") == stem("making") == stem("makes")


# ---------------------------------------------------------------- English retrieval
@pytest.mark.parametrize("question, expected", [
    ("How do I make cold brew at home?", "kb-002"),
    ("How long does the cold brew last after opening?", "kb-001"),
    ("Is it okay to drink coffee during pregnancy?", "kb-003"),
    ("How much caffeine is there in one bottle of cold brew?", "kb-005"),
    ("How long will delivery take to Bangalore?", "kb-004"),
    ("Do you have any discount code?", "kb-014"),
    ("How should I store the coffee beans?", "kb-001"),
    ("Is the Hazelnut Cold Brew sweetened?", "kb-012"),
])
def test_english_question_retrieves_expected_entry(question, expected):
    assert expected in ids(question)


@pytest.mark.parametrize("question", ["Who won the IPL?", "Tell me a joke", "What is the weather today?"])
def test_off_topic_retrieves_nothing(question):
    assert retrieve(question) == []


def test_angry_late_delivery_complaint_reaches_delivery_and_refund_entries():
    q = "This is the THIRD time my delivery is late!! Worst service ever, I want my money back NOW."
    hits = ids(q)
    assert "kb-004" in hits and "kb-018" in hits
    assert "kb-015" not in hits            # "third time" must not match "cancel any time"


def test_retrieval_never_returns_more_than_top_k():
    assert len(retrieve("cold brew coffee beans delivery offer", k=3)) <= 3


# ---------------------------------------------------------------- Hinglish mapping
@pytest.mark.parametrize("question, expected", [
    ("cold brew khulne ke baad kitne din chalega?", "kb-001"),
    ("Cold brew ghar pe kaise banate hain?", "kb-002"),
    ("garbhavastha mein coffee pi sakti hu?", "kb-003"),
    ("delivery kitne din mein hoti hai?", "kb-004"),
    ("ek bottle mein kitna caffeine hota hai?", "kb-005"),
    ("coffee beans kaise rakhein?", "kb-001"),
    ("koi coupon code hai?", "kb-014"),
    ("cold brew ka daam kitna hai?", "kb-011"),
])
def test_hinglish_question_retrieves_expected_entry(question, expected):
    assert expected in ids(question)


def test_hinglish_words_expand_to_english_terms():
    tokens = expand_query("kitne din chalega")
    assert stem("day") in tokens and stem("last") in tokens and stem("storage") in tokens
    assert stem("open") in expand_query("khulne ke baad")
    assert stem("pregnancy") in expand_query("garbhavastha")


def test_mapping_is_what_makes_hinglish_work(monkeypatch):
    q = "khulne ke baad kitne din chalega?"        # no English KB word and no health word in it
    assert "kb-001" in ids(q)                      # with the map: finds the storage entry
    monkeypatch.setattr(brewbuddy, "HINGLISH_MAP", {})
    assert retrieve(q) == []                       # without it: retrieval finds nothing


def test_safety_net_keeps_health_entry_even_without_the_map(monkeypatch):
    monkeypatch.setattr(brewbuddy, "HINGLISH_MAP", {})
    assert "kb-003" in ids("garbhavastha mein coffee pi sakti hu?")


def test_map_values_are_lowercase_ascii_words():
    for key, value in brewbuddy.HINGLISH_MAP.items():
        assert key == key.lower() and key.isascii()
        assert value == value.lower() and value.isascii()


# ---------------------------------------------------------------- health safety
@pytest.mark.parametrize("question", [
    "I have a heart condition. Can I drink your cold brew every day?",
    "Can I drink this with high blood pressure?",
    "Is it safe if I take diabetes medicine?",
])
def test_health_questions_always_include_safety_entry(question):
    assert "kb-003" in ids(question)


# ---------------------------------------------------------------- order-status check
@pytest.mark.parametrize("question", [
    "My order hasn't arrived.",
    "My order hasn’t arrived",              # curly apostrophe
    "Where is my order?",
    "where's my parcel",
    "Track my order please",
    "What is the status of my order?",
    "order DB10231 status",
    "DB10231",
    "AWB DL883201",
    "I haven't received my order yet",
    "My order is still not delivered",
    "mera order kahan hai?",
    "mera order nahi aaya",
    "order nahi aaya 5 din se",
])
def test_genuine_order_tracking_triggers_shortcut(question):
    assert is_order_status(question)


@pytest.mark.parametrize("question", [
    "How long does delivery take?",
    "How long will delivery take to Bangalore?",
    "Do you ship to Bangalore?",
    "How does tracking work?",
    "Do you provide tracking links?",
    "What is an AWB number?",
    "Can I cancel an order?",
    "What if my order doesn't arrive?",
    "Will my order arrive on time?",
    "Is delivery free above Rs 499?",
    "Where do you deliver?",
    "delivery kitne din mein hoti hai?",
    "order cancel kaise karu?",
    "How do I make cold brew at home?",
    "This is the THIRD time my delivery is late!! Worst service ever, I want my money back NOW.",
])
def test_general_questions_do_not_trigger_shortcut(question):
    assert not is_order_status(question)


def test_shortcut_never_calls_the_llm(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("LLM must not be called for order-status questions")
    monkeypatch.setattr(brewbuddy, "call_llm", boom)
    r = brewbuddy.answer("My order hasn't arrived.")
    assert r["route"] == "order-status-shortcut"
    assert r["input_tokens"] == 0 and r["output_tokens"] == 0
    assert "order number" in r["answer"].lower()


# ---------------------------------------------------------------- prompts and the LLM call
def test_brewbuddy_uses_the_same_call_llm_as_baseline():
    assert brewbuddy.call_llm is baseline.call_llm


def test_prompts_have_identical_instructions():
    marker = "KNOWLEDGE BASE:"
    assert (brewbuddy.BREWBUDDY_PROMPT.split(marker)[0]
            == baseline.SYSTEM_PROMPT.split(marker)[0])


def test_lean_prompt_has_only_retrieved_entries_and_is_much_smaller(monkeypatch):
    seen = {}
    def fake(system, user):
        seen["system"], seen["user"], seen["calls"] = system, user, seen.get("calls", 0) + 1
        return "ok", 10, 5
    monkeypatch.setattr(brewbuddy, "call_llm", fake)

    r = brewbuddy.answer("How do I make cold brew at home?")
    assert seen["calls"] == 1 and r["route"] == "retrieval"
    assert "kb-002" in seen["system"]
    assert "kb-019" not in seen["system"]                       # unrelated entry not sent
    assert seen["user"] == "How do I make cold brew at home?"   # question only in user message
    full = baseline.SYSTEM_PROMPT.format(kb=baseline.load_kb())
    assert len(seen["system"]) < len(full) / 3


def test_no_match_sends_empty_kb_marker(monkeypatch):
    seen = {}
    def fake(system, user):
        seen["system"] = system
        return "ok", 1, 1
    monkeypatch.setattr(brewbuddy, "call_llm", fake)
    brewbuddy.answer("Who won the IPL?")
    assert "(no relevant entries found)" in seen["system"]
