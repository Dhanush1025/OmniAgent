# Testing report (honest status)
Environment: Linux, Python 3.x, no internet. `python test/run_tests.py` → **43 passed, 0 failed** against a MOCK provider server (no real keys).
Screenshots in `docs/screenshots/` were produced by `python test/screens.py` (headless Chromium driving the real app, mock Ollama backend, demo data).

| Area | Status |
|---|---|
| Auth, sessions, rate limit, CSRF origin check, path traversal | PASSED (automated) |
| Encrypted credential storage, key masking, no key in responses | PASSED (automated) |
| Per-user data isolation (tasks, conversations) | PASSED (automated) |
| Agent loop with provider tool-calling (OpenAI-compatible format via mock Ollama) | PASSED (mock) |
| Destructive actions held for human confirmation; tool-argument validation | PASSED |
| Study planner (4h, 3 subjects), tasks, calculator (injection-safe), dashboard stats | PASSED |
| Auto mode (picks reachable provider and reports it) | PASSED (mock) |
| Built-in rule-based agent (no key/model) | PASSED |
| UI in a real browser: dashboard, chat, tasks, notes, goals, study planner, insights, settings, dark + light, accent colours, mobile layout | PASSED (screenshots captured, no JS errors) |
| Ollama with your real llama3.2 / qwen3 | NOT TESTED – needs your machine |
| Gemini, Groq, OpenRouter, NVIDIA NIM, Cloudflare, Mistral, OpenAI, Anthropic, xAI, DeepSeek live calls | REQUIRES REAL API KEY (NOT TESTED) |
| Vendor endpoint URLs / model discovery | NOT VERIFIED against live docs (no internet in build env) – use Settings → Test connection |
| Windows .bat scripts | NOT TESTED (written on Linux) |
| Token-by-token streaming | NOT IMPLEMENTED (agent steps stream live via SSE; the answer arrives whole) |
| Web Research, Document Assistant, Knowledge Assistant tools | NOT IMPLEMENTED |
