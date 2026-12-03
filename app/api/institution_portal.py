"""Institution Staff Demo Portal APIs (strictly tenant-isolated, no bulk export)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.app.database import get_db
from backend.app.models import (
    AuditLog,
    EnquiryRecipient,
    Notification,
    User,
    utcnow,
)
from backend.app.schemas import PortalStatusUpdateRequest
from backend.app.security import record_audit, require_institution_staff

router = APIRouter(prefix="/api/portal", tags=["institution-portal"])


@router.get("/enquiries")
def list_scoped_enquiries(
    current_user: User = Depends(require_institution_staff),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return only whole-body enquiries explicitly consented to the staff member's institution."""
    links = (
        db.query(EnquiryRecipient)
        .options(joinedload(EnquiryRecipient.enquiry))
        .filter(
            EnquiryRecipient.institution_id == current_user.institution_id,
            EnquiryRecipient.consent_given.is_(True),
        )
        .order_by(EnquiryRecipient.id.desc())
        .all()
    )

    results: list[dict] = []
    for link in links:
        enq = link.enquiry
        is_withdrawn = enq.status == "Withdrawn" or link.recipient_status == "Withdrawn"
        results.append(
            {
                "recipient_id": link.id,
                "reference_code": enq.reference_code,
                "submitter_name": enq.submitter_name,
                # Hide active contact number once withdrawn
                "mobile_number": "[WITHDRAWN]" if is_withdrawn else enq.mobile_number,
                "city": enq.city,
                "district": enq.district,
                "preferred_contact_method": enq.preferred_contact_method,
                "message": enq.message,
                "status": "Withdrawn" if is_withdrawn else link.recipient_status,
                "consent_timestamp": link.consent_timestamp.isoformat(),
                "created_at": enq.created_at.isoformat(),
                "last_contacted_at": link.last_contacted_at.isoformat() if link.last_contacted_at else None,
                "non_binding_label": "Non-binding enquiry only (NOT legally registered/pledged)",
            }
        )
    return results


@router.patch("/enquiries/{recipient_id}/status")
def update_scoped_enquiry_status(
    recipient_id: int,
    payload: PortalStatusUpdateRequest,
    current_user: User = Depends(require_institution_staff),
    db: Session = Depends(get_db),
) -> dict:
    """Update status for an enquiry belonging strictly to the signed-in institution."""
    link = (
        db.query(EnquiryRecipient)
        .options(joinedload(EnquiryRecipient.enquiry))
        .filter(
            EnquiryRecipient.id == recipient_id,
            EnquiryRecipient.institution_id == current_user.institution_id,
        )
        .first()
    )
    if not link:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Enquiry not found for your institution.",
        )

    if link.enquiry.status == "Withdrawn" or link.recipient_status == "Withdrawn":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This enquiry was withdrawn by the submitter and cannot be reopened.",
        )

    old_status = link.recipient_status
    now = utcnow()
    link.recipient_status = payload.status
    if payload.status in ("Contacted", "Official process explained"):
        link.last_contacted_at = now
    link.enquiry.status = payload.status
    link.enquiry.updated_at = now

    record_audit(
        db,
        actor_user_id=current_user.id,
        actor_role=current_user.role,
        action="enquiry_status_updated",
        entity_type="enquiry_recipient",
        entity_id=link.id,
        metadata={
            "reference_code": link.enquiry.reference_code,
            "institution_id": current_user.institution_id,
            "from_status": old_status,
            "to_status": payload.status,
            "note": payload.note or "",
        },
    )
    db.commit()

    return {
        "recipient_id": link.id,
        "reference_code": link.enquiry.reference_code,
        "status": link.recipient_status,
        "message": f"Status updated to '{link.recipient_status}'.",
    }


@router.get("/notifications")
def list_institution_notifications(
    current_user: User = Depends(require_institution_staff),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List simulated in-app notifications scoped to this institution."""
    items = (
        db.query(Notification)
        .filter(Notification.institution_id == current_user.institution_id)
        .order_by(Notification.id.desc())
        .limit(30)
        .all()
    )
    return [
        {
            "id": n.id,
            "title": n.title,
            "body": n.body,
            "notification_type": n.notification_type,
            "simulated": n.simulated,
            "read_at": n.read_at.isoformat() if n.read_at else None,
            "created_at": n.created_at.isoformat(),
        }
        for n in items
    ]


@router.post("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(require_institution_staff),
    db: Session = Depends(get_db),
) -> dict:
    """Mark a simulated notification as read for the authenticated institution."""
    notif = (
        db.query(Notification)
        .filter(
            Notification.id == notification_id,
            Notification.institution_id == current_user.institution_id,
        )
        .first()
    )
    if not notif:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    notif.read_at = utcnow()
    db.commit()
    return {"id": notif.id, "read": True}


@router.get("/audit")
def list_institution_audit(
    current_user: User = Depends(require_institution_staff),
    db: Session = Depends(get_db),
) -> list[dict]:
    """Return recent audit events created by this institution staff account."""
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.actor_user_id == current_user.id)
        .order_by(AuditLog.id.desc())
        .limit(40)
        .all()
    )
    return [
        {
            "id": log.id,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "timestamp": log.timestamp.isoformat(),
            "metadata": log.metadata_json,
        }
        for log in logs
    ]
