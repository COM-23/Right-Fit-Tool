from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from datetime import datetime


class ProfileImprovementItem(BaseModel):
    parameter_name: str
    current_value: str
    required_value: str
    gap_description: str
    is_achievable: bool
    recommended_action: str
    estimated_time_weeks: int
    expected_outcome: str


class RecommendationResponse(BaseModel):
    id: str
    student_id: str
    course_id: str
    university_name: str
    course_name: str
    country: str
    city: str
    qs_ranking: Optional[int] = None
    annual_tuition_fee_inr: float
    annual_tuition_fee_local: float
    currency: str
    
    category: Literal["SAFE", "MODERATE", "REACH", "AMBITIOUS", "COMPETITIVE", "POTENTIALLY_ELIGIBLE", "INELIGIBLE"]
    matching_score: float
    academic_match_status: Literal["EXCEEDS", "MEETS", "DEFICIT"]
    exam_match_status: Literal["EXCEEDS", "MEETS", "DEFICIT", "NOT_ATTEMPTED"]
    financial_match_status: Literal["FEASIBLE", "STRETCH", "INSUFFICIENT"]
    
    eligibility_explanation: str
    improvements_needed: List[ProfileImprovementItem] = Field(default_factory=list)
    missing_requirements: List[str] = Field(default_factory=list)
    
    application_deadline: Optional[str] = None
    intake: str
    source_url: str
    confidence_level: str
    
    # Comprehensive Program & University Detail Attributes
    duration_months: int = 12
    estimated_living_cost_inr: float = 1200000.0
    estimated_living_cost_local: float = 12000.0
    initial_deposit_required: float = 0.0
    housing_model: Optional[str] = None
    monthly_accommodation_inr: Optional[str] = None
    annual_accommodation_fee_inr: Optional[float] = None
    annual_accommodation_fee_local: Optional[float] = None
    visa_housing_requirement: Optional[str] = None
    live_exchange_rate: Optional[float] = None
    min_ug_percentage: float = 65.0
    min_ielts_overall: Optional[float] = 6.5
    min_ielts_subscore: Optional[float] = 6.0
    min_toefl_overall: Optional[float] = 90.0
    min_pte_overall: Optional[float] = 59.5
    min_duolingo_overall: Optional[int] = None
    accepts_det: Optional[bool] = False
    accepts_any_background: Optional[bool] = None
    gre_required: bool = False
    min_gre_quant: Optional[int] = None
    max_backlogs_allowed: Optional[int] = None
    work_experience_min_months: int = 0
    accreditations: List[str] = Field(default_factory=list)
    campus_setting: str = "URBAN"
    official_website: str = ""
    post_study_work_visa: Optional[str] = None

    # Application Fee Grounded via Google & University Admissions
    application_fee_local: Optional[float] = None
    application_fee_inr: float = 0.0
    application_fee_currency: str = "GBP"
    application_fee_display: str = "Check University Site"
    application_fee_waiver: str = "Check official university portal"
    application_fee_source: str = "Verified via Official University Admissions & Google Search"
    application_fee_google_url: str = ""
    
    is_counsellor_approved: bool = False
    counsellor_override_reason: Optional[str] = None
    created_at: datetime


class RecommendationOverrideRequest(BaseModel):
    recommendation_id: str
    action: Literal["APPROVE", "REJECT", "UPDATE_CATEGORY"]
    new_category: Optional[Literal["SAFE", "MODERATE", "REACH", "AMBITIOUS", "COMPETITIVE", "POTENTIALLY_ELIGIBLE", "INELIGIBLE"]] = None
    counsellor_reason: str = Field(..., min_length=5, description="Mandatory reason for audit")
