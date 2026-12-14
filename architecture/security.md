This document summarizes the security, safety, privacy, and cost-control risks and mitigations across Part A, Part B, and repository hygiene.

Back to [Architecture Overview](00-overview.md).

## Risk and Mitigation Register

| Area | Risk | Mitigation |
| :--- | :--- | :--- |
| API Credentials | Leaking `GROQ_API_KEY` in source code, logs, or git history | Store `GROQ_API_KEY` only in local `.env` (git-ignored via `.gitignore`); commit only placeholders in `.env.example`; never print or log the key. |
| AI Session Logs | Raw transcripts in `ai-logs/` containing API keys or personal details | Candidate scrubs `ai-logs/` transcripts manually before committing to GitHub. |
| Prompt Injection | Customer input overriding assistant instructions | Pass customer questions strictly in the `user` message, never inside the `system` prompt; treat `kb/` as trusted local content. |
| Medical Safety | Assistant giving unsafe health or medical advice (e.g., pregnancy, blood pressure) | Both prompts explicitly forbid medical advice and instruct the assistant to recommend consulting a doctor; covered by 2 medical questions in `eval/questions.txt`. |
| Order Shortcut Safety | Shortcut exposing or fabricating customer order data | Shortcut returns a static handover message asking for the order ID and never queries or stores any order database. |
| Storefront XSS | Malicious or malformed HTML inside product/offer JSON executing in the browser | `storefront/app.js` inserts all JSON fields via text assignment (`textContent`) rather than raw HTML (`innerHTML`). |
| Path Traversal (`?product=`) | Crafted `?product=` value fetching unintended paths | `app.js` validates the `?product=` slug against a strict allowlist pattern (letters, digits, and hyphens only) before constructing the `data/<slug>.json` fetch path. |
| Date Spoofing (`?today=`) | End users changing `?today=` in the URL to reveal expired/future banners | `?today=YYYY-MM-DD` override is honored only on `localhost` and `127.0.0.1` and ignored on all other hosts. |
| Offer Code Abuse | Hiding the banner client-side does not prevent users from applying a known promo code | Documented in `README.md` release-safety notes: the client banner is display-only; real offer codes must be validated server-side at checkout. |
| Third-Party Requests | Optional Google Fonts link leaking visitor requests to a third party or failing offline | Page remains fully functional using system font fallbacks if Google Fonts is blocked or removed. |
| API Spend Control | Runaway token spend during evaluation | Full 15-question evaluation runs ~30 API calls total (`max_tokens=400`), keeping total spend far below the 200 INR limit. |
