# AI usage log

## Scope and attribution

On 21 December 2026, OpenAI Codex assisted with the design, implementation, testing, debugging and documentation of this project. An OpenAI image generation tool produced the decorative bowl artwork. No user is represented as having independently authored or reviewed every generated line. The recipient still needs to inspect the implementation and check the competition’s authorship declaration before submission.

## Significant prompts and instructions

| Source | Prompt or concise summary | How it affected the work |
|---|---|---|
| Organizer brief supplied by the user | Build Twiggy Genie with real FastAPI commerce, an official Streamable HTTP MCP server, a React dashboard and all original dataset IDs | Established the stack and the eight-tool contract |
| Safety requirements | Revalidate allergies, diet, budget, location, price and restaurant availability through placement. Require a second confirmation above ₹2,000 | Led to shared checks, persisted snapshots and transaction tests |
| User submission instructions | Use meaningful real commits, protect secrets, test deployment, report genuine evaluation results and explain the project to a beginner | Led to the Git exclusions, private demo credential generator, evaluation report and walkthrough |
| Visual design direction | Create an original illustrated bowl of paneer pulao on a warm background with no text | Produced the decorative landing asset. It does not depict a verified catalogue dish |
| Runtime instructions | Ask an optional food-language model to call search or clarify while treating catalogue text as data | Implemented in `backend/app/agent/providers.py`. No live model was used to produce the recorded results |

## Generated code and review

Codex generated the ORM, import checks, JWT and password handling, guardrails, commerce transactions, MCP registration and transport, client, conversational state, provider adapters, REST routes, UI, testing utilities and deployment files. It reviewed the data shape, source sections, test failures, live tool results and browser screenshots. It read official hosting and provider documentation to prepare the deployment notes. Inspect the Git history for the actual changes. A human security audit has not taken place.

### Changes made while debugging

- Corrected MCP output annotations after the SDK returned text without structured data.
- Ran the local HTTP server and clients together when separate command environments could not share the loopback port.
- Replaced a non-working system Chromium launcher with a separately supplied headless executable for browser verification.
- Made approval timing explicit, tightened default-budget enforcement, targeted named swap items and retested the chat flow.
- Checked that all eight injected catalogue descriptions are absent from returned menus. Excluded the original dataset from version control.

These changes were made through the assistant's workspace tools. Human edits, independent human review and real customer feedback have not been confirmed.

## Evidence and boundaries

- Repeatable seeding verified 120 restaurant IDs, 3,000 dish IDs and 25 dishes per restaurant.
- A clean dependency install passed 38 tests, including provider contract tests with intercepted HTTP calls.
- The official MCP client executed all eight tools. Inspector CLI 2.20.0 listed eight and called `view_cart`.
- A production frontend build and two local disposable Chromium journeys passed. A separate test checked persistent orders after restarting the Python process and observed two successive SSE states.
- All 40 original scenarios ran locally with the rule-based agent. The report records 34 passes, six failures and zero observed constraint violations. See [evaluation evidence](evals/report.md).
- Live Groq or Gemini inference, model charges, model quality, microphone input, Windows execution, container runtime, external assistants, public deployment and sustained uptime have not been verified. Provider contract tests cannot establish live model performance.
- The first development day cannot establish a five-day history. Do not backdate work or create empty commits for appearance.
