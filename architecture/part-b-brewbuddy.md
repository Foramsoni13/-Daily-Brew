This document defines the Part B Brew Buddy pipeline, shared Groq integration, prompt isolation, BM25 retrieval with Hinglish expansion, and order-status shortcut rules.

Back to [Architecture Overview](00-overview.md).

## Components and Responsibilities

| Component | Responsibility |
| :--- | :--- |
| `kb/` (`kb-001.md` .. `kb-020.md`) | Single source of factual knowledge: 5 assignment-provided entries (`kb-001`..`005`) plus 15 authored entries (`kb-006`..`020`) covering brewing, storage, caffeine, products, offers, and orders. |
| `baseline.py` | Original starter code with logic unchanged; adds Groq imports, `.env` loading, and the `call_llm` function. Sends the entire KB in its own prompt on every question. |
| `brewbuddy.py` | Improved assistant with its own lean prompt. Runs order-status shortcut first, then Hinglish query expansion, BM25 top-3 retrieval, and calls `call_llm` imported from `baseline.py`. |
| `evaluate.py` | Runs both `baseline.py` and `brewbuddy.py` across the 15 questions in `eval/questions.txt`, records token usage and latency, computes INR cost, saves result JSONs, and writes `eval/results/review.md`. |
| `test_brewbuddy.py` | Offline `pytest` test suite (no Groq API calls) verifying retrieval, Hinglish mapping, off-topic zero-match behavior, order-status positives/negatives, shortcut zero-LLM guarantee, and prompt size reduction. |

## Data Flow (Improved Version)

```text
Customer question
      │
      ▼
[1] Order-status check (user's own existing order?)
      ├── yes ──► Fixed handover reply (0 tokens, no LLM call, route = "shortcut")
      └── no
            │
            ▼
[2] Hinglish keyword map (expands query with mapped English KB terms)
            │
            ▼
[3] BM25 search over kb-001..kb-020 ──► Top 3 entries (drop score <= 0)
            │
            ▼
[4] Lean prompt (identical instructions + retrieved entries only, or "none found" note)
            │
            ▼
[5] call_llm (imported from baseline.py -> Groq API)
            │
            ▼
Result: answer, input_tokens, output_tokens, latency, route, retrieved KB IDs
```

## Groq Integration

- **Single Home for `call_llm`:** `call_llm(system, user)` lives exclusively in `baseline.py` and is imported by `brewbuddy.py` so both versions share the exact same client behavior and settings.
- **Return Contract:** Returns `(text, input_tokens, output_tokens)` using the token usage counts returned directly by the Groq API response (never character/word estimates).
- **Shared Model Parameters:** Both versions use the same model configured via `GROQ_MODEL` in `.env`, with `temperature=0` and `max_tokens=400`.
- **Key Loading and Retries:** Reads `GROQ_API_KEY` from the environment (loaded via `python-dotenv`); fails with a clear error message if missing; relies on the Groq SDK's built-in retry handling for transient HTTP 429 rate limits.

## Baseline Preservation Rule

`baseline.py` must preserve the original assignment starter code and logic unchanged. The only permitted edits are:
1. Adding the `groq` and `python-dotenv` imports.
2. Loading `.env` configuration.
3. Implementing the body of `call_llm`.

## Prompt Design

- Both `baseline.py` and `brewbuddy.py` maintain **separate** prompt templates containing **identical behavioral instructions** (answer strictly from the KB, say when unsure and offer support handover, never give medical advice).
- Only the injected KB context differs: `baseline.py` inserts all 20 KB entries; `brewbuddy.py` inserts only the top-3 BM25 entries (or states that no relevant KB entries were found when BM25 returns empty).
- Separating the prompts while keeping instructions identical ensures any token and cost reduction comes purely from context filtering and the shortcut, not from altered assistant instructions.

## BM25 Retrieval and Hinglish Mapping

- **Indexing:** Built once per run over each KB entry's topic and body text (`kb-001.md` through `kb-020.md`).
- **Preprocessing:** Lowercasing, removal of English and Hinglish stopwords, and light stemming (e.g., singular/plural and common verb endings such as `day`/`days`, `open`/`opened`/`opening`).
- **Hinglish Keyword Map:** Applied to the incoming query only (not KB documents), appending/mapping Romanized Hinglish terms to English KB vocabulary (e.g., `din` -> `day`, `khulne` -> `open`, `banate` -> `make`, `brew`, `garbhavastha` -> `pregnancy`).
- **Filtering:** Returns at most the top 3 scoring entries, dropping any entry with a score of `0` (or `<= 0`). Off-topic queries such as IPL cricket scores retrieve zero entries.
- **Rationale:** BM25 requires zero embedding API calls, incurs zero retrieval cost, is deterministic and explainable, and can be unit-tested offline.
- **Known Limitations:** Exact-term dependency means unmapped Hinglish vocabulary will miss relevant entries, and Devanagari script input is not supported. Both limitations will be documented in `README.md`.

## Order-Status Shortcut

The shortcut prevents unnecessary LLM calls on tracking requests about a customer's own existing order while keeping general policy/delivery questions on the retrieval + LLM path.

- **Fixed Reply:** Apologizes, states that live order tracking details are not visible in the assistant, and asks the customer for their order ID to hand over to support (consistent with `kb-004`). Returns 0 input tokens and 0 output tokens without calling `call_llm`.

| Triggers Shortcut (No LLM) | Passes to BM25 + LLM |
| :--- | :--- |
| "My order hasn't arrived." | "How long does delivery take?" |
| "Where is my order?" | "Do you ship to Bangalore?" |
| "Track my order" or message containing an order ID (e.g., `DB10231`) | "How does tracking work?" |
| "mera order kahan hai" | "delivery kitne din mein hoti hai?" |
| "order nahi aaya" | "Can I cancel an order?" |
| | Angry complaint without a specific missing order (needs empathetic LLM reply) |

## To Change at Implementation

Currently in this workspace, `baseline.py`, `brewbuddy.py`, `evaluate.py`, `test_brewbuddy.py`, and `kb/kb-001.md`..`kb-020.md` are placeholder skeleton files with no application logic yet. When implementing Part B from the finalized architecture:

1. **Separate prompt in `brewbuddy.py`:** Ensure `brewbuddy.py` defines its own prompt template with identical instructions to `baseline.py` and a placeholder for retrieved entries only, rather than importing or reusing `baseline.py`'s full-KB `SYSTEM_PROMPT`.
2. **Tighten order-status matching in `brewbuddy.py`:** Do not use broad patterns (such as bare `track`, `kab aayega`, or `milega`) that would falsely intercept general questions like `"How does tracking work?"` or `"cold brew kab milega?"`. Restrict matching to user-specific order references and order IDs.
3. **Verify `baseline.py` against original starter code:** Diff `baseline.py` against the assignment's original starter script before running evaluation to confirm only Groq imports, `.env` loading, and `call_llm` were added.
