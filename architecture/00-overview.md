This document provides the high-level architecture overview, project structure, module independence boundaries, configuration, and responsibility split for the Daily Brew assignment.

## Purpose and Scope

Daily Brew is a fictional D2C coffee brand take-home assignment consisting of two independent deliverables:

- **Part A (Storefront):** A reusable, data-driven mobile-first product page template with a date-driven promotional offer banner.
- **Part B (Brew Buddy):** A cost-optimized customer support assistant using Groq, an order-status shortcut, Hinglish keyword mapping, and BM25 retrieval, evaluated against the baseline starter implementation.
- **Part C:** Out of scope and excluded from this repository.

## Approved Project Structure

All files outside `architecture/` currently exist as empty or single-line placeholder skeleton files awaiting implementation. The `.env` file is local-only, created by the candidate, and never committed (excluded via `.gitignore`).

```text
daily-brew/
├── README.md                       # Run steps (<5 min), results table, cost formula, Dubai plan, release-safety notes
├── CLAUDE.md                       # AI tool context: repo structure, conventions, commands, constraints
├── AI_NOTES.md                     # Written last: 3 real AI mistakes caught/fixed + decision to drop Flask/widget
├── .env.example                    # Placeholder config for GROQ_API_KEY, GROQ_MODEL, pricing, and USD_TO_INR
├── .gitignore                      # Excludes .env, Python/pytest caches, and stray root-level result files
├── requirements.txt                # Python dependencies: groq, rank_bm25, python-dotenv, pytest
├── ai-logs/                        # Candidate-exported and scrubbed raw AI session transcripts
│
├── architecture/                   # Finalized project architecture documentation (Markdown only)
│   ├── 00-overview.md              # Overview, structure, independence boundary, config, responsibility split
│   ├── part-a-storefront.md        # Storefront components, data flow, offer banner rules, manual test matrix
│   ├── part-b-brewbuddy.md         # Brew Buddy pipeline, Groq integration, BM25, order-status shortcut
│   ├── evaluation-and-testing.md   # 15-question eval workflow, cost formula, caveats, offline pytest plan
│   ├── security.md                 # Risk and mitigation register across Part A, Part B, and secrets
│   └── decisions.md                # Architecture decision log and AI_NOTES.md policy
│
├── baseline.py                     # Starter code with Groq/.env added; sends full KB; owns call_llm
├── brewbuddy.py                    # Improved assistant: shortcut, Hinglish map, BM25 top 3, own prompt, shared call_llm
├── evaluate.py                     # Runs both versions on 15 questions, saves JSONs, prints table, writes review.md
├── test_brewbuddy.py               # Offline pytest suite (no API calls) for retrieval, Hinglish, and shortcut
├── kb/
│   └── kb-001.md ... kb-020.md     # 20 Markdown KB entries (001-005 given, 006-020 authored for Daily Brew)
├── eval/
│   ├── questions.txt               # 15 evaluation questions (medical, off-topic, angry, Hinglish, unanswerable, normal)
│   ├── expected.md                 # One line per question describing expected answer elements
│   ├── scores.json                 # Candidate hand-scored "good" question numbers for each version
│   └── results/
│       ├── results_baseline.json   # Saved output of baseline.py from evaluate.py
│       ├── results_brewbuddy.json  # Saved output of brewbuddy.py from evaluate.py
│       └── review.md               # Side-by-side answers and expected criteria for hand scoring
│
└── storefront/
    ├── index.html                  # Empty product page HTML template shell (no hardcoded product content)
    ├── styles.css                  # Mobile-first stylesheet designed at 375px width
    ├── app.js                      # Reads ?product= slug, fetches product + offer JSON, renders page and banner
    └── data/
        ├── classic-cold-brew.json  # Classic Cold Brew 200 ml x 6 pack (price 540, MRP 600)
        ├── hazelnut-cold-brew.json # Second product dataset proving template reusability
        └── offer.json              # Promotional banner text, code, start date, and end date
```

## Independence of Part A and Part B

Part A and Part B do not import, read, or invoke each other. No backend server and no chat widget connect them.

| Dimension | Part A (Storefront) | Part B (Brew Buddy) |
| :--- | :--- | :--- |
| Location | `storefront/` only | Root `.py` files, `kb/`, `eval/` |
| Languages / Formats | HTML, CSS, JavaScript, JSON | Python, Markdown, JSON, plain text |
| How It Runs | Static server (`python -m http.server`) inside `storefront/` | CLI (`pytest`, `python evaluate.py`) |
| External Services | None (optional Google Fonts link) | Groq API |
| Secrets Required | None | `GROQ_API_KEY` in local `.env` |
| Shared With Other Part | Nothing | Nothing (only repo-level docs and `.gitignore`) |

## Dependencies and Environment Configuration

### Runtime and Packages (Part B)
- **Python:** 3.10+
- **Dependencies (`requirements.txt`):** `groq`, `rank_bm25`, `python-dotenv`, `pytest`
- **Part A Dependencies:** Zero build tools, frameworks, or runtime packages.

### Environment Variables (`.env` / `.env.example`)
- `GROQ_API_KEY`: Secret Groq API key (stored only in local `.env`, never committed).
- `GROQ_MODEL`: Exact Groq model identifier shared by both `baseline.py` and `brewbuddy.py`.
- `PRICE_IN_USD_PER_M`: Input token price per 1,000,000 tokens in USD.
- `PRICE_OUT_USD_PER_M`: Output token price per 1,000,000 tokens in USD.
- `USD_TO_INR`: Exchange rate used to convert estimated cost per 1,000 questions into INR.

## Responsibility Split

| Task | AI Assistant | Candidate |
| :--- | :--- | :--- |
| Implement Part A and Part B code and tests | Yes | Reviews |
| Run offline unit tests (`pytest`) | Yes | Can re-run locally |
| Provide Groq API key in local `.env` | No | Yes |
| Verify Groq model token prices against Groq pricing page | No | Yes |
| Run `evaluate.py` against live Groq API | No | Yes |
| Hand-score answers in `eval/scores.json` using `review.md` | No | Yes |
| Inspect storefront visually on a real 375px viewport | No | Yes |
| Export and scrub session transcripts into `ai-logs/` | No | Yes |
| Record the 5-minute walkthrough video | No | Yes |

## Architecture Documentation Index

- [Part A: Storefront Architecture](part-a-storefront.md)
- [Part B: Brew Buddy Architecture](part-b-brewbuddy.md)
- [Evaluation and Testing](evaluation-and-testing.md)
- [Security and Risk Register](security.md)
- [Architecture Decisions Log](decisions.md)
