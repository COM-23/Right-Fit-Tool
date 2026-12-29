from typing import List, Optional, Literal, Dict, Any
from pydantic import BaseModel, Field, EmailStr, field_validator, model_validator
from datetime import date, datetime


_EXAM_ALIAS_MAP = {
    "IELTS ACADEMIC": "IELTS",
    "IELTS GENERAL": "IELTS",
    "IELTS UKVI": "IELTS",
    "TOEFL IBT": "TOEFL",
    "TOEFL HOME": "TOEFL",
    "TOEFL HOME EDITION": "TOEFL",
    "TOEFL ESSENTIALS": "TOEFL",
    "PTE ACADEMIC": "PTE",
    "PTE UKVI": "PTE",
    "PEARSON": "PTE",
    "DET": "DUOLINGO",
    "DUOLINGO": "DUOLINGO",
    "DUOLINGO ENGLISH TEST": "DUOLINGO",
    "GRE GENERAL": "GRE",
    "GRE TEST": "GRE",
    "GMAT FOCUS": "GMAT",
    "GMAT FOCUS EDITION": "GMAT",
    "DIGITAL SAT": "SAT",
    "SAT DIGITAL": "SAT",
    "ACT TEST": "ACT",
}


def normalize_exam_type(raw: str) -> str:
    clean = " ".join((raw or "").strip().upper().split())
    if not clean:
        return "OTHER"
    if clean in _EXAM_ALIAS_MAP:
        return _EXAM_ALIAS_MAP[clean]
    for prefix in ("IELTS", "TOEFL", "PTE", "DUOLINGO", "GMAT", "GRE", "SAT", "ACT"):
        if clean.startswith(prefix):
            return prefix
    return clean[:30]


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
    academic_status: Optional[str] = Field(None, max_length=30)

    def get_normalized_ug_percentage(self) -> float:
        if self.undergraduate_percentage is not None:
            pct = float(self.undergraduate_percentage)
            if 0.0 < pct <= 10.0:
                # 10-point CGPA scale (e.g. 7.6 -> 76.0%)
                return min(100.0, round(pct * 10.0, 2))
            return min(100.0, pct)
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
    exam_type: str = Field(..., min_length=1, max_length=60)
    status: Literal["COMPLETED", "BOOKED", "NOT_ATTEMPTED", "EXEMPTED"]
    exam_date: Optional[date] = None

    @field_validator("exam_type")
    @classmethod
    def _clean_exam_type(cls, v: str) -> str:
        return normalize_exam_type(v)
    overall_score: Optional[float] = None
    score_sub_reading: Optional[float] = None
    score_sub_writing: Optional[float] = None
    score_sub_listening: Optional[float] = None
    score_sub_speaking: Optional[float] = None
    score_sub_quant: Optional[float] = None
    score_sub_verbal: Optional[float] = None
    score_sub_awa: Optional[float] = None

    @model_validator(mode="after")
    def _validate_gmat_scale(self) -> "ExamScore":
        if self.exam_type == "GMAT" and self.overall_score is not None:
            v = float(self.overall_score)
            is_focus = 205 <= v <= 805 and int(round(v)) == v and int(v) % 10 == 5
            is_classic = 200 <= v <= 800 and int(round(v)) == v and int(v) % 10 == 0
            if not (is_focus or is_classic):
                raise ValueError(
                    f"Invalid GMAT score {v}: must be Classic (200-800, step 10) or Focus Edition (205-805, ending in 5)."
                )
        return self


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
    is_orphan_applicant: bool = False
    student_co_applicant_status: Literal[
        "STANDARD",
        "ORPHAN",
        "PARENTS_AVAILABLE",
        "LEGAL_GUARDIAN_OR_SIBLING",
        "NONE_ORPHAN_OR_INDEPENDENT",
    ] = "PARENTS_AVAILABLE"
    is_currently_salaried: bool = False
    monthly_salary_inr: Optional[float] = Field(default=0.0, ge=0.0)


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
    passport_status: Optional[str] = "UNKNOWN"
    passport_validity: Optional[str] = None
    passport_expiry: Optional[date] = None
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


class StudentProfilePatch(BaseModel):
    """Partial update / What-If simulation payload for editable student counseling vectors."""
    marital_status: Optional[str] = None
    passport_status: Optional[str] = None
    passport_validity: Optional[str] = None
    tenth_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    twelfth_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    undergraduate_percentage: Optional[float] = Field(None, ge=0.0, le=100.0)
    active_backlogs: Optional[int] = Field(None, ge=0)
    total_backlogs_history: Optional[int] = Field(None, ge=0)
    academic_gap_years: Optional[float] = Field(None, ge=0.0)
    academic_status: Optional[str] = Field(None, max_length=30)
    work_experience_months: Optional[int] = Field(None, ge=0)
    english_exam_type: Optional[str] = Field(None, max_length=40)
    english_score: Optional[float] = Field(None, ge=0.0)
    aptitude_exam_type: Optional[str] = Field(None, max_length=40)
    aptitude_score: Optional[float] = Field(None, ge=0.0)
    aptitude_quant_score: Optional[int] = Field(None, ge=130, le=170)
    aptitude_verbal_score: Optional[int] = Field(None, ge=130, le=170)
    total_family_budget_inr: Optional[float] = Field(None, ge=0.0)
    annual_budget_inr: Optional[float] = Field(None, ge=0.0)
    loan_required: Optional[bool] = None
    loan_amount_needed_inr: Optional[float] = Field(None, ge=0.0)
    has_property_collateral: Optional[bool] = None
    is_orphan_applicant: Optional[bool] = None
    student_co_applicant_status: Optional[str] = None
    is_currently_salaried: Optional[bool] = None
    monthly_salary_inr: Optional[float] = Field(None, ge=0.0)
    loan_plan_details: Optional[Dict[str, Any]] = None
    preferred_countries: Optional[List[str]] = None
    preferred_course: Optional[str] = Field(None, max_length=200)
