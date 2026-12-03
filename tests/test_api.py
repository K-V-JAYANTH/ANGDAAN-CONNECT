"""End-to-end API, RBAC, privacy, and safety tests for ANGDAAN CONNECT."""

import os
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"
TEST_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "test_angdaan.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH.as_posix()}"

from backend.app.config import get_settings  # noqa: E402

get_settings.cache_clear()

from backend.app.database import Base, engine  # noqa: E402
from backend.app.main import app, init_db_and_seed  # noqa: E402


@pytest.fixture(scope="module")
def client():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    init_db_and_seed()
    with TestClient(app) as test_client:
        yield test_client
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


def test_pages_and_static_assets_served(client: TestClient):
    for route in ["/", "/institution", "/admin", "/sources", "/js/i18n.js", "/js/app.js", "/images/family-donation-illustration.jpeg"]:
        resp = client.get(route)
        assert resp.status_code == 200, f"Failed route: {route}"

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"


def test_know_assistant_grounded_citations_and_fallback(client: TestClient):
    resp = client.post(
        "/api/assistant/ask",
        json={
            "question": "What is the difference between organ donation and whole-body donation?",
            "language": "en",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["grounded"] is True
    assert data["fallback_used"] is False
    assert len(data["citations"]) >= 1
    assert "notto.mohfw.gov.in" in data["citations"][0]["url"]

    # Multilingual Kannada & Tamil queries
    kn_resp = client.post(
        "/api/assistant/ask",
        json={"question": "ಅಂಗದಾನ ಮತ್ತು ದೇಹದಾನದ ವ್ಯತ್ಯಾಸ ಏನು?", "language": "kn"},
    )
    assert kn_resp.status_code == 200
    assert kn_resp.json()["language"] == "kn"

    ta_resp = client.post(
        "/api/assistant/ask",
        json={"question": "What is the official NOTTO Form 7 pledge process?", "language": "ta"},
    )
    assert ta_resp.status_code == 200
    assert ta_resp.json()["language"] == "ta"
    assert "படிவம் 7" in ta_resp.json()["answer"]

    # Unsupported question triggers safe fallback
    fallback = client.post(
        "/api/assistant/ask",
        json={"question": "Who won the cricket match yesterday in Mumbai?", "language": "en"},
    )
    assert fallback.status_code == 200
    assert fallback.json()["fallback_used"] is True

    # Clinical/unsafe query triggers safety boundary
    unsafe = client.post(
        "/api/assistant/ask",
        json={"question": "Am I eligible to donate my kidney without family consent?", "language": "en"},
    )
    assert unsafe.status_code == 200
    assert unsafe.json()["fallback_used"] is True
    assert "SAFETY BOUNDARY" in unsafe.json()["tag"]


def test_find_care_search_and_procedure_filters(client: TestClient):
    all_verified = client.get("/api/institutions").json()
    assert len(all_verified) >= 200
    assert all(i["verification_status"] == "verified" for i in all_verified)

    mumbai_kidney = client.get("/api/institutions", params={"q": "Mumbai", "procedure": "kidney"}).json()
    assert len(mumbai_kidney) >= 5
    assert all(i["verification_status"] == "verified" for i in mumbai_kidney)

    jaipur = client.get("/api/institutions", params={"q": "Jaipur"}).json()
    assert len(jaipur) >= 5

    hyderabad = client.get("/api/institutions", params={"q": "Hyderabad"}).json()
    assert len(hyderabad) >= 10


def test_body_donation_enquiry_consent_isolation_and_withdrawal(client: TestClient):
    colleges = client.get("/api/institutions", params={"procedure": "whole_body", "verified_only": "false"}).json()
    bmcri = next(c for c in colleges if "Victoria" in c["name"])
    mamc = next(c for c in colleges if "MAMC" in c["name"])

    # 1. Missing explicit consent must be rejected
    bad_resp = client.post(
        "/api/enquiries",
        json={
            "submitter_name": "Asha Rao",
            "mobile_number": "9876543210",
            "city": "Bengaluru",
            "district": "Bengaluru Urban",
            "preferred_contact_method": "phone",
            "institution_ids": [bmcri["id"]],
            "consent_given": False,
        },
    )
    assert bad_resp.status_code == 422

    # 2. Submit with explicit consent ONLY to BMCRI
    ok_resp = client.post(
        "/api/enquiries",
        json={
            "submitter_name": "Asha Rao",
            "mobile_number": "9876543210",
            "city": "Bengaluru",
            "district": "Bengaluru Urban",
            "preferred_contact_method": "phone",
            "message": "Please share official Anatomy Dept instructions.",
            "institution_ids": [bmcri["id"]],
            "consent_given": True,
        },
    )
    assert ok_resp.status_code == 201
    created = ok_resp.json()
    ref_code = created["reference_code"]
    wd_code = created["withdrawal_code"]
    assert created["status"] == "New enquiry"
    assert created["selected_institutions"] == [bmcri["name"]]

    # 3. Unauthenticated portal access must fail
    assert client.get("/api/portal/enquiries").status_code == 401

    # 4. Sign in as BMCRI staff -> sees the enquiry & updates status
    assert client.post("/api/auth/login", json={"username": "staff_bmcri", "password": "DemoStaff!2026"}).status_code == 200
    bmcri_queue = client.get("/api/portal/enquiries").json()
    target = next(e for e in bmcri_queue if e["reference_code"] == ref_code)
    recipient_id = target["recipient_id"]

    upd = client.patch(f"/api/portal/enquiries/{recipient_id}/status", json={"status": "Contacted"})
    assert upd.status_code == 200
    assert upd.json()["status"] == "Contacted"

    # 5. Sign in as MAMC staff -> CANNOT see or modify BMCRI's enquiry
    assert client.post("/api/auth/login", json={"username": "staff_mamc", "password": "DemoStaff!2026"}).status_code == 200
    mamc_queue = client.get("/api/portal/enquiries").json()
    assert all(e["reference_code"] != ref_code for e in mamc_queue)
    cross_patch = client.patch(f"/api/portal/enquiries/{recipient_id}/status", json={"status": "Closed"})
    assert cross_patch.status_code == 404

    # 6. Public user withdraws enquiry -> masks mobile and blocks further staff updates
    wd = client.post("/api/enquiries/withdraw", json={"reference_code": ref_code, "withdrawal_code": wd_code})
    assert wd.status_code == 200
    assert wd.json()["status"] == "Withdrawn"

    client.post("/api/auth/login", json={"username": "staff_bmcri", "password": "DemoStaff!2026"})
    bmcri_after = client.get("/api/portal/enquiries").json()
    after_item = next(e for e in bmcri_after if e["reference_code"] == ref_code)
    assert after_item["status"] == "Withdrawn"
    assert after_item["mobile_number"] == "[WITHDRAWN]"
    assert client.patch(f"/api/portal/enquiries/{recipient_id}/status", json={"status": "Closed"}).status_code == 400


def test_home_death_emergency_first_and_demo_routing(client: TestClient):
    # Uncertain life status MUST redirect to emergency 112
    emerg = client.post(
        "/api/home-death/route",
        json={
            "life_status": "uncertain_alive",
            "broad_location": "Bengaluru",
            "guidance_category": "eye_skin_tissue",
        },
    )
    assert emerg.status_code == 200
    assert emerg.json()["emergency_redirect"] is True
    assert any(c["phone"] == "112" for c in emerg.json()["recommended_contacts"])

    # Confirmed deceased returns simulated routing
    routed = client.post(
        "/api/home-death/route",
        json={
            "life_status": "confirmed_deceased",
            "broad_location": "Chennai",
            "guidance_category": "eye_skin_tissue",
            "contacted_professional": "not_yet",
            "pledge_status_known": "unknown",
        },
    )
    assert routed.status_code == 200
    body = routed.json()
    assert body["emergency_redirect"] is False
    assert "Demo / Simulated" in body["simulated_notice"]


def test_admin_rbac_and_verification_update(client: TestClient):
    # Staff cannot access admin APIs
    client.post("/api/auth/login", json={"username": "staff_bmcri", "password": "DemoStaff!2026"})
    assert client.get("/api/admin/institutions").status_code == 403

    # Admin can sign in and update verification metadata
    assert client.post("/api/auth/login", json={"username": "admin_demo", "password": "DemoAdmin!2026"}).status_code == 200
    insts = client.get("/api/admin/institutions").json()
    first_id = insts[0]["id"]
    patch = client.patch(
        f"/api/admin/institutions/{first_id}",
        json={"verification_status": "needs_review", "last_verified_at": "2026-12-03"},
    )
    assert patch.status_code == 200
    assert patch.json()["verification_status"] == "needs_review"

    audit = client.get("/api/admin/audit").json()
    assert any(a["action"] == "admin_institution_verified" for a in audit)
