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
    
    category: Literal["SAFE", "MODERATE", "COMPETITIVE", "POTENTIALLY_ELIGIBLE"]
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
    
    is_counsellor_approved: bool = False
    counsellor_override_reason: Optional[str] = None
    created_at: datetime


class RecommendationOverrideRequest(BaseModel):
    recommendation_id: str
    action: Literal["APPROVE", "REJECT", "UPDATE_CATEGORY"]
    new_category: Optional[Literal["SAFE", "MODERATE", "COMPETITIVE", "POTENTIALLY_ELIGIBLE"]] = None
    counsellor_reason: str = Field(..., min_length=5, description="Mandatory reason for audit")
