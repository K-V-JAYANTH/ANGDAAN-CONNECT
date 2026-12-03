"""CONNECT — Home-death guidance and simulated routing API."""

from fastapi import APIRouter, Depends
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import (
    HomeDeathGuidanceSession,
    Institution,
    Notification,
)
from backend.app.schemas import HomeDeathRouteRequest, HomeDeathRouteResponse
from backend.app.security import enforce_rate_limit, record_audit

router = APIRouter(prefix="/api/home-death", tags=["home-death"])

EMERGENCY_DISCLAIMER = (
    "ANGDAAN CONNECT cannot determine whether a person is alive or dead, certify death, "
    "or dispatch medical/emergency teams. Call 112 immediately if there is any uncertainty."
)

GUIDANCE_DISCLAIMER = (
    "ANGDAAN CONNECT does not certify death, authorise organ/tissue retrieval, or dispatch teams. "
    "A home death does not automatically permit solid-organ donation. Official medical certification "
    "and family consent are mandatory."
)


@router.post("/route", response_model=HomeDeathRouteResponse, dependencies=[Depends(enforce_rate_limit)])
def route_home_death_guidance(
    payload: HomeDeathRouteRequest,
    db: Session = Depends(get_db),
) -> HomeDeathRouteResponse:
    """Provide emergency-first home-death guidance and simulated routing."""
    if payload.life_status == "uncertain_alive":
        return HomeDeathRouteResponse(
            emergency_redirect=True,
            headline="Call Emergency Medical Services (112) Immediately",
            steps=[
                "Do not continue a donation workflow when life status is uncertain.",
                "Dial 112 (National Emergency) or 108 (Ambulance) immediately for urgent medical evaluation.",
                "Only a qualified medical professional can examine the person and certify death.",
            ],
            recommended_contacts=[
                {"label": "National Emergency Helpline", "phone": "112", "type": "Official Emergency"},
                {"label": "Medical Ambulance (State)", "phone": "108", "type": "Official Emergency"},
            ],
            disclaimer=EMERGENCY_DISCLAIMER,
            simulated_notice="Emergency stop active — no guidance session or donation report was logged.",
        )

    loc = payload.broad_location.strip()
    like_loc = f"%{loc}%"
    matching_insts = (
        db.query(Institution)
        .filter(
            Institution.verification_status != "inactive",
            or_(
                Institution.city.ilike(like_loc),
                Institution.district.ilike(like_loc),
                Institution.state.ilike(like_loc),
            ),
        )
        .limit(3)
        .all()
    )

    contacts = [
        {"label": "24/7 National Eye Bank Helpline", "phone": "1919", "type": "Official Helpline"},
        {"label": "NOTTO National Helpline", "phone": "1800-11-4770", "type": "Official Helpline (https://notto.mohfw.gov.in/)"},
    ]
    for inst in matching_insts:
        contacts.append(
            {
                "label": f"{inst.name} ({inst.city})",
                "phone": inst.official_phone,
                "type": f"{inst.authority_badge} · {inst.verification_status.upper()}",
            }
        )

    steps = [
        "1. Obtain medical certification: Contact a registered physician to examine and issue the Cause of Death Certificate (Form 4/4A) if not already completed.",
        "2. Immediate care for eye/tissue window (if family wishes): Switch off ceiling fans, keep the room cool, gently close eyelids, and place moist cotton swabs over closed eyes.",
        "3. Speak directly with an Eye Bank (1919) or NOTTO (1800-11-4770) or the local institution listed below—they will confirm medical suitability and authorised procedures.",
    ]
    if payload.guidance_category == "whole_body":
        steps = [
            "1. Obtain a registered doctor's Cause of Death Certificate (Form 4/4A) first.",
            "2. Note that medico-legal/post-mortem cases or infectious conditions generally cannot be accepted by medical colleges.",
            "3. Contact the chosen Medical College Anatomy Department directly to verify current acceptance and transport rules.",
        ]

    session_row = HomeDeathGuidanceSession(
        broad_location=loc,
        guidance_category=payload.guidance_category,
        contacted_professional=payload.contacted_professional,
        pledge_status_known=payload.pledge_status_known,
        emergency_confirmed_clear=True,
        demo_only=True,
    )
    db.add(session_row)
    db.flush()

    db.add(
        Notification(
            institution_id=None,
            enquiry_recipient_id=None,
            notification_type="authority_routing_demo",
            title=f"[SIMULATED DEMO] Home-death guidance requested ({loc})",
            body=f"Category: {payload.guidance_category} | Professional contacted: {payload.contacted_professional}",
            simulated=True,
        )
    )
    record_audit(
        db,
        actor_user_id=None,
        actor_role="public_visitor",
        action="home_death_guidance_demo",
        entity_type="home_death_guidance_session",
        entity_id=session_row.id,
        metadata={"broad_location": loc, "category": payload.guidance_category},
    )
    db.commit()

    return HomeDeathRouteResponse(
        emergency_redirect=False,
        headline=f"Guided Next Steps for {loc}",
        steps=steps,
        recommended_contacts=contacts,
        disclaimer=GUIDANCE_DISCLAIMER,
        simulated_notice=(
            "Demo / Simulated Routing: No real ambulance, authority, or retrieval team has been contacted. "
            "Please call the verified helpline numbers directly."
        ),
    )
