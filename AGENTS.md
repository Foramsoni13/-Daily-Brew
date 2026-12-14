First, inspect my complete existing Daily Brew project.

I am developing this project for a technical assignment containing Part A (Product Page and Offer Banner) and Part B (Brew Buddy AI Chatbot).

Before changing anything:

1. Inspect the complete folder structure.
2. Read all existing Python, HTML, CSS, JavaScript, JSON and configuration files.
3. Understand how the frontend, backend, database and chatbot work.
4. Identify which Part A and Part B requirements are already completed.
5. Identify incomplete features, errors and duplicated code.
6. Check existing API endpoints and database connections.
7. Identify existing product data, knowledge-base files and evaluation results.

Do not modify or delete anything yet.

First provide a clear project analysis with:
- Existing functionality.
- Completed assignment requirements.
- Missing requirements.
- Problems that need fixing.
- Recommended implementation order.

Preserve all existing working functionality.

Create a professional AGENTS.md file in the root directory of my Daily Brew project.

Include:
1. Project overview.
2. Part A and Part B descriptions.
3. Complete project folder structure.
4. Technology stack.
5. Frontend and backend architecture.
6. Coding standards.
7. UI colour guidelines.
8. How to run the application.
9. How to run tests and chatbot evaluation.
10. Important rules for AI coding tools.

Use simple, professional English.

Explain that Part A uses reusable JSON-driven product pages and a date-based offer configuration.

Explain that Part B uses a knowledge base, baseline chatbot, optimized Brew Buddy implementation and evaluation scripts.

Do not invent file names or functionality. Inspect the actual project before documenting it.

Now work on Part A of the Daily Brew assignment.

Build a reusable product page using HTML, CSS and JavaScript.

Requirements:

1. Create a reusable product page template.
2. Load product information from separate JSON files.
3. Implement Daily Brew Classic Cold Brew, 200 ml × 6 pack.
4. Use the assignment's example price of ₹540 and MRP of ₹600.
5. Include three product benefits.
6. Include ingredients and serving instructions.
7. Add four FAQs.
8. Add a customer reviews section.
9. Render a second product, Daily Brew Hazelnut Cold Brew, using a separate JSON file.
10. Use the same template for both products.

Important:
- Product content must come from JSON, not hardcoded HTML.
- Avoid duplicating product page code.
- Keep the existing website design and functionality.
- Do not invent customer reviews presented as genuine verified reviews.
- If real reviews are unavailable, show an appropriate empty state.

Test both products independently.
Now work on Part B: Brew Buddy AI chatbot.

Create a structured knowledge base inside the kb/ directory.

Start with all five required knowledge-base topics from the assignment:

1. Storage.
2. Brewing.
3. Health and safety.
4. Orders.
5. Caffeine.

Add 10–15 additional realistic Daily Brew knowledge-base entries covering:
- Brewing methods.
- Coffee products.
- Product ingredients.
- Storage.
- Serving instructions.
- Caffeine.
- Offers.
- Order support.

Use a consistent format with an ID, topic and answer text.

Important:
- Keep the knowledge base separate from chatbot source code.
- Do not repeat the entire knowledge base in every optimized chatbot request.
- Never provide medical advice.
- If information is unavailable, clearly say that you are not sure and offer customer support.

Use the knowledge base as the source of truth for product-related chatbot answers.

Implement the baseline Brew Buddy chatbot using the starter code provided in the assignment.

Create baseline.py.

Requirements:

1. Load all knowledge-base files.
2. Include the complete knowledge base in the baseline system prompt.
3. Connect the configured LLM provider.
4. Generate answers using the baseline approach.
5. Capture actual input tokens.
6. Capture actual output tokens.
7. Measure response latency.
8. Save the results to results_baseline.json.

Do not optimize the baseline.

The purpose is to maintain the original implementation so that its performance can be compared fairly against the optimized chatbot.

Use actual provider token usage whenever available. Do not invent token counts or latency values.Now improve Brew Buddy to reduce API costs without reducing answer quality.

First inspect the baseline implementation.

Implement a retrieval-based approach:

1. Read the customer's question.
2. Find the most relevant knowledge-base entries.
3. Select only the 2–3 most relevant entries.
4. Send those entries to the LLM instead of the entire knowledge base.
5. Generate a clear and helpful answer.
6. Record actual token usage and response latency.

Keep the optimized implementation separate from baseline.py.

Use brewbuddy.py for the optimized version if that matches the existing project structure.

Additional requirements:
- Handle Hinglish questions.
- Handle off-topic questions.
- Handle angry customers politely.
- Avoid unsupported answers.
- Escalate order-status issues to customer support when required.
- Never provide medical advice.

Do not claim cost savings without measuring actual results.Now implement and run the evaluation for Part B.

Create or update:

- eval/questions.txt
- eval/expected.md
- evaluate.py

Include 15 questions covering:
- Normal coffee questions.
- Storage.
- Brewing.
- Caffeine.
- Medical questions.
- Order-related questions.
- One off-topic question.
- One angry customer.
- Two Hinglish questions.
- One question that the knowledge base cannot answer.

Run the same questions against baseline.py and optimized Brew Buddy.

Measure:

1. Average input tokens.
2. Average output tokens.
3. Estimated cost per 1,000 questions in INR.
4. Average response latency.
5. Good answers out of 15.

Use actual API usage and clearly documented model pricing.

Compare the answers against eval/expected.md.

Do not create fake evaluation results or manually change measured numbers.

Generate a comparison table for README.md.Prepare the final project documentation.

Create or update these files:

1. AGENTS.md
   - Project structure.
   - Instructions for AI coding tools.
   - Coding conventions.
   - How to run the project.

2. README.md
   - Project overview.
   - Part A features.
   - Part B features.
   - Technology stack.
   - Setup instructions under five minutes.
   - Baseline versus optimized chatbot results.
   - Cost calculation.
   - What I would improve with another week.

3. AI_NOTES.md
   - Three actual mistakes or sub-optimal AI suggestions.
   - How I identified and corrected each issue.
   - One decision I made independently against an AI suggestion.
   - Why I made that decision.

4. ai-logs/
   - Store actual exported AI development conversations.

Write in simple, natural and professional English.

Do not invent AI mistakes, development conversations, test results or performance measurements. Use actual development history.

Perform a final quality check of the complete Daily Brew application.

Test Part A:
- Classic product page.
- Hazelnut product page.
- JSON data loading.
- Offer configuration.
- Offer date validation.
- Mobile layout at 375px.

Test Part B:
- Knowledge-base loading.
- Baseline chatbot.
- Optimized chatbot.
- Relevant retrieval.
- Hinglish questions.
- Medical safety responses.
- Off-topic questions.
- Order support escalation.
- Token usage.
- Response latency.
- Evaluation comparison.

Also verify:
- Database functionality.
- API responses.
- Image paths.
- No unnecessary dummy business data.
- No exposed API keys or passwords.
- No broken existing features.

Run the existing automated test suite and JavaScript syntax checks.

Inspect the application in an actual browser where possible.

Finally, provide a report containing completed requirements, test results, remaining issues and modified files.

Never claim a test passed unless it was actually executed.