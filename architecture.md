# ANGDAAN CONNECT — Architecture

## High-Level System Design

```text
Browser Client (frontend/)
  ├── /                  Exact user-provided editorial HTML/Tailwind UI + JS client
  ├── /institution       Role-scoped Institution Staff Demo Portal
  ├── /admin             Admin Demo Portal (directory, sources, audit logs)
  └── /sources           Official source register, privacy notice & disclaimers
          |
          v  (JSON REST API over HTTP + HTTPOnly HMAC Session Cookie)
FastAPI Application (backend/app/main.py)
  ├── api/assistant.py           Multilingual RAG/KB Q&A + source citations
  ├── api/institutions.py        Public transplant & body-donation directory search
  ├── api/enquiries.py           Non-binding whole-body enquiry, consent & withdrawal
  ├── api/home_death.py          Emergency-first home-death guidance & demo routing
  ├── api/auth.py                Demo login/logout & session verification
  ├── api/institution_portal.py  Institution-scoped enquiry queue, status & audit
  └── api/admin.py               Admin directory/source verification & audit logs
          |
          v
SQLAlchemy ORM (backend/app/models.py) -> SQLite (data/angdaan_connect.db) / PostgreSQL
```

## Security & Privacy Controls

- **Password hashing:** PBKDF2-HMAC-SHA256 (`200,000` iterations, 16-byte random salt per user).
- **Session auth:** HMAC-SHA256 signed HTTPOnly cookies (`SameSite=Lax`) with expiration.
- **RBAC & Tenant Isolation:** Institution endpoints enforce `user.institution_id` server-side so Institution A can never read or mutate Institution B's enquiries or notifications.
- **Data Minimisation:** No Aadhaar, OTP, payment details, or medical records are collected or stored.
- **Rate Limiting:** Sliding-window per-IP rate limiter on public POST endpoints.
- **Consent & Audit Trail:** Every whole-body enquiry stores recipient-specific `consent_given` and `consent_timestamp`; status updates and admin edits write to `audit_logs`.
