# ANGDAAN CONNECT

**Tagline:** Know. Pledge. Connect. Find Care. Body Donation.  
A unified donation awareness, guidance, and institutional connection platform for India, built with the user's custom editorial frontend design and a Python FastAPI + SQLite backend.

> **Important Notice:** ANGDAAN CONNECT is an awareness, guidance, and institutional connection prototype. It is **not** a government registration portal, medical service, organ-allocation system, or legal authority. Demo institution accounts, simulated notifications, and home-death routing workflows are clearly labelled **Demo / Simulated**.

## Prerequisites

- Python 3.11+ (tested on Python 3.13.5)
- `pip`

## Setup & Run

1. Create and activate the virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Copy environment configuration:
   ```powershell
   Copy-Item .env.example .env
   ```
   By default, the **KNOW** AI Assistant runs in **Demo Mode (Grounded KB)** using curated official source passages with citations. To optionally enable Gemini or OpenAI response synthesis over retrieved sources, set `LLM_PROVIDER=gemini` (with `GEMINI_API_KEY`) or `LLM_PROVIDER=openai` (with `OPENAI_API_KEY`) in `.env`.
3. Start the server:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000
   ```
4. Open in browser:
   - Public Platform: `http://127.0.0.1:8000/`
   - Official Sources & Privacy: `http://127.0.0.1:8000/sources`
   - Institution Staff Demo Portal: `http://127.0.0.1:8000/institution`
   - Admin Demo Portal: `http://127.0.0.1:8000/admin`

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## Demo Credentials (Synthetic Hackathon Accounts)

- **Institution Staff (Victoria Hospital & BMCRI, Bengaluru):** `staff_bmcri` / `DemoStaff!2026`
- **Institution Staff (Maulana Azad Medical College, New Delhi):** `staff_mamc` / `DemoStaff!2026`
- **Institution Staff (KEM & Seth GSMC, Mumbai):** `staff_kem` / `DemoStaff!2026`
- **Platform Admin:** `admin_demo` / `DemoAdmin!2026`

## Known Limitations (Hackathon MVP)

- Uses local SQLite (`data/angdaan_connect.db`) by default; compatible with PostgreSQL via `DATABASE_URL`.
- No live government API (NOTTO/ABDM) integration; official pledge actions link externally to `https://notto.abdm.gov.in/`.
- Home-death routing and institution notifications are simulated in-app only.
- Sample institution records include verified official links alongside clearly labelled demo/needs-review entries.
