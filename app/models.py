"""SQLAlchemy ORM models for ANGDAAN CONNECT."""

from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


class User(Base):
    """Demo staff, admin, or authority user account."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str | None] = mapped_column(String(160), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    role: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    institution_id: Mapped[int | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(String(30), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    institution: Mapped["Institution | None"] = relationship("Institution", back_populates="staff_users")


class Institution(Base):
    """Transplant hospital, eye/tissue bank, or whole-body medical college."""

    __tablename__ = "institutions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    institution_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    authority_badge: Mapped[str] = mapped_column(String(80), nullable=False)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    district: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    pin_code: Mapped[str] = mapped_column(String(12), nullable=False, index=True)
    official_phone: Mapped[str] = mapped_column(String(60), nullable=False)
    official_website: Mapped[str] = mapped_column(String(300), nullable=False)
    programme_or_procedure_details: Mapped[str] = mapped_column(Text, nullable=False)
    verification_source_title: Mapped[str] = mapped_column(String(200), nullable=False)
    verification_source_url: Mapped[str] = mapped_column(String(300), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="demo", nullable=False, index=True)
    last_verified_at: Mapped[str] = mapped_column(String(30), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    procedures: Mapped[list["InstitutionProcedure"]] = relationship(
        "InstitutionProcedure", back_populates="institution", cascade="all, delete-orphan"
    )
    staff_users: Mapped[list["User"]] = relationship("User", back_populates="institution")
    enquiry_links: Mapped[list["EnquiryRecipient"]] = relationship(
        "EnquiryRecipient", back_populates="institution"
    )


class InstitutionProcedure(Base):
    """Procedure-specific authorisation evidence for an institution."""

    __tablename__ = "institution_procedures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    procedure_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    procedure_name: Mapped[str] = mapped_column(String(120), nullable=False)
    authorisation_reference: Mapped[str] = mapped_column(String(160), nullable=False)
    source_url: Mapped[str] = mapped_column(String(300), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="demo", nullable=False)
    last_verified_at: Mapped[str] = mapped_column(String(30), nullable=False)

    institution: Mapped["Institution"] = relationship("Institution", back_populates="procedures")


class KnowledgeSource(Base):
    """Approved official or institutional reference source."""

    __tablename__ = "knowledge_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    organisation: Mapped[str] = mapped_column(String(160), nullable=False)
    url: Mapped[str] = mapped_column(String(350), nullable=False)
    topic: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    published_or_updated_at: Mapped[str | None] = mapped_column(String(40), nullable=True)
    checked_at: Mapped[str] = mapped_column(String(30), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(30), default="verified", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)

    chunks: Mapped[list["KnowledgeChunk"]] = relationship(
        "KnowledgeChunk", back_populates="source", cascade="all, delete-orphan"
    )


class KnowledgeChunk(Base):
    """Curated, source-grounded passage for the KNOW RAG assistant."""

    __tablename__ = "knowledge_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_id: Mapped[int] = mapped_column(
        ForeignKey("knowledge_sources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False, index=True)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    keywords: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    source: Mapped["KnowledgeSource"] = relationship("KnowledgeSource", back_populates="chunks")


class BodyDonationEnquiry(Base):
    """Non-binding whole-body donation enquiry submitted with explicit consent."""

    __tablename__ = "body_donation_enquiries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reference_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    withdrawal_token_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    submitter_name: Mapped[str] = mapped_column(String(120), nullable=False)
    mobile_number: Mapped[str] = mapped_column(String(30), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False)
    preferred_contact_method: Mapped[str] = mapped_column(String(40), nullable=False)
    message: Mapped[str | None] = mapped_column(String(300), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="New enquiry", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    withdrawn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    recipients: Mapped[list["EnquiryRecipient"]] = relationship(
        "EnquiryRecipient", back_populates="enquiry", cascade="all, delete-orphan"
    )


class EnquiryRecipient(Base):
    """Recipient-specific routing and explicit consent record."""

    __tablename__ = "enquiry_recipients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    enquiry_id: Mapped[int] = mapped_column(
        ForeignKey("body_donation_enquiries.id", ondelete="CASCADE"), nullable=False, index=True
    )
    institution_id: Mapped[int] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    consent_given: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    recipient_status: Mapped[str] = mapped_column(String(40), default="New enquiry", nullable=False)
    last_contacted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    enquiry: Mapped["BodyDonationEnquiry"] = relationship("BodyDonationEnquiry", back_populates="recipients")
    institution: Mapped["Institution"] = relationship("Institution", back_populates="enquiry_links")


class Notification(Base):
    """Simulated in-app notification for hackathon institution/authority dashboards."""

    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    institution_id: Mapped[int | None] = mapped_column(
        ForeignKey("institutions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    enquiry_recipient_id: Mapped[int | None] = mapped_column(
        ForeignKey("enquiry_recipients.id", ondelete="CASCADE"), nullable=True
    )
    notification_type: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class HomeDeathGuidanceSession(Base):
    """Minimal demo record for simulated home-death routing (no medical/PII details)."""

    __tablename__ = "home_death_guidance_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    broad_location: Mapped[str] = mapped_column(String(120), nullable=False)
    guidance_category: Mapped[str] = mapped_column(String(80), nullable=False)
    contacted_professional: Mapped[str] = mapped_column(String(40), nullable=False)
    pledge_status_known: Mapped[str] = mapped_column(String(30), default="unknown", nullable=False)
    emergency_confirmed_clear: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    demo_only: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    """Immutable audit trail for consent, status updates, and admin actions."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    actor_user_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    actor_role: Mapped[str] = mapped_column(String(40), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(60), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    metadata_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
