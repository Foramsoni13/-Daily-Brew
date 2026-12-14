# Daily Brew – Cold Brew Coffee Website

Daily Brew is a coffee website built around cold brew products. It includes an online storefront, customer accounts/orders, and an AI-powered assistant called **Brew Buddy**.

The main idea behind this project is to provide customers with a simple way to explore cold brew coffee products, place orders, and get answers to their coffee-related questions through a chatbot.

---

## Main Features

1. **Homepage**
   - Clean, coffee-themed Cream (`#F5EBDD`) and Mocha Brown (`#704832`) design.
   - Featured cold brew products loaded from backend data.
   - Promotional offer banner and coffee craft storytelling sections.
2. **Storefront & Product Pages**
   - Browse cold brew products and view full product details (benefits, ingredients, serving steps, FAQs, real customer reviews).
   - Product image gallery with 4 clickable thumbnails.
   - Shopping cart, customer sign in / registration, checkout, and order history backed by SQLite (`daily_brew.db`).
   - Standalone static Part A storefront inside `storefront/`.
3. **Brew Buddy – AI Chatbot**
   - Answers English, Hinglish, Hindi, and Gujarati coffee questions using BM25 retrieval (`kb/kb-001.md`–`kb/kb-020.md`) + live store catalog/offer context.
   - Uses zero-LLM shortcuts for standalone greetings and customer order-status handovers.
   - Uses `openai/gpt-oss-120b` via Groq (`temperature=0`, `max_tokens=400`).
4. **Offers and About Sections**
   - Displays date-validated promotional offers (`BREW15` in India Standard Time).
   - Explains Daily Brew's 16-hour cold extraction craft.

---

## Technologies Used

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python (stdlib `http.server` in `chat_server.py`)
- **AI Model:** `openai/gpt-oss-120b` (via Groq API)
- **Retrieval:** `rank_bm25` (`BM25Okapi`)
- **Database:** SQLite (`daily_brew.db`)
- **Testing:** `pytest`
- **Version Control:** Git

---

## Project Structure

```text
daily-brew/
├── chat_ui/
│   ├── assets/
│   ├── index.html
│   ├── styles.css
│   └── app.js
│
├── storefront/
│   ├── assets/
│   ├── data/
│   ├── index.html
│   ├── styles.css
│   └── app.js
│
├── kb/                      # kb-001.md .. kb-020.md
├── eval/                    # questions.txt, expected.md, scores.json, results/
├── ai-logs/                 # Exported AI development logs
├── architecture/            # Architecture & security documentation
├── AGENTS.md
├── CLAUDE.md
├── AI_NOTES.md
├── baseline.py
├── brewbuddy.py
├── chat_server.py
├── evaluate.py
├── test_brewbuddy.py
├── test_chat_server.py
└── README.md
```

---

## How to Run the Project

You can run the application in less than 5 minutes once Python and dependencies are installed.

1. **Open the project**
   ```zsh
   cd /Users/foram/Desktop/daily-brew
   ```
2. **Create/activate the virtual environment & configure `.env`**
   ```zsh
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```
   Add your real `GROQ_API_KEY` to `.env` (never commit `.env`).
3. **Start the server**
   ```zsh
   python chat_server.py
   ```
4. **Open the website**
   - Unified Daily Brew application: `http://127.0.0.1:8000`
   - Standalone Part A storefront: `http://127.0.0.1:8000/storefront/` (or `python3 -m http.server 8001` inside `storefront/`)

---

## Part B Evaluation Results (15 Questions)

Run `python evaluate.py --pause 6` (or `python evaluate.py --report-only` to regenerate from saved outputs):

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
|---|---:|---:|---:|---:|---|
| Baseline | 1,112 | 160 | ₹68.88 | 0.73 | not scored yet |
| Mine (Brew Buddy) | 265 | 130 | ₹22.78 | 0.62 | not scored yet |

- **Reduction vs. baseline:** `-76%` input tokens, `-67%` estimated cost, `-15%` latency (`14/15` Brew Buddy questions called the LLM; Q5 used the `0`-token order-status shortcut).
- **Cost Formula:** `((avg_input_tokens × $0.59/M + avg_output_tokens × $0.79/M) ÷ 1,000,000) × 1,000 × 88.0 ₹/$` *(verify current Groq pricing at `https://groq.com/pricing`).*

---

## Bonus: Dubai Market Expansion & Part A Release Safety

- **Dubai Expansion (AED, English/Arabic):** Extract currency, prices, shipping SLAs, offers, and locale (`ltr`/`rtl`) into a single market configuration (e.g., `config/markets.json` keyed by `in` and `ae`), keeping shared storefront templates and core brewing KB entries without copy-pasting code.
- **Part A Release-Safety Notes:** Preview JSON changes locally, test `offer.json` date boundaries with `?today=YYYY-MM-DD` on `localhost`, enforce promo codes server-side at checkout, and roll back instantly by reverting JSON config.

---

## Testing Results

| Check | Result |
|---|---|
| Python automated tests (`pytest -q`) | **94 passed** |
| Chatbot JavaScript syntax (`node --check chat_ui/app.js`) | Passed |
| Storefront JavaScript syntax (`node --check storefront/app.js`) | Passed |
| Image asset availability & HTTP 200 responses | Verified |
| Live Chrome visual inspection | Pending (Chrome remote debugging disabled) |

Actual interactive browser visual inspection and responsive layout verification in Chrome remain pending until Chrome remote debugging is enabled or inspected manually.

---

## What I Would Improve Next

If I had one more week to work on this project, I would focus on:

1. **Complete browser testing:** Inspect every page in Chrome across desktop, tablet, and mobile (`375px`) viewports.
2. **Improve chatbot responses:** Tune BM25 thresholds and test more edge-case Hinglish/Indic customer queries.
3. **Improve product experience:** Add more product photography and expand the bean/instant coffee catalog.
4. **Security improvements:** Review rate limiting, password policy, and session expiration handling.
5. **Performance:** Add image compression/optimization and persistent caching.
6. **Deployment:** Deploy the application for public testing.

---

## My Experience

Building Daily Brew gave me practical experience working with frontend development, Python backend functionality, SQLite persistence, AI chatbot integration, and debugging.

I used AI development tools during the project to help write and improve code, and I checked the results, fixed issues, and made independent decisions based on what the project actually needed.
# -Daily-Brew
