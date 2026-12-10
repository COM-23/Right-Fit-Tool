from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from app.schemas.student import (
    AcademicInfo,
    ExamScore,
    CoursePreferences,
    FinancialInfo,
    PersonalPreferences,
    DPDPDeclaration
)


class StudentPersonalPayload(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone: Optional[str] = None
    date_of_birth: Optional[str] = None
    nationality: str = "Indian"
    current_city: Optional[str] = None
    marital_status: Optional[str] = "SINGLE"
    passport_status: Optional[str] = "UNKNOWN"
    passport_validity: Optional[str] = None
    passport_expiry: Optional[str] = None


class SuperleapWebhookPayload(BaseModel):
    crm_lead_id: str = Field(..., description="Unique lead identifier from Superleap CRM")
    counsellor_email: Optional[str] = None
    student: StudentPersonalPayload
    academics: AcademicInfo
    examinations: list[ExamScore] = Field(default_factory=list)
    preferences: CoursePreferences
    financials: FinancialInfo
    personal_preferences: Optional[PersonalPreferences] = None
    dpdp_consent: Optional[DPDPDeclaration] = None


class WebhookProcessingResponse(BaseModel):
    status: str = "QUEUED"
    message: str
    crm_lead_id: str
    student_id: Optional[str] = None
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    idempotent_replay: bool = False
