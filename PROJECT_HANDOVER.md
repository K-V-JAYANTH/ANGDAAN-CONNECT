# ANGDAAN CONNECT — Project Handover

**Last Updated:** 2026-12-03 15:48 IST  
**Workspace Root:** `c:\Users\yeshw\OneDrive\Desktop\hack`

## 1. Project Name, Purpose & Overview
**ANGDAAN CONNECT** (*Know. Pledge. Connect. Find Care. Body Donation.*) is a unified organ, tissue, living donation, and whole-body donation awareness, guidance, and institutional connection platform for India. It preserves the user's custom Tailwind editorial UI (`frontend/index.html` + `images/family-donation-illustration.jpeg`) and connects it to a Python FastAPI + SQLite backend implementing all PRD workflows and safety boundaries.

## 2. Technologies, Frameworks & Languages
- **Frontend:** HTML5, Tailwind CSS (CDN with custom design tokens), Vanilla JavaScript (`frontend/js/app.js`), Google Fonts (`Newsreader`, `Lato`, `Red Hat Mono`), Material Symbols Outlined.
- **Backend:** Python 3.13.5, FastAPI 0.165.0, Uvicorn 0.55.0, Pydantic 2.14.4, SQLAlchemy 2.1.9.
- **Database:** SQLite (`data/angdaan_connect.db`, configurable to PostgreSQL via `DATABASE_URL`).
- **Testing:** `pytest` 9.2.0 + `httpx` 0.29.0 (`TestClient`).

## 3. Completed, Partially Completed & Pending Features
- **Completed & Tested (via `pytest` + live `uvicorn` probe):**
  - Public landing page `/`, `/sources`, `/institution`, `/admin` served with security headers.
  - Multilingual KNOW assistant (`/api/assistant/ask`) with source citations, safety guardrails, safe fallback, and optional Gemini/OpenAI `.env` hook.
  - Find Care & Body Donation directory (`/api/institutions`) with city/district/PIN/name search, type filters, procedure filters, verification status badges, and last-checked dates.
  - Body Donation Connect (`/api/enquiries`, `/api/enquiries/status`, `/api/enquiries/withdraw`) with explicit recipient-specific consent, withdrawal handling, and simulated notifications.
  - Guided Home-Death routing (`/api/home-death/route`) with emergency-first `112` stop (`uncertain_alive`) and simulated demo routing.
  - Role-based authentication (`/api/auth/*`), strictly isolated Institution Staff portal (`/api/portal/*`), and Admin governance portal (`/api/admin/*`) with audit logs.
- **Pending / Manual Verification:**
  - Interactive click-through in Chrome across mobile/tablet/desktop viewports (`docs/testing.md` items 2 & 3).

## 4. Current Status & Last Completed Task
All 6 automated tests in `backend/tests/test_api.py` pass (`6 passed in 7.55s`), and a live `uvicorn` smoke test confirmed HTTP 200 on `/` and 8 seeded institutions.

## 5. Folder & File Structure
```text
c:\Users\yeshw\OneDrive\Desktop\hack\
├── .env.example
├── .gitignore
├── PROJECT_HANDOVER.md
├── PROJECT_PROGRESS.md
├── README.md
├── requirements.txt
├── backend/
│   ├── app/
│   │   ├── api/ (admin.py, assistant.py, auth.py, enquiries.py, home_death.py, institution_portal.py, institutions.py)
│   │   ├── services/rag.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── main.py
│   │   ├── models.py
│   │   ├── schemas.py
│   │   ├── security.py
│   │   └── seed.py
│   └── tests/test_api.py
├── data/angdaan_connect.db (created on first run)
├── docs/ (architecture.md, data-model.md, decisions.md, source-register.md, testing.md)
└── frontend/
    ├── index.html
    ├── institution.html
    ├── admin.html
    ├── sources.html
    ├── js/app.js
    └── images/family-donation-illustration.jpeg
```

## 6. Important Source Files & Responsibilities
- `backend/app/main.py`: FastAPI lifecycle, static serving, security headers, router registration.
- `backend/app/models.py` & `backend/app/seed.py`: 10 ORM entities and idempotent seed data.
- `backend/app/services/rag.py`: Multilingual keyword/passage retrieval, safety boundary check, safe fallback, optional Gemini/OpenAI synthesis.
- `backend/app/security.py`: PBKDF2-HMAC-SHA256 password hashing, HMAC-SHA256 signed cookies, RBAC guards, rate limiter, audit recorder.
- `frontend/index.html` & `frontend/js/app.js`: User's preserved UI connected to all APIs and modals.

## 7. Database, Auth & Integrations
- 10 SQLAlchemy tables in `data/angdaan_connect.db`.
- Synthetic demo credentials in `README.md` (`staff_bmcri`, `staff_mamc`, `staff_kem`, `staff_stjohns` / `DemoStaff!2026`; `admin_demo` / `DemoAdmin!2026`).
- Optional LLM integration via `.env` (`LLM_PROVIDER=gemini` or `openai`).

## 8. Limitations & Troubleshooting
- Prototype directory records are labelled `demo` or `needs_review` until verified directly against live NOTTO/institution records.
- Always run Python commands via `.\.venv\Scripts\python.exe`.

## 9. Next Steps for Continuation
Run `.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --reload --port 8000` (outside sandbox if testing in your local browser) and test all UI flows end-to-end.
