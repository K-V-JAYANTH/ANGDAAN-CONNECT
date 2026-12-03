"""Body Donation Connect — Non-binding enquiry, explicit consent, and withdrawal APIs."""

import secrets
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from backend.app.database import get_db
from backend.app.models import (
    BodyDonationEnquiry,
    EnquiryRecipient,
    Institution,
    Notification,
    utcnow,
)
from backend.app.schemas import (
    EnquiryCreateRequest,
    EnquiryCreateResponse,
    EnquiryStatusOut,
    EnquiryWithdrawRequest,
)
from backend.app.security import enforce_rate_limit, hash_token, record_audit

router = APIRouter(prefix="/api/enquiries", tags=["enquiries"])

NON_BINDING_NOTICE = (
    "This is a non-binding enquiry only — NOT a legal body donation declaration, "
    "pledge, or registration. The selected institution(s) must explain their official "
    "Anatomy Act documentation and acceptance rules."
)


@router.post("", response_model=EnquiryCreateResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(enforce_rate_limit)])
def create_enquiry(
    payload: EnquiryCreateRequest,
    db: Session = Depends(get_db),
) -> EnquiryCreateResponse:
    """Submit a non-binding whole-body donation enquiry with explicit recipient-specific consent."""
    unique_ids = list(dict.fromkeys(payload.institution_ids))
    institutions = (
        db.query(Institution)
        .filter(
            Institution.id.in_(unique_ids),
            Institution.verification_status != "inactive",
        )
        .all()
    )
    if len(institutions) != len(unique_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more selected institutions could not be found or are inactive.",
        )

    for inst in institutions:
        if inst.institution_type != "college" and not any(
            p.procedure_code == "whole_body" for p in inst.procedures
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"{inst.name} does not list a whole-body donation anatomy desk.",
            )

    ref_code = f"ANG-{secrets.token_hex(3).upper()}"
    withdrawal_code = secrets.token_hex(4).upper()
    now = utcnow()

    enquiry = BodyDonationEnquiry(
        reference_code=ref_code,
        withdrawal_token_hash=hash_token(withdrawal_code),
        submitter_name=payload.submitter_name,
        mobile_number=payload.mobile_number,
        city=payload.city,
        district=payload.district,
        preferred_contact_method=payload.preferred_contact_method,
        message=(payload.message or "").strip() or None,
        status="New enquiry",
        created_at=now,
        updated_at=now,
    )
    db.add(enquiry)
    db.flush()

    selected_names: list[str] = []
    for inst in institutions:
        recipient = EnquiryRecipient(
            enquiry_id=enquiry.id,
            institution_id=inst.id,
            consent_given=True,
            consent_timestamp=now,
            recipient_status="New enquiry",
        )
        db.add(recipient)
        db.flush()

        notif = Notification(
            institution_id=inst.id,
            enquiry_recipient_id=recipient.id,
            notification_type="body_donation_enquiry",
            title=f"[SIMULATED DEMO] New whole-body enquiry ({ref_code})",
            body=(
                f"Enquiry from {payload.city}, {payload.district} with explicit recipient consent. "
                "Non-binding enquiry only."
            ),
            simulated=True,
        )
        db.add(notif)
        selected_names.append(inst.name)

    record_audit(
        db,
        actor_user_id=None,
        actor_role="public_submitter",
        action="enquiry_created",
        entity_type="body_donation_enquiry",
        entity_id=ref_code,
        metadata={
            "institution_ids": unique_ids,
            "consent_given": True,
            "city": payload.city,
        },
    )
    db.commit()

    return EnquiryCreateResponse(
        reference_code=ref_code,
        withdrawal_code=withdrawal_code,
        status="New enquiry",
        selected_institutions=selected_names,
        simulated_notice="Demo / Simulated: Notification delivered only to the selected institution demo dashboard(s).",
        non_binding_notice=NON_BINDING_NOTICE,
    )


@router.get("/status", response_model=EnquiryStatusOut)
def get_enquiry_status(
    reference_code: str = Query(..., min_length=4, max_length=32),
    withdrawal_code: str = Query(..., min_length=4, max_length=32),
    db: Session = Depends(get_db),
) -> EnquiryStatusOut:
    """Lookup non-binding enquiry status using reference + withdrawal code (privacy-safe)."""
    enquiry = (
        db.query(BodyDonationEnquiry)
        .options(joinedload(BodyDonationEnquiry.recipients).joinedload(EnquiryRecipient.institution))
        .filter(BodyDonationEnquiry.reference_code == reference_code.strip().upper())
        .first()
    )
    if not enquiry or enquiry.withdrawal_token_hash != hash_token(withdrawal_code.strip().upper()):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid reference code or withdrawal code.",
        )

    return EnquiryStatusOut(
        reference_code=enquiry.reference_code,
        status=enquiry.status,
        city=enquiry.city,
        district=enquiry.district,
        created_at=enquiry.created_at,
        withdrawn_at=enquiry.withdrawn_at,
        recipients=[
            {
                "institution_name": r.institution.name if r.institution else "Institution",
                "recipient_status": r.recipient_status,
                "consent_timestamp": r.consent_timestamp.isoformat(),
            }
            for r in enquiry.recipients
        ],
        non_binding_notice=NON_BINDING_NOTICE,
    )


@router.post("/withdraw")
def withdraw_enquiry(
    payload: EnquiryWithdrawRequest,
    db: Session = Depends(get_db),
) -> dict:
    """Allow an enquiry submitter to withdraw consent and prevent further demo contact."""
    enquiry = (
        db.query(BodyDonationEnquiry)
        .options(joinedload(BodyDonationEnquiry.recipients))
        .filter(BodyDonationEnquiry.reference_code == payload.reference_code.strip().upper())
        .first()
    )
    if not enquiry or enquiry.withdrawal_token_hash != hash_token(payload.withdrawal_code.strip().upper()):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid reference code or withdrawal code.",
        )

    now = utcnow()
    enquiry.status = "Withdrawn"
    enquiry.withdrawn_at = now
    enquiry.updated_at = now
    for r in enquiry.recipients:
        r.recipient_status = "Withdrawn"
        db.add(
            Notification(
                institution_id=r.institution_id,
                enquiry_recipient_id=r.id,
                notification_type="enquiry_withdrawn",
                title=f"[SIMULATED DEMO] Enquiry {enquiry.reference_code} withdrawn",
                body="Submitter requested withdrawal. Do not initiate further contact.",
                simulated=True,
            )
        )

    record_audit(
        db,
        actor_user_id=None,
        actor_role="public_submitter",
        action="enquiry_withdrawn",
        entity_type="body_donation_enquiry",
        entity_id=enquiry.reference_code,
        metadata={"withdrawn_at": now.isoformat()},
    )
    db.commit()

    return {
        "reference_code": enquiry.reference_code,
        "status": "Withdrawn",
        "message": "Your enquiry has been withdrawn and selected institution demo dashboards have been notified not to contact you.",
    }
