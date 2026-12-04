# ANGDAAN CONNECT — Testing Checklist

Status legend: **PASS**, **FAIL**, **NOT TESTED**

| # | Check | Status | Notes |
|---|---|---|---|
| 1 | Backend server starts cleanly and serves `/` + static assets | PASS | Verified via `test_pages_and_static_assets_served` and live `uvicorn` HTTP smoke check (`HOME_STATUS=200`) |
| 2 | All navigation links, pathway tabs, and modals work | NOT TESTED | Implemented in `frontend/js/app.js`; interactive browser click-through not run yet |
| 3 | Responsive layout (mobile & desktop) with no horizontal overflow | NOT TESTED | Preserved from uploaded Tailwind layout; manual browser viewport check pending |
| 4 | 6-language switcher (`en`, `hi`, `ta`, `mr`, `bn`, `kn`) updates UI & AI queries | PASS | Full DOM `data-i18n` coverage in `frontend/js/i18n.js` + 6-language grounded KB answers verified in `pytest` |
| 5 | KNOW assistant returns grounded answers with source citations & Demo Mode badge | PASS | Verified in `test_know_assistant_grounded_citations_and_fallback` |
| 6 | KNOW assistant triggers safe fallback for unsupported / clinical questions | PASS | Verified in `test_know_assistant_grounded_citations_and_fallback` |
| 7 | Official Pledge modal links externally to NOTTO (`notto.abdm.gov.in`) without collecting Aadhaar/OTP | PASS (Static) | Modal implemented in `app.js` with no Aadhaar/OTP input fields |
| 8 | Living Donation pathway directs to Find Care without donor applications/quizzes | PASS (Static) | Verified in `frontend/index.html` |
| 9 | Home-death flow enforces emergency-first check (`112`) when life status is uncertain | PASS | Verified in `test_home_death_emergency_first_and_demo_routing` |
| 10 | Home-death routing labels output as Demo / Simulated and does not certify death | PASS | Verified in `test_home_death_emergency_first_and_demo_routing` |
| 11 | Find Care search & procedure/category filters work and show verification status/dates | PASS | Verified `221` official verified-only hospitals across 42 cities (`pytest` + live API) |
| 12 | Body Donation enquiry validates inputs and requires explicit recipient-specific consent | PASS | Verified in `test_body_donation_enquiry_consent_isolation_and_withdrawal` |
| 13 | Institution RBAC isolation: Staff A cannot view or update Staff B's enquiries | PASS | Verified `staff_bmcri` vs `staff_mamc` isolation (404 cross-tenant, 401 unauthenticated) |
| 14 | Withdrawal flow marks enquiry `Withdrawn` and blocks further contact | PASS | Verified mobile masking `[WITHDRAWN]` and 400 on subsequent status edit |
| 15 | No sensitive personal data leaked in public APIs; no bulk contact export | PASS | No bulk export route exists; public status masks contact number |
| 16 | Admin portal updates institution verification and source records with audit logs | PASS | Verified in `test_admin_rbac_and_verification_update` (staff receives 403) |
