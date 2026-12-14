This document records the finalized architectural decisions, their rationale, rejected alternatives, and the AI documentation policy.

Back to [Architecture Overview](00-overview.md).

## Decision Log

| Decision | Reason | Alternatives Rejected |
| :--- | :--- | :--- |
| Keep Part A and Part B completely independent | Eliminates coupling, simplifies verification, and matches assignment scope without unnecessary plumbing | Connecting storefront to a local Python API or embedding a live chat widget |
| Drop Flask/FastAPI and the chat widget (Part B is Python CLI only) | Keeps Part B focused on retrieval, prompt efficiency, and Groq evaluation without web server boilerplate | Building a Flask/FastAPI server and browser chat UI |
| Use Groq for both `baseline.py` and `brewbuddy.py` | Ensures an apples-to-apples comparison on provider, latency, and token pricing | Mixing providers (e.g., OpenAI baseline vs. Groq improved) |
| Keep `call_llm` in `baseline.py` and import it into `brewbuddy.py` | Guarantees one client, one model (`GROQ_MODEL`), and identical call parameters without duplicating API logic | Separate `call_llm` implementations in each module or extracting a third helper module not in the approved tree |
| Fix `temperature=0` and `max_tokens=400` for both versions | Deterministic outputs and bounded generation costs across both systems | Varying temperature or token caps between baseline and improved |
| Keep separate prompt templates with identical instructions | Isolates context reduction (full KB vs. top-3 retrieved KB) as the only variable affecting quality and cost | Sharing `baseline.py`'s full-KB prompt or tuning `brewbuddy.py` instructions differently |
| Use BM25 retrieval plus an order-status shortcut | Zero embedding API cost, explainable scoring, offline testability, and zero tokens on tracking requests | Embedding-based vector search; semantic response caching and tiered model routing are deferred as future work |
| Add a Hinglish keyword expansion map to the query | Allows Romanized Hindi/Hinglish customer queries to match English KB entries in BM25 without translating the KB | Translating the entire KB into Hinglish or calling an LLM to rewrite queries |
| Build Part A with plain HTML, CSS, JavaScript, and JSON | Zero build step, zero framework overhead, easy template reuse via `?product=` JSON files | React/Vite SPA or server-side templating |
| Restrict `?today=YYYY-MM-DD` override to `localhost` and `127.0.0.1` | Enables deterministic manual testing of banner date boundaries while preventing production visitors from faking dates | Global `?today=` override or editing `offer.json` repeatedly during tests |
| Never fabricate AI mistakes, benchmarks, scores, or results | Preserves engineering integrity and matches observed tool/evaluation outputs strictly | Pre-filling `AI_NOTES.md` or `README.md` metrics before running `evaluate.py` and testing |

## `AI_NOTES.md` Policy

`AI_NOTES.md` will be written **last**, after implementation, offline `pytest` verification, storefront checks, and live `evaluate.py` runs are complete. It will contain only genuine mistakes actually caught and fixed during development and testing, plus the candidate's explicit architectural decision against the AI's earlier suggestion (dropping Flask/FastAPI and the chat widget). No placeholder or invented entries are permitted.
