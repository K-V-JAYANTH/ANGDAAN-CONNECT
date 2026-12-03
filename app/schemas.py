"""Pydantic request and response schemas with strict validation."""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field, field_validator


SUPPORTED_LANGUAGES = {"en", "hi", "ta", "mr", "bn", "kn"}
ENQUIRY_STATUSES = (
    "New enquiry",
    "Contacted",
    "Official process explained",
    "Closed",
    "Withdrawn",
)


class AssistantAskRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=500)
    language: str = Field(default="en", max_length=10)

    @field_validator("language")
    @classmethod
    def validate_language(cls, value: str) -> str:
        code = value.strip().lower()
        return code if code in SUPPORTED_LANGUAGES else "en"


class SourceCitationOut(BaseModel):
    id: int
    title: str
    organisation: str
    url: str
    checked_at: str
    verification_status: str


class AssistantAskResponse(BaseModel):
    answer: str
    tag: str
    mode: str
    grounded: bool
    fallback_used: bool
    language: str
    disclaimer: str
    citations: list[SourceCitationOut]


class InstitutionProcedureOut(BaseModel):
    id: int
    procedure_code: str
    procedure_name: str
    authorisation_reference: str
    source_url: str
    verification_status: str
    last_verified_at: str


class InstitutionOut(BaseModel):
    id: int
    slug: str
    name: str
    institution_type: str
    authority_badge: str
    address: str
    city: str
    district: str
    state: str
    pin_code: str
    official_phone: str
    official_website: str
    programme_or_procedure_details: str
    verification_source_title: str
    verification_source_url: str
    verification_status: str
    last_verified_at: str
    procedures: list[InstitutionProcedureOut] = []


class EnquiryCreateRequest(BaseModel):
    submitter_name: str = Field(..., min_length=2, max_length=120)
    mobile_number: str = Field(..., min_length=8, max_length=20)
    city: str = Field(..., min_length=2, max_length=100)
    district: str = Field(..., min_length=2, max_length=100)
    preferred_contact_method: Literal["phone", "sms", "whatsapp_demo"] = "phone"
    message: str | None = Field(default=None, max_length=300)
    institution_ids: list[int] = Field(..., min_length=1, max_length=5)
    consent_given: bool

    @field_validator("submitter_name", "city", "district")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Value must contain at least 2 characters.")
        return cleaned

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, value: str) -> str:
        digits = "".join(ch for ch in value if ch.isdigit())
        if len(digits) < 10 or len(digits) > 13:
            raise ValueError("Enter a valid 10-digit Indian mobile number.")
        return digits

    @field_validator("consent_given")
    @classmethod
    def must_consent(cls, value: bool) -> bool:
        if not value:
            raise ValueError(
                "Explicit recipient-specific consent is required before sharing your details."
            )
        return value


class EnquiryCreateResponse(BaseModel):
    reference_code: str
    withdrawal_code: str
    status: str
    selected_institutions: list[str]
    simulated_notice: str
    non_binding_notice: str


class EnquiryWithdrawRequest(BaseModel):
    reference_code: str = Field(..., min_length=4, max_length=32)
    withdrawal_code: str = Field(..., min_length=4, max_length=32)


class EnquiryStatusOut(BaseModel):
    reference_code: str
    status: str
    city: str
    district: str
    created_at: datetime
    withdrawn_at: datetime | None
    recipients: list[dict]
    non_binding_notice: str


class HomeDeathRouteRequest(BaseModel):
    life_status: Literal["confirmed_deceased", "uncertain_alive"]
    broad_location: str = Field(..., min_length=2, max_length=120)
    guidance_category: Literal["eye_skin_tissue", "whole_body", "general_guidance"] = "general_guidance"
    contacted_professional: Literal["yes_doctor_certified", "not_yet", "need_doctor_guidance"] = "not_yet"
    pledge_status_known: Literal["known", "unknown", "not_applicable"] = "unknown"


class HomeDeathRouteResponse(BaseModel):
    emergency_redirect: bool
    headline: str
    steps: list[str]
    recommended_contacts: list[dict]
    disclaimer: str
    simulated_notice: str


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=2, max_length=80)
    password: str = Field(..., min_length=4, max_length=120)


class UserOut(BaseModel):
    id: int
    username: str
    display_name: str
    role: str
    institution_id: int | None
    institution_name: str | None = None


class PortalStatusUpdateRequest(BaseModel):
    status: Literal[
        "New enquiry",
        "Contacted",
        "Official process explained",
        "Closed",
        "Withdrawn",
    ]
    note: str | None = Field(default=None, max_length=200)


class AdminInstitutionUpdateRequest(BaseModel):
    verification_status: Literal["verified", "demo", "needs_review", "inactive"]
    last_verified_at: str = Field(..., min_length=8, max_length=30)
    verification_source_url: str | None = Field(default=None, max_length=300)


class AdminSourceCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=220)
    organisation: str = Field(..., min_length=2, max_length=160)
    url: str = Field(..., min_length=8, max_length=350)
    topic: str = Field(..., min_length=2, max_length=120)
    checked_at: str = Field(..., min_length=8, max_length=30)
    verification_status: Literal["verified", "needs_review", "demo", "retired"] = "verified"
    notes: str = Field(default="", max_length=500)


class AdminSourceUpdateRequest(BaseModel):
    verification_status: Literal["verified", "needs_review", "demo", "retired"]
    checked_at: str = Field(..., min_length=8, max_length=30)
    notes: str | None = Field(default=None, max_length=500)
