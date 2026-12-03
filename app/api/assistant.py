"""KNOW AI Awareness Assistant and Public Source Register routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import KnowledgeSource
from backend.app.schemas import AssistantAskRequest, AssistantAskResponse
from backend.app.security import enforce_rate_limit
from backend.app.services.rag import answer_question

router = APIRouter(prefix="/api", tags=["assistant"])


@router.post("/assistant/ask", response_model=AssistantAskResponse, dependencies=[Depends(enforce_rate_limit)])
def ask_assistant(payload: AssistantAskRequest, db: Session = Depends(get_db)) -> AssistantAskResponse:
    """Answer an awareness question using curated official sources and citations."""
    return answer_question(db, question=payload.question, language=payload.language)


@router.get("/sources")
def list_public_sources(db: Session = Depends(get_db)) -> list[dict]:
    """Return the transparent source register with verification status and dates."""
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
