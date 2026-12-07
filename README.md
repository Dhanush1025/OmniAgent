# OmniAgent – Autonomous AI Agent (Python)
CIA-3 · BTAM531 Artificial Intelligence. A real tool-using AI agent: it understands a request, picks a tool, runs it on the backend, verifies the result and answers.
Works with 11 AI providers (Gemini, Groq, OpenRouter, NVIDIA NIM, Cloudflare Workers AI, Mistral, OpenAI, Anthropic, xAI, DeepSeek, Ollama) **plus a built-in offline agent that needs no key or model**.

## Quick start (Windows)
1. Install **Python 3.9+** from https://www.python.org/downloads/ (tick *Add python.exe to PATH*). Check in CMD: `python --version`
2. Extract the ZIP, open the folder.
3. Double-click **setup.bat** (installs the single dependency `cryptography` and creates `.env`). Or in CMD: `pip install -r requirements.txt`
4. Double-click **start.bat** (or in CMD: `python server.py`) → open **http://localhost:8000**
5. Register → **Settings → AI agent** → pick a provider (*Built-in agent* works immediately) → **Agent chat**.
6. Try: *Make a study plan for Maths, Physics and English with four hours*
7. **stop.bat** stops the app.

## Ollama (local AI, no key)
Ollama normally runs in the background; **do not run `ollama serve` if it is already running** ("address already in use" just means it is up). Check models: `ollama list`. Install a missing one: `ollama pull llama3.2` (or `ollama pull qwen3`). Choose *Ollama* in Settings; the address defaults to http://localhost:11434. Tool calling only works with models that support it.

## API keys
Add them in **Settings** (stored AES-encrypted, never shown again) or in the local `.env` file. `.env` and `data/` are git-ignored. **Never paste keys into chats or commit them.** Keep a backup of `.env`: losing `SESSION_SECRET_KEY` makes saved keys unreadable.

## Project layout
`server.py` web server · `omniagent/agent.py` agent engine · `providers.py` 11 adapters · `tools.py` tool registry · `builtin.py` offline reasoner · `db.py` SQLite · `security.py` hashing/encryption · `public/` interface · `test/` tests & screenshot script · `docs/` report (Word), architecture, testing report, screenshots.

## Tests
`python test/run_tests.py` → 43 tests with a mock model server (no real keys). `python test/screens.py` regenerates screenshots (needs `pip install playwright` and `playwright install chromium`). Honest status of every feature: `docs/TESTING.md`.

## GitHub
```
git init
git add .
git commit -m "OmniAgent CIA-3 submission"
git branch -M main
git remote add origin https://github.com/<your-username>/omniagent.git
git push -u origin main
```
