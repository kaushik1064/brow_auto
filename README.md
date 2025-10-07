# Universal Browser Automation Platform

A full‑stack browser automation project: FastAPI backend that orchestrates AI‑enhanced browser automation (browser‑use + Playwright + Google Gemini + Groq Whisper) and a Next.js (TypeScript + Tailwind) frontend for interactive control, voice input, and monitoring.

---

## Highlights

- FastAPI backend providing REST + WebSocket endpoints to run, monitor, and retrieve automation tasks.
- AI planning & processing with Google Gemini (LLM) and Groq Whisper (voice transcription).
- Browser automation through browser‑use Agent (which uses Playwright under the hood) with screenshot telemetry and structured outputs.
- Next.js frontend for interactive sessions, chat-style controls, and voice prompt UI.

---

## Repo layout (important)

- backend/
  - main.py — FastAPI app, lifespan, agent initialization, endpoints
  - handlers/ — automation handlers (e.g., handlers/automation.py)
  - services/ — glue code for whisper, gemini, enhanced browser service
  - models/ — Pydantic request/response models
  - venv/ — local virtual environment (not checked in recommended)
- frontend/
  - src/ — Next.js app with components (ChatInterface, VoiceBrowserInterface, VoicePromptBox)
  - package.json, next.config.js, tailwind.config.js, etc.
- README.md — this file

---

## Quick start (Windows)

1. Clone and open project:
   - Working folder: `D:\brow_auto`

2. Backend setup (PowerShell)
   ```powershell
   cd D:\brow_auto\backend
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt   # preferred if present
   # If no requirements.txt, install core deps:
   pip install "browser-use==0.5.11" "playwright>=1.52.0" fastapi "uvicorn[standard]" httpx
   playwright install chromium
   ```

3. Set required environment variables (example)
   ```powershell
   $env:GOOGLE_API_KEY = "your-google-api-key"
   $env:GROQ_API_KEY   = "your-groq-key"     # if used
   $env:OPENAI_API_KEY = "your-openai-key"   # if used
   ```

4. Run backend (dev)
   ```powershell
   cd D:\brow_auto\backend
   python main.py
   # or: uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

5. Frontend setup & run
   ```bash
   cd D:\brow_auto\frontend
   npm install
   npm run dev
   # Open http://localhost:3000
   ```

---

## Main API endpoints (observed)

- GET  /health — health check
- GET  /api/tools — available tools & capabilities
- POST /api/command — enhanced automation (text command)
- POST /api/interactive-command — interactive automation (session)
- POST /api/voice-command — voice-driven automation
- POST /automation/execute — standard automation
- POST /automation/enhanced — advanced automation with structured output
- POST /voice/transcribe — audio → text
- POST /voice/transcribe-and-execute — audio → automation
- GET  /automation/status/{task_id}
- GET  /automation/result/{task_id}
- WS   /ws/interactive/{session_id} — real-time interactive sessions

---

## Windows-specific notes & troubleshooting

- Playwright + asyncio on Windows:
  - Ensure the event loop policy is set before creating subprocesses:
    ```python
    import sys, asyncio
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    ```
  - Place the above at top of `main.py` before importing or starting Playwright subprocesses.

- Playwright / browser-use compatibility:
  - `browser-use` requires a compatible Playwright release (logs indicate >= 1.52.0). If you see import errors (e.g., missing structures), align versions:
    ```powershell
    pip uninstall playwright browser-use
    pip install "playwright>=1.52.0" "browser-use==0.5.11"
    playwright install chromium
    ```

- Agent initialization:
  - `Agent` expects an LLM instance from `browser_use.llm`. Example:
    ```python
    from browser_use.llm import Gemini
    llm = Gemini(api_key=os.getenv("GOOGLE_API_KEY"), model="gemini-2.5-flash")
    agent = Agent(task="browser_automation", llm=llm, auto_init=True)
    ```
  - Check the installed `browser_use` docs for exact constructor/signature.

- Playwright NotImplementedError:
  - If you see `NotImplementedError` from asyncio.subprocess on Windows, ensure SelectorEventLoop policy is set (see above) and use compatible Python/Playwright versions.

- Frontend proxy / ECONNRESET to backend:
  - Confirm backend is running on port 8000 and accessible.
  - Open `http://localhost:8000/health` manually to verify.

- High memory warnings:
  - Logs show periodic high-memory warnings. Reduce concurrency, lower agent parallel tasks, and add periodic GC if needed:
    ```python
    import gc
    gc.collect()
    ```

---

## Development tips

- Pin dependency versions that worked in your environment and add a `requirements.txt`.
- Use `uvicorn main:app --reload` for backend hot reload separate from launching via `python main.py` if main.py uses special lifespan logic.
- Add `.env.example` listing env vars the project expects (GOOGLE_API_KEY, GROQ_API_KEY, etc.).
- Increase logging to DEBUG when troubleshooting Playwright/browser steps.

---

## Example requests

- Text automation
  ```bash
  curl -X POST "http://localhost:8000/api/command" -H "Content-Type: application/json" -d '{"command":"go to myntra and search for men tshirts"}'
  ```

- Voice upload (multipart)
  ```bash
  curl -F "audio=@/path/to/file.wav" -F "session_id=abc123" http://localhost:8000/api/voice-command
  ```

---

## Contributing

1. Create a feature branch.
2. Keep dependencies aligned with `playwright` and `browser-use`.
3. Run backend & frontend locally for verification.
4. Add tests for new API endpoints where feasible.

---

## License

Add a license file (e.g., `LICENSE`) and set the project's license (MIT/Apache/etc.). This repository currently has no license file — add one before publishing.

