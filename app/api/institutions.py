"""Find Care & Body Donation institution directory APIs."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from backend.app.database import get_db
from backend.app.models import Institution
from backend.app.schemas import InstitutionOut, InstitutionProcedureOut

router = APIRouter(prefix="/api/institutions", tags=["institutions"])


def serialize_institution(inst: Institution) -> InstitutionOut:
    return InstitutionOut(
        id=inst.id,
        slug=inst.slug,
        name=inst.name,
        institution_type=inst.institution_type,
        authority_badge=inst.authority_badge,
        address=inst.address,
        city=inst.city,
        district=inst.district,
        state=inst.state,
        pin_code=inst.pin_code,
        official_phone=inst.official_phone,
        official_website=inst.official_website,
        programme_or_procedure_details=inst.programme_or_procedure_details,
        verification_source_title=inst.verification_source_title,
        verification_source_url=inst.verification_source_url,
        verification_status=inst.verification_status,
        last_verified_at=inst.last_verified_at,
        procedures=[
            InstitutionProcedureOut(
                id=p.id,
                procedure_code=p.procedure_code,
                procedure_name=p.procedure_name,
                authorisation_reference=p.authorisation_reference,
                source_url=p.source_url,
                verification_status=p.verification_status,
                last_verified_at=p.last_verified_at,
            )
            for p in inst.procedures
        ],
    )


@router.get("", response_model=list[InstitutionOut])
def list_institutions(
    q: str = Query(default="", max_length=100),
    institution_type: str = Query(default="all", max_length=40),
    procedure: str = Query(default="all", max_length=40),
    verified_only: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> list[InstitutionOut]:
    """Search institutions; public Find Care defaults to verified-only official records."""
    query = (
        db.query(Institution)
        .options(joinedload(Institution.procedures))
        .filter(Institution.verification_status != "inactive")
    )

    if verified_only:
        query = query.filter(Institution.verification_status == "verified")

    if institution_type and institution_type != "all":
        query = query.filter(Institution.institution_type == institution_type)

    cleaned_q = q.strip()
    if cleaned_q:
        like_term = f"%{cleaned_q}%"
        query = query.filter(
            or_(
                Institution.name.ilike(like_term),
                Institution.city.ilike(like_term),
                Institution.district.ilike(like_term),
                Institution.state.ilike(like_term),
                Institution.pin_code.ilike(like_term),
                Institution.authority_badge.ilike(like_term),
            )
        )

    items = query.order_by(Institution.id.asc()).all()
    if procedure and procedure != "all":
        proc_lower = procedure.strip().lower()
        items = [
            inst
            for inst in items
            if any(p.procedure_code.lower() == proc_lower for p in inst.procedures)
        ]

    return [serialize_institution(inst) for inst in items]


@router.get("/{institution_id}", response_model=InstitutionOut)
def get_institution(institution_id: int, db: Session = Depends(get_db)) -> InstitutionOut:
    """Return details for a single institution."""
    inst = (
        db.query(Institution)
        .options(joinedload(Institution.procedures))
        .filter(Institution.id == institution_id)
        .first()
    )
    if not inst:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Institution not found.",
        )
    return serialize_institution(inst)
