from typing import List, Optional, Literal
from pydantic import BaseModel, Field, EmailStr
from datetime import date, datetime


class AcademicInfo(BaseModel):
    highest_qualification: str = Field(..., description="e.g. B.Tech, B.Com, High School")
    completion_year: int = Field(..., ge=1990, le=2035)
    stream_specialisation: str = Field(..., description="e.g. Computer Science, Finance")
    tenth_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    twelfth_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    undergraduate_gpa: Optional[float] = Field(None, ge=0.0)
    undergraduate_scale: float = Field(default=10.0, ge=1.0, le=100.0)
    undergraduate_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    postgraduate_gpa: Optional[float] = Field(None, ge=0.0)
    postgraduate_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    active_backlogs: int = Field(default=0, ge=0)
    total_backlogs_history: int = Field(default=0, ge=0)
    academic_gap_years: float = Field(default=0.0, ge=0.0)
    gap_explanation: Optional[str] = None
    work_experience_months: int = Field(default=0, ge=0)
    work_experience_details: Optional[str] = None

    def get_normalized_ug_percentage(self) -> float:
        if self.undergraduate_percentage is not None:
            return float(self.undergraduate_percentage)
        if self.undergraduate_gpa is not None and self.undergraduate_scale > 0:
            if self.undergraduate_scale == 10.0:
                # Standard conversion or formula: CGPA * 9.5 or direct %
                return min(100.0, (float(self.undergraduate_gpa) / 10.0) * 100.0)
            elif self.undergraduate_scale == 4.0:
                return min(100.0, (float(self.undergraduate_gpa) / 4.0) * 100.0)
            else:
                return min(100.0, (float(self.undergraduate_gpa) / float(self.undergraduate_scale)) * 100.0)
        return 0.0


class ExamScore(BaseModel):
    exam_type: Literal["IELTS", "TOEFL", "PTE", "GRE", "GMAT", "SAT", "ACT", "OTHER"]
    status: Literal["COMPLETED", "BOOKED", "NOT_ATTEMPTED", "EXEMPTED"]
    exam_date: Optional[date] = None
    overall_score: Optional[float] = None
    score_sub_reading: Optional[float] = None
    score_sub_writing: Optional[float] = None
    score_sub_listening: Optional[float] = None
    score_sub_speaking: Optional[float] = None
    score_sub_quant: Optional[float] = None
    score_sub_verbal: Optional[float] = None
    score_sub_awa: Optional[float] = None


class CoursePreferences(BaseModel):
    preferred_course: str
    preferred_specialisation: Optional[str] = None
    career_objectives: Optional[str] = None
    target_intake_season: Literal["FALL", "SPRING", "SUMMER", "WINTER"] = "FALL"
    target_intake_year: int = Field(..., ge=2024, le=2032)
    preferred_countries: List[str] = Field(default_factory=list)
    preferred_cities: List[str] = Field(default_factory=list)
    preferred_university_type: Literal["PUBLIC", "PRIVATE", "RESEARCH_INTENSIVE", "ANY"] = "ANY"
    preferred_course_duration: Literal["ONE_YEAR", "TWO_YEAR", "ANY"] = "ANY"
    part_time_work_required: bool = True
    post_study_work_priority: Literal["HIGH", "MEDIUM", "LOW"] = "HIGH"


class FinancialInfo(BaseModel):
    total_family_budget_inr: float = Field(..., ge=0.0)
    annual_budget_inr: float = Field(..., ge=0.0)
    loan_required: bool = False
    loan_amount_needed_inr: float = Field(default=0.0, ge=0.0)
    loan_eligibility_status: Literal["PRE_APPROVED", "ELIGIBLE", "REQUIRES_COLLATERAL", "UNKNOWN"] = "UNKNOWN"
    financial_sponsor: Literal["PARENTS", "SELF", "FAMILY_MEMBER", "GOVERNMENT", "MIXED"] = "PARENTS"
    sponsorship_capacity_inr: float = Field(default=0.0, ge=0.0)
    has_property_collateral: bool = False


class PersonalPreferences(BaseModel):
    accommodation_preference: Optional[str] = "SHARED_STUDENT_APARTMENT"
    part_time_hours_expected_per_week: int = Field(default=20, ge=0, le=40)
    immigration_target: Optional[str] = "POST_STUDY_WORK_VISA"


class DPDPDeclaration(BaseModel):
    consent_given: bool = True
    consent_timestamp: Optional[datetime] = None
    consent_version: str = "v1.0"


class StudentProfileCreate(BaseModel):
    crm_lead_id: str
    counsellor_email: Optional[EmailStr] = None
    first_name: str
    last_name: str
    email: EmailStr
    phone: Optional[str] = None
    date_of_birth: Optional[date] = None
    nationality: str = "Indian"
    current_city: Optional[str] = None
    academics: AcademicInfo
    examinations: List[ExamScore] = Field(default_factory=list)
    preferences: CoursePreferences
    financials: FinancialInfo
    personal_preferences: Optional[PersonalPreferences] = None
    dpdp_consent: DPDPDeclaration = Field(default_factory=DPDPDeclaration)


class StudentProfileResponse(StudentProfileCreate):
    id: str
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
