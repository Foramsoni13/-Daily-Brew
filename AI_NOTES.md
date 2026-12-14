# AI Development Notes

During the development of Daily Brew, I used AI tools to help with coding, design improvements, debugging, and testing.

AI was helpful, but not every suggestion worked perfectly. I checked the results and made changes whenever something was not working as expected.

---

## 1. Issues I Found and Fixed

### Issue 1: Product Images Were Not Displaying

AI initially suggested image paths (`/storefront/assets/...`) that worked in one part of the application but did not load cleanly in another.

- **How I found it:** Some image areas displayed `alt` text instead of the actual coffee photographs.
- **How I fixed it:** I copied the required images into `chat_ui/assets/`, updated the image paths to use relative `assets/...` paths, and regenerated matching high-resolution `4:3` wide-cap glass jar images for both Classic Cold Brew and Hazelnut Cold Brew.

### Issue 2: White Backgrounds Did Not Match the Design

Some cards, buttons, and other sections still had pure-white (`#FFFFFF`) backgrounds.

- **How I found it:** While checking the website, I noticed that some sections did not match the selected Cream and Mocha Brown theme.
- **How I fixed it:** I updated the CSS backgrounds and borders across `chat_ui/styles.css` and `storefront/styles.css` to follow the `#F5EBDD` Cream and `#704832` Mocha Brown colour theme.

### Issue 3: Automated Testing Was Not Enough

The AI reported that image paths and server responses were working correctly; however, automated checks alone do not guarantee that images look right in an actual browser.

- **How I found it:** I attempted live browser inspection via Chrome DevTools, which was blocked because Chrome remote debugging was not enabled.
- **How I handled it:** I kept the automated test results separate from visual testing and did not mark browser inspection as completed without actually checking the rendered pages.

*(Other earlier engineering fixes during Part B setup included replacing deprecated Groq model `llama-3.3-70b-versatile` with `openai/gpt-oss-120b`, anchoring `/results_baseline.json` in `.gitignore`, adding `Cache-Control: no-store` on static assets, and handling Indic script lookup in `brewbuddy.py`.)*

---

## 2. One Decision I Made Myself

### Keeping the Original Cream and Mocha Brown Theme (and Avoiding Flask / Metrics Clutter)

During development, I decided to keep the original two main colours throughout the entire application:

- Cream: `#F5EBDD`
- Mocha Brown: `#704832`

I did not want to change the website design or introduce unnecessary frameworks (such as Flask) or a Session Metrics panel inside the chatbot UI. Keeping the same palette and simple stack across the homepage, storefront, product pages, authentication/checkout, and chatbot maintained a consistent look throughout the application.

---

## 3. What I Learned

Working with AI helped me understand that generated code should always be checked before using it.

I learned how to:

- Identify and fix broken image paths.
- Work with HTML, CSS, and JavaScript.
- Connect frontend pages to Python and SQLite APIs.
- Run automated tests and JavaScript syntax checks.
- Check API responses and empty database states.
- Understand the difference between automated testing and actual browser testing.
- Make my own decisions instead of accepting every AI suggestion.

**My takeaway:** AI helped me during development, but checking the code and deciding what was right for the project was still my responsibility.
