# ANGDAAN CONNECT — Technical & Product Decisions

1. **Preserve User-Provided Frontend UI & Theme (`frontend/index.html`)**
   - Decision: Use the user's exact Tailwind config, color palette (`#983224`, `#356856`, `#005F5E`, `#FFF8F6`, `#BA1A1A`), typography (`Newsreader`, `Lato`, `Red Hat Mono`), layout, and `family-donation-illustration.jpeg` rather than generating a new frontend from the PRD's UI section.
   - Reason: Explicitly instructed by the user; ensures zero visual drift while integrating every PRD backend workflow.
   - Note: Completed the inline `<script>` that had been truncated at line 830 (`b.c`) in the uploaded zip.

2. **Backend Stack: Python FastAPI + SQLAlchemy + SQLite**
   - Decision: Use FastAPI with SQLAlchemy 2.0 and SQLite (`data/angdaan_connect.db`), keeping `DATABASE_URL` configurable for PostgreSQL.
   - Reason: PostgreSQL and Docker are not installed locally on this machine; SQLite works immediately with zero external setup while keeping clean ORM migrations/models.

3. **KNOW Assistant Grounded RAG + Optional LLM Synthesis**
   - Decision: Build a deterministic TF-IDF / keyword-scored passage retriever over curated official knowledge chunks (`knowledge_chunks` + `knowledge_sources`), supporting 6 languages (`en`, `hi`, `ta`, `mr`, `bn`, `kn`) with safe fallbacks and mandatory source citations. Optionally calls Gemini or OpenAI when `LLM_PROVIDER` and API keys are configured in `.env`.
   - Reason: Guarantees grounded, non-hallucinated responses and demo-mode clarity even without external API keys.

4. **Strict Safety, Privacy & Non-Binding Enquiry Enforcement**
   - Decision: No Aadhaar/OTP/medical records accepted; explicit recipient-specific consent required on whole-body enquiries; server-side institution isolation via RBAC; emergency-first gate on home-death guidance (`uncertain_alive` halts the flow and directs to `112`).
   - Reason: Core safety and legal boundaries in PRD Part F.
