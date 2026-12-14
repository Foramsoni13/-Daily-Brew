This document specifies the data-driven storefront architecture, offer banner date logic, manual testing plan, and release-safety notes for Part A.

Back to [Architecture Overview](00-overview.md).

## Components and Responsibilities

| Component | Responsibility |
| :--- | :--- |
| `storefront/index.html` | Empty semantic template shell containing structural containers only; zero hardcoded product copy or offer text. |
| `storefront/styles.css` | Mobile-first stylesheet designed for a 375px baseline viewport and scaled cleanly for desktop widths. |
| `storefront/app.js` | Validates the `?product=` query parameter, fetches the product JSON and `offer.json`, populates DOM nodes safely as text, and controls banner visibility by date. |
| `storefront/data/<product>.json` | Product data files (`classic-cold-brew.json`, `hazelnut-cold-brew.json`) containing all copy, pricing, benefits, ingredients, serving instructions, FAQs, and reviews. |
| `storefront/data/offer.json` | Promotional banner configuration with banner message, promo code, start date, and end date. |

All `storefront/` files currently exist as placeholder skeleton files awaiting implementation.

## Data Flow

```text
Browser opens /?product=<slug>
      │
      ▼
index.html loads styles.css and app.js
      │
      ▼
app.js validates <slug> against strict pattern (defaults to classic-cold-brew if omitted)
      │
      ├──► fetch data/<slug>.json
      │         ├── found ──► compute discount from price & MRP ──► render all sections as text
      │         └── missing/invalid ──► render clear "product not found" state
      │
      └──► fetch data/offer.json
                └── determine current date (IST, or ?today=YYYY-MM-DD on localhost/127.0.0.1 only)
                          ├── start <= date <= end ──► show offer banner
                          └── outside range / fetch fails ──► keep offer banner hidden
```

## Product Content Requirements

- **Primary Product (`classic-cold-brew.json`):**
  - Name: "Daily Brew Classic Cold Brew, 200 ml x 6 pack"
  - Selling price: 540 INR; MRP: 600 INR (discount percentage/savings calculated dynamically from price and MRP, not hardcoded).
  - Sections rendered: 3 benefits, ingredients list, how-to-serve steps, 4 FAQs, and customer reviews.
- **Secondary Product (`hazelnut-cold-brew.json`):**
  - Uses a complete second product dataset loaded through the exact same `index.html` and `app.js` logic to prove template reusability without HTML or JS edits.

## Offer Banner Rules

- **Data Source:** Driven solely by `storefront/data/offer.json` (banner text, promo code, `startDate`, `endDate`).
- **Date Evaluation:** Both start and end dates are inclusive and evaluated against India Standard Time (IST, UTC+05:30).
- **Visibility:** Visible only when the evaluated date falls within `[startDate, endDate]`; hidden outside that range or if `offer.json` cannot be loaded.
- **Testing Override (`?today=YYYY-MM-DD`):** Honored strictly for local testing when `window.location.hostname` is `localhost` or `127.0.0.1`. On any other host, the override parameter is ignored and the real current date is always used.

## Local Viewing Note

Because browsers block `fetch()` requests to local JSON files over the `file://` protocol due to CORS restrictions, the storefront must be served via Python's built-in static file server (`python -m http.server`) run from inside `storefront/`.

## Manual Test Matrix

| Check | Condition / Input | Expected Outcome |
| :--- | :--- | :--- |
| Live date check | Open default URL with no `?today=` param | Evaluates against real current IST date; banner matches `offer.json` range |
| Before offer start | `localhost` with `?today=` set 1 day before start | Offer banner stays hidden |
| On start boundary | `localhost` with `?today=` equal to start date | Offer banner is visible (inclusive) |
| Inside range | `localhost` with `?today=` inside range | Offer banner is visible with text and promo code |
| On end boundary | `localhost` with `?today=` equal to end date | Offer banner is visible (inclusive) |
| After offer end | `localhost` with `?today=` set 1 day after end | Offer banner stays hidden |
| Primary product | `/?product=classic-cold-brew` | Renders Classic Cold Brew (540 INR, MRP 600 INR, 3 benefits, ingredients, serve steps, 4 FAQs, reviews) |
| Template reuse | `/?product=hazelnut-cold-brew` | Renders Hazelnut Cold Brew with identical template code |
| Invalid / missing slug | `/?product=nonexistent` or `/?product=../secret` | Rejects unsafe/missing slug and displays safe error state |
| Mobile viewport | Browser device mode or real phone at 375px width | Single-column readable layout, no horizontal overflow |
| Desktop viewport | Wide browser window (e.g., 1280px+) | Centered, balanced layout scaled from mobile-first base |

## Bonus: Release-Safety Notes

- **Preview Before Publish:** Verify new product JSON and `offer.json` changes in a local or staging preview before pushing to production.
- **Boundary Testing:** Always validate `offer.json` with `?today=` on `localhost` for day-before, start-day, end-day, and day-after cases, checking IST date boundaries.
- **Server-Side Offer Enforcement:** Hiding the banner in the browser is a UI display control only; promo codes on a live D2C storefront must still be validated server-side at checkout.
- **Rollback Plan:** Because product and offer state live in standalone JSON files with no build step, rolling back a broken promotion or SKU update only requires reverting the affected file in `storefront/data/`.
