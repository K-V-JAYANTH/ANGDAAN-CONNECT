"""Admin Demo Portal APIs for source governance, institution verification, and audit review."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.app.api.institutions import serialize_institution
from backend.app.database import get_db
from backend.app.models import (
    AuditLog,
    HomeDeathGuidanceSession,
    Institution,
    KnowledgeSource,
    Notification,
    User,
)
from backend.app.schemas import (
    AdminInstitutionUpdateRequest,
    AdminSourceCreateRequest,
    AdminSourceUpdateRequest,
)
from backend.app.security import record_audit, require_admin

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/institutions")
def admin_list_institutions(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    items = (
        db.query(Institution)
        .options(joinedload(Institution.procedures))
        .order_by(Institution.id.asc())
        .all()
    )
    return [serialize_institution(i).model_dump() for i in items]


@router.patch("/institutions/{institution_id}")
def admin_update_institution(
    institution_id: int,
    payload: AdminInstitutionUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    inst = db.get(Institution, institution_id)
    if not inst:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Institution not found.")

    old_status = inst.verification_status
    inst.verification_status = payload.verification_status
    inst.last_verified_at = payload.last_verified_at.strip()
    if payload.verification_source_url:
        inst.verification_source_url = payload.verification_source_url.strip()

    record_audit(
        db,
        actor_user_id=admin.id,
        actor_role=admin.role,
        action="admin_institution_verified",
        entity_type="institution",
        entity_id=inst.id,
        metadata={"from": old_status, "to": inst.verification_status, "date": inst.last_verified_at},
    )
    db.commit()
    return {"id": inst.id, "verification_status": inst.verification_status, "last_verified_at": inst.last_verified_at}


@router.get("/sources")
def admin_list_sources(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    sources = db.query(KnowledgeSource).order_by(KnowledgeSource.id.asc()).all()
    return [
        {
            "id": s.id,
            "title": s.title,
            "organisation": s.organisation,
            "url": s.url,
            "topic": s.topic,
            "checked_at": s.checked_at,
            "verification_status": s.verification_status,
            "notes": s.notes,
        }
        for s in sources
    ]


@router.post("/sources", status_code=status.HTTP_201_CREATED)
def admin_create_source(
    payload: AdminSourceCreateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    src = KnowledgeSource(
        title=payload.title.strip(),
        organisation=payload.organisation.strip(),
        url=payload.url.strip(),
        topic=payload.topic.strip(),
        checked_at=payload.checked_at.strip(),
        verification_status=payload.verification_status,
        notes=payload.notes.strip(),
    )
    db.add(src)
    db.flush()
    record_audit(
        db,
        actor_user_id=admin.id,
        actor_role=admin.role,
        action="admin_source_created",
        entity_type="knowledge_source",
        entity_id=src.id,
        metadata={"title": src.title, "status": src.verification_status},
    )
    db.commit()
    return {"id": src.id, "title": src.title, "verification_status": src.verification_status}


@router.patch("/sources/{source_id}")
def admin_update_source(
    source_id: int,
    payload: AdminSourceUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> dict:
    src = db.get(KnowledgeSource, source_id)
    if not src:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found.")
    src.verification_status = payload.verification_status
    src.checked_at = payload.checked_at.strip()
    if payload.notes is not None:
        src.notes = payload.notes.strip()

    record_audit(
        db,
        actor_user_id=admin.id,
        actor_role=admin.role,
        action="admin_source_updated",
        entity_type="knowledge_source",
        entity_id=src.id,
        metadata={"status": src.verification_status, "checked_at": src.checked_at},
    )
    db.commit()
    return {"id": src.id, "verification_status": src.verification_status, "checked_at": src.checked_at}


@router.get("/users")
def admin_list_demo_users(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    users = db.query(User).options(joinedload(User.institution)).order_by(User.id.asc()).all()
    return [
        {
            "id": u.id,
            "username": u.username,
            "display_name": u.display_name,
            "role": u.role,
            "institution_name": u.institution.name if u.institution else None,
            "status": u.status,
        }
        for u in users
    ]


@router.get("/home-death-sessions")
def admin_list_home_death_sessions(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.query(HomeDeathGuidanceSession).order_by(HomeDeathGuidanceSession.id.desc()).limit(30).all()
    return [
        {
            "id": r.id,
            "broad_location": r.broad_location,
            "guidance_category": r.guidance_category,
            "contacted_professional": r.contacted_professional,
            "pledge_status_known": r.pledge_status_known,
            "demo_only": r.demo_only,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/notifications")
def admin_list_simulated_authority_notifications(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    rows = db.query(Notification).order_by(Notification.id.desc()).limit(40).all()
    return [
        {
            "id": n.id,
            "institution_id": n.institution_id,
            "notification_type": n.notification_type,
            "title": n.title,
            "body": n.body,
            "simulated": n.simulated,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]


@router.get("/audit")
def admin_list_audit_logs(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[dict]:
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(60).all()
    return [
        {
            "id": log.id,
            "actor_user_id": log.actor_user_id,
            "actor_role": log.actor_role,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "timestamp": log.timestamp.isoformat(),
            "metadata": log.metadata_json,
        }
        for log in logs
    ]
